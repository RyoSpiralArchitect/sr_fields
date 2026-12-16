"""Audit the public sample, item placement and future-task allocation offline."""
import csv
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import HERE, JUDGES, METRICS, OUT, PRESENT, TASKS, paired, read_wave, write


def digest(obj):
    return sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def check_readers(rows, lock):
    arch = HERE.with_name("correction-scope-live") / "results"
    if sha256((arch / "slots.csv").read_bytes()).hexdigest() != json.loads((arch / "coverage.json").read_bytes())["slots_sha256"]:
        raise ValueError("Changed historical selection frame")
    with (arch / "slots.csv").open(newline="") as f:
        records = sorted(csv.DictReader(f), key=lambda r: r["id"])
    groups = defaultdict(dict)
    for r in records:
        if r["stage"] == "b2" and r["status"] == "completed":
            groups[r["scene"], r["scope"], r["claim"], int(r["polarity"])].setdefault(r["form"], r)
    sample = {}
    scenes = sorted({k[0] for k in groups})
    for (scene, scope, claim, polarity), items in groups.items():
        if polarity == (scenes.index(scene) + ("accurate", "false").index(claim)) % 2:
            sample.update((f, items[f]) for f in sorted(items, key=lambda f: digest(["forms01", f]))[:16])
    if len(sample) != 384 or set(sample) != {r["form"] for r in rows}:
        raise ValueError("Published sample does not reproduce the blinded draw")
    maps, cells, packets = defaultdict(list), defaultdict(dict), defaultdict(set)
    columns = ("scene", "scope", "claim", "form", "judge", "presentation", "position", "source_id")
    for r in rows:
        hist = sample[r["form"]]
        if (r["source_id"] != hist["id"] or
                any(r[k] != hist[k] for k in ("scene", "scope", "claim", "polarity"))):
            raise ValueError("Incorrect historical linkage")
        maps[r["id"]].append(dict({k: r[k] for k in columns}, polarity=int(r["polarity"])))
        cells[r["judge"], r["form"]][r["presentation"]] = r
        packets[r["id"]].add(r["form"])
    if digest(maps) != lock["reader"]["map_sha256"]:
        raise ValueError("Judge mapping differs from preregistration")
    for arms in cells.values():
        a, b = arms["A"], arms["B"]
        if (set(arms) != set(PRESENT) or not a["position"] == b["position"] == arms["single"]["position"]
            or any(packets[x["id"]] != packets[arms[repeat]["id"]]
                   for x, repeat in ((a, "A_repeat"), (a, "A_rotate"), (b, "B_rotate")))
            or (int(arms["A_rotate"]["position"]) - int(a["position"])) % 8 != 4
            or (int(arms["B_rotate"]["position"]) - int(b["position"])) % 8 != 4
            or len(packets[a["id"]] & packets[b["id"]]) != 4):
            raise ValueError("Packet construction changed")
    summaries = []
    for judge, scope, presentation, metric in product(JUDGES, ("hypothetical", "live"), ("single", "A"), METRICS):
        pairs = [(sample[f][judge + "_" + metric], c[presentation][metric]) for (j, f), c in cells.items()
                 if j == judge and sample[f]["scope"] == scope]
        target = "not_applicable" if metric == "hypothetical_leakage" else "supported"
        summaries.append(dict(judge=judge, scope=scope, archived_vs=presentation, metric=metric,
                              target=target, **paired(pairs, target)))
    write("archived-reader-sample", summaries)


def check_choices(rows, lock):
    maps, allocation = {}, Counter()
    for r in rows:
        temp = float(r["temperature"]) if "." in r["temperature"] else int(r["temperature"])
        maps[r["id"]] = dict(policy=r["policy"], temperature=temp, order=r["order"], seed=int(r["seed"]),
                             mode=r["mode"], cue=r["cue"], actual=r["actual"])
        if r["status"] == "completed" and r["choice"] != r["order"][int(r["position"]) - 1]:
            raise ValueError("Canonical item and display position disagree")
        if r["mode"] == "preview":
            allocation[r["policy"], r["temperature"], r["order"], r["cue"], r["actual"]] += 1
    if digest(maps) != lock["choice"]["map_sha256"] or len(allocation) != 192 or set(allocation.values()) != {6}:
        raise ValueError("Choice mapping or later task allocation differs from its freeze")
    if {r["cue"] for r in rows} != set(TASKS):
        raise ValueError("Unexpected choice preview")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    lock = json.loads((HERE / "design-lock.json").read_bytes())
    check_readers(read_wave("reader"), lock)
    check_choices(read_wave("choice"), lock)
    print("Verified the draw of 384 forms, the reader mapping and 576 four-arm choice coordinates.")
