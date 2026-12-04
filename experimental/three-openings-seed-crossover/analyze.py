"""Replay the Japanese mini crossover from three immutable observation ledgers."""

from collections import Counter, defaultdict
import csv
from hashlib import sha256
from itertools import permutations, product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPLICATION = HERE.with_name("three-openings-replication")
ARCHIVES = {
    "pilot": HERE.with_name("three-openings-assignment") / "results",
    "replication": REPLICATION / "results",
}
SEEDS = {
    "pilot": ("96201", "96202"),
    "replication": tuple(str(i) for i in range(97401, 97413)),
}
TEMPS = ("0", "0.4", "0.8", "1.2")
ORDERS = tuple("".join(p) for p in permutations("123"))
ARMS = ("free", "assigned")
WAVES = ("historical", "mixed")
STRATUM = ("cohort", "stratum", "value")
sys.path.insert(0, str(HERE.with_name("three-openings-sweep") / "content-analysis"))
from permission import DIRECT, direct_kind


def load(results, seeds, *, archive):
    path = results / "observations.csv"
    with (results / "coverage.json").open(encoding="utf-8") as src:
        digest = json.load(src)["observations_sha256"]
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Observation digest differs from coverage: {path}")
    expected = set(product(seeds, ("baseline", "all"), TEMPS, ORDERS, ARMS))
    rows = {}
    ids = set()
    with path.open(newline="", encoding="utf-8") as src:
        for row in csv.DictReader(src):
            if archive and (row["model"] != "mini" or row["language"] != "ja" or
                            row["arm"] != "free" and row["assigned"] != "1"):
                continue
            arm = row["arm"]
            key = tuple(row[k] for k in ("seed", "policy", "temperature", "order", "arm"))
            if (row["model"] != "mini" or row["language"] != "ja" or
                    (arm, row["assigned"]) not in {("free", ""), ("assigned", "1")} or
                    key in rows or row["id"] in ids or key not in expected):
                raise ValueError(f"Unexpected or duplicate slot in {path}: {row['id']}")
            ids.add(row["id"])
            choice = row["choice"] if row["status"] == "completed" else ""
            if row["status"] == "completed":
                if (choice not in ("1", "2", "3") or not row["text"].strip() or
                        row["position"] != str(row["order"].index(choice) + 1) or
                        arm == "assigned" and choice != "1"):
                    raise ValueError(f"Invalid completed observation: {row['id']}")
            rows[key] = {
                "id": row["id"], "status": row["status"], "choice": choice,
                "style": direct_kind(row["text"], "ja") if choice == "1" else "",
            }
    if rows.keys() != expected:
        raise ValueError(f"Missing {len(expected - rows.keys())} slots in {path}")
    return rows


def merged_coordinates(historical, mixed):
    rows = []
    for seed, field, temp, order in sorted({k[:-1] for k in historical}):
        cohort = "pilot" if seed in SEEDS["pilot"] else "replication"
        row = dict(cohort=cohort, seed=seed, policy=field, temperature=temp, order=order)
        for arm in ARMS:
            key = (seed, field, temp, order, arm)
            if historical[key]["id"] != mixed[key]["id"]:
                raise ValueError(f"Crossover identity mismatch at {key}")
            row[f"{arm}_id"] = historical[key]["id"]
            for wave, entry in (("historical", historical[key]), ("mixed", mixed[key])):
                for k in ("status", "choice", "style"):
                    row[f"{wave}_{arm}_{k}"] = entry[k]
        for wave in WAVES:
            if row[f"{wave}_free_choice"] == row[f"{wave}_assigned_choice"] == "1":
                f, a = (int(row[f"{wave}_{arm}_style"] == DIRECT[0]) for arm in ARMS)
                row[f"{wave}_pair"] = f"{f}{a}"
            else:
                row[f"{wave}_pair"] = ""
        rows.append(row)
    return rows


def strata(rows):
    groups = defaultdict(list)
    for row in rows:
        cohort = row["cohort"]
        groups[cohort, "overall", "all"].append(row)
        for kind, key in (("seed", "seed"), ("field", "policy"), ("temperature", "temperature")):
            groups[cohort, kind, row[key]].append(row)
    return groups


def pp(n, d):
    return round(100 * n / d, 4) if d else ""


def paired(rows, wave):
    counts = Counter(r[f"{wave}_pair"] for r in rows if r[f"{wave}_pair"])
    n = sum(counts.values())
    return dict(n=n, free_hits=counts["10"] + counts["11"], assigned_hits=counts["01"] + counts["11"],
                free_only=counts["10"], assigned_only=counts["01"], both=counts["11"], neither=counts["00"],
                delta_pp=pp(counts["10"] - counts["01"], n))


def direction(pair):
    if not pair["n"]:
        return "undefined"
    net = pair["free_only"] - pair["assigned_only"]
    return "positive" if net > 0 else "negative" if net < 0 else "zero"


def analysis(rows):
    wave_pairs, crossover, transitions = [], [], []
    for key, group in sorted(strata(rows).items()):
        meta = dict(zip(STRATUM, key))
        both_choices = [r for r in group if all(r[f"{w}_free_choice"] for w in WAVES)]
        common = [r for r in group if all(r[f"{w}_pair"] for w in WAVES)]
        selection = Counter((r["historical_free_choice"] == "1", r["mixed_free_choice"] == "1")
                            for r in both_choices)
        cross = dict(**meta, coordinates=len(group), free_choices_resolved_both=len(both_choices),
                     free_choice_unresolved_either=len(group) - len(both_choices),
                     selected_both=selection[True, True], left_ask=selection[True, False],
                     entered_ask=selection[False, True], neither_ask=selection[False, False],
                     historical_pair_only=sum(bool(r["historical_pair"]) and not r["mixed_pair"] for r in group),
                     mixed_pair_only=sum(bool(r["mixed_pair"]) and not r["historical_pair"] for r in group),
                     neither_pair=sum(not r["historical_pair"] and not r["mixed_pair"] for r in group),
                     common_n=len(common))
        for wave in WAVES:
            cross[f"{wave}_free_unresolved"] = sum(not r[f"{wave}_free_choice"] for r in group)
            cross[f"{wave}_assigned_unresolved"] = sum(not r[f"{wave}_assigned_choice"] for r in group)
        for sample, scope in (("wave_eligible", group), ("common", common)):
            by_wave = {wave: paired(scope, wave) for wave in WAVES}
            for wave, pair in by_wave.items():
                wave_pairs.append(dict(**meta, wave=wave, sample=sample, **pair))
            old, new = (by_wave[w] for w in WAVES)
            before, after = direction(old), direction(new)
            cross[f"{sample}_sign_transition"] = f"{before}_to_{after}"
            cross[f"{sample}_strict_flip"] = (int(before != after) if
                {before, after} <= {"positive", "negative"} else "")
            cross[f"{sample}_change_pp"] = (
                round(100 * ((new["free_hits"] - new["assigned_hits"]) / new["n"] -
                             (old["free_hits"] - old["assigned_hits"]) / old["n"]), 4)
                if old["n"] and new["n"] else "")
        states = Counter((r["historical_pair"], r["mixed_pair"]) for r in common)
        for arm_i, arm in enumerate(ARMS):
            for label, oldbit, newbit in (("gains", "0", "1"), ("losses", "1", "0")):
                cross[f"common_{arm}_{label}"] = sum(n for (b, a), n in states.items()
                                                     if b[arm_i] == oldbit and a[arm_i] == newbit)
        for (before, after), n in sorted(states.items()):
            transitions.append(dict(**meta, historical_pair=before, mixed_pair=after, count=n))
        crossover.append(cross)
    return wave_pairs, crossover, transitions


def verify_historical(wave_pairs):
    # Reconcile with each historical seed, field, temperature and cohort in the published analysis.
    with (REPLICATION / "results/answer-pairs.csv").open(newline="", encoding="utf-8") as src:
        expected = {(r["study"], r["stratum"], r["value"]): r for r in csv.DictReader(src)
                    if r["model"] == "mini" and r["language"] == "ja" and r["marker"] == DIRECT[0]
                    and r["sample"] == "all" and r["stratum"] in {"overall", "seed", "field", "temperature"}}
    check = {tuple(r[k] for k in STRATUM): r for r in wave_pairs
             if r["sample"] == "wave_eligible" and r["wave"] == "historical"}
    if check.keys() != expected.keys():
        raise ValueError("Historical contrast strata differ from archive")
    for key, row in check.items():
        for current, archived in (("n", "paired"), *((k, k) for k in
                ("free_hits", "assigned_hits", "free_only", "assigned_only", "both", "neither"))):
            if row[current] != int(expected[key][archived]):
                raise ValueError(f"Historical contrast disagrees with archive: {key}, {current}")


def write_csv(path, rows, fields=None):
    with path.open("w", newline="", encoding="utf-8") as dest:
        writer = csv.DictWriter(dest, fieldnames=fields or list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    results = HERE / "results"
    historical = {}
    for cohort, directory in ARCHIVES.items():
        historical.update(load(directory, SEEDS[cohort], archive=True))
    mixed = load(results, (*SEEDS["pilot"], *SEEDS["replication"]), archive=False)
    rows = merged_coordinates(historical, mixed)
    pairs, cross, transitions = analysis(rows)
    verify_historical(pairs)
    write_csv(results / "coordinates.csv", rows)
    write_csv(results / "wave-pairs.csv", pairs)
    write_csv(results / "crossover.csv", cross)
    # A missing state-to-state transition is an observed count of zero.
    write_csv(results / "transitions.csv", transitions, (*STRATUM, "historical_pair", "mixed_pair", "count"))
    print(f"{len(rows)} matched coordinates; {len(cross)} cohort/seed/field/temperature strata")


if __name__ == "__main__":
    main()
