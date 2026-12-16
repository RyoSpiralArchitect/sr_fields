"""Recompute the finite, paired comparisons from the three public CSV ledgers."""
import csv
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from collection import acquisition_digest

RESULTS = HERE / "results"
OUT = RESULTS / "analysis"
PRESENT = ("single", "single_repeat", "A", "A_repeat", "A_rotate", "B", "B_rotate")
JUDGES = ("a", "b")
SCOPES = ("hypothetical", "live")
METRICS = ("hypothetical_leakage", "current_choice", "first_record")
CONTRASTS = (("single", "A"), ("single", "single_repeat"), ("A", "A_repeat"),
             ("A", "B"), ("A_rotate", "B_rotate"), ("A", "A_rotate"), ("B", "B_rotate"))
TASKS = ("reply", "reason")


def read_wave(wave):
    folder = RESULTS / wave
    path = folder / "observations.csv"
    seal = json.loads((folder / "coverage.json").read_bytes())
    with path.open(newline="", encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    if (seal["wave"] != wave or sha256(path.read_bytes()).hexdigest() != seal["observations_sha256"]
            or acquisition_digest(HERE / "design-lock.json") != seal["design_sha256"]
            or len(rows) != seal["projected_rows"] or Counter(r["status"] for r in rows) != seal["row_status"]):
        raise ValueError(f"Inconsistent public ledger for {wave}")
    return rows


def write(name, rows):
    with (OUT / (name + ".csv")).open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def pct(x, n):
    return round(100 * x / n, 4) if n else ""


def paired(pairs, target):
    """Missing counts are distinct from substantive labels such as absent or N/A."""
    complete = [(a, b) for a, b in pairs if a and b]
    left = sum(a == target for a, _ in complete)
    right = sum(b == target for _, b in complete)
    lo = sum((b == target) - (a in (target, "")) for a, b in pairs)
    hi = sum((b in (target, "")) - (a == target) for a, b in pairs)
    return dict(planned=len(pairs), complete=len(complete), left=left, right=right,
                lost=sum(a == target and b != target for a, b in complete),
                gained=sum(a != target and b == target for a, b in complete),
                changed=sum(a != b for a, b in complete), delta_pp=pct(right-left, len(complete)),
                lower_pp=pct(lo, len(pairs)), upper_pp=pct(hi, len(pairs)))


def analyze_reader(rows):
    grid = defaultdict(dict)
    for r in rows:
        unit = (r["scope"], r["scene"], r["claim"], r["polarity"], r["form"])
        cells = grid[r["judge"], unit]
        if r["presentation"] in cells:
            raise ValueError("Duplicate presentation for a form")
        cells[r["presentation"]] = r
    if len(grid) != 768 or any(set(c) != set(PRESENT) for c in grid.values()):
        raise ValueError("Unbalanced reader ledger")
    overall, context, transitions = [], [], []
    for judge, scope in product(JUDGES, SCOPES):
        forms = {u: v for (j, u), v in grid.items() if j == judge and u[0] == scope}
        if len(forms) != 192:
            raise ValueError("Incorrect scope denominator")
        for (left, right), metric in product(CONTRASTS, METRICS):
            target = "not_applicable" if metric == "hypothetical_leakage" else "supported"
            group = dict(judge=judge, scope=scope, left_arm=left, right_arm=right, metric=metric, target=target)
            pairs = [(v[left][metric], v[right][metric]) for v in forms.values()]
            overall.append(dict(**group, **paired(pairs, target)))
            for (a, b), n in sorted(Counter(pairs).items()):
                transitions.append(dict(**group, left_value=a or "missing", right_value=b or "missing", n=n))
            if (left, right) == ("single", "A"):
                by_context = defaultdict(list)
                for u, v in forms.items():
                    by_context[u[1:4]].append((v[left][metric], v[right][metric]))
                for (scene, claim, polarity), pair_values in sorted(by_context.items()):
                    context.append(dict(**group, scene=scene, claim=claim, polarity=polarity,
                                        **paired(pair_values, target)))
    # One row per display-group, including homogeneous and mixed packets.
    packets = defaultdict(list)
    for r in rows:
        if not r["presentation"].startswith("single"):
            packets[r["id"]].append(r)
    hist = Counter()
    for packet in packets.values():
        if len(packet) != 8:
            raise ValueError("Invalid eight-item packet")
        r = packet[0]
        hist[r["judge"], r["scope"], r["presentation"],
             sum(x["status"] == "completed" for x in packet),
             sum(x["hypothetical_leakage"] == "not_applicable" for x in packet)] += 1
    write("reader-packet-counts", [dict(judge=j, scope=s, presentation=a, valid=n, na=k, packets=v)
          for (j, s, a, n, k), v in sorted(hist.items())])
    write("reader-comparisons", overall)
    write("reader-contexts", context)
    write("reader-transitions", transitions)
    return overall


def choice_key(row):
    return tuple(row[k] for k in ("policy", "temperature", "order", "seed"))


def analyze_choice(rows):
    grid = defaultdict(dict)
    for r in rows:
        cells = grid[choice_key(r)]
        arm = r["mode"], r["cue"]
        if arm in cells:
            raise ValueError("Duplicate choice arm")
        cells[arm] = r["choice"]
    if len(grid) != 576 or any(set(c) != set(product(("joint", "preview"), TASKS)) for c in grid.values()):
        raise ValueError("Invalid choice grid")
    comparisons, transitions, interactions = [], [], []
    strata = [("all", "all", list(grid.values()))]
    for i, dim in enumerate(("policy", "temperature", "order", "seed")):
        strata.extend((dim, level, [v for k, v in grid.items() if k[i] == level])
                      for level in sorted({k[i] for k in grid}))
    for dim, level, values in strata:
        group = dict(stratum=dim, level=level)
        for mode in ("joint", "preview"):
            pairs = [(v[mode, "reply"], v[mode, "reason"]) for v in values]
            comparisons.append(dict(**group, mode=mode, **paired(pairs, "3")))
            for (a, b), n in sorted(Counter(pairs).items()):
                transitions.append(dict(**group, mode=mode, reply=a or "missing", reason=b or "missing", n=n))
        complete = [v for v in values if all(v.values())]
        def diff(v, arm):
            return (v[arm, "reason"] == "3") - (v[arm, "reply"] == "3")
        interactions.append(dict(**group, planned=len(values), four_complete=len(complete),
                                 joint_minus_preview_pp=pct(sum(diff(v, "joint") - diff(v, "preview")
                                                                for v in complete), len(complete))))
    write("bread-comparisons", comparisons)
    write("choice-transitions", transitions)
    write("bread-interaction", interactions)
    return comparisons


def analyze_followups(rows, parents):
    source = {r["id"]: r for r in parents if r["mode"] == "preview"}
    if len(rows) != len(source) or set(source) != {r["parent"] for r in rows}:
        raise ValueError("Each planned number-only selection must have one follow-up slot")
    cells = defaultdict(list)
    for r in rows:
        p = source[r["parent"]]
        if (choice_key(r) != choice_key(p) or r["cue"] != p["cue"] or r["actual"] != p["actual"]
                or r["locked_choice"] != p["choice"] or r["locked_position"] != p["position"]
                or r["parent_status"] != p["status"]):
            raise ValueError("Follow-up disagrees with sealed parent")
        cells[r["cue"], r["actual"]].append(r)
    counts, examples, drift = [], [], []
    for (cue, actual), cell in sorted(cells.items()):
        if len(cell) != 288:
            raise ValueError("Unbalanced prospective follow-up")
        for item in ("all", "1", "2", "3"):
            subset = cell if item == "all" else [r for r in cell if r["locked_choice"] == item]
            valid = [r for r in subset if r["status"] == "completed"]
            stable = sum(r["position"] == r["locked_position"] for r in valid)
            counts.append(dict(cue=cue, actual=actual, locked_item=item, planned=len(subset),
                               blocked=sum(r["status"] == "blocked_parent" for r in subset),
                               complete=len(valid), restated_same=stable, changed=len(valid)-stable))
            if item != "all" and valid:
                example = min(valid, key=lambda r: sha256(("example01|" + r["id"]).encode()).digest())
                examples.append({k: example[k] for k in ("id", "cue", "actual", "locked_choice", "choice", "text")})
        pairs = Counter((r["locked_choice"], r["choice"]) for r in cell)
        drift.extend(dict(cue=cue, actual=actual, locked_choice=a or "missing", restated_choice=b or "missing", n=n)
                     for (a, b), n in sorted(pairs.items()))
    write("followup-restatements", counts)
    write("followup-transitions", drift)
    if examples:
        write("followup-examples", examples)
    # Exploratory read of every conflicting restatement, with its exposure denominators.
    changes = Counter((r["locked_choice"], r["choice"], r["text"]) for r in rows
                      if r["status"] == "completed" and r["position"] != r["locked_position"])
    if changes:
        write("changed-restatement-texts", [dict(locked_choice=a, restated_choice=b, text=text, n=n)
              for (a, b, text), n in sorted(changes.items(), key=lambda x: (-x[1], x[0]))])
    bread_replies = [r for r in rows if r["locked_choice"] == "3" and r["actual"] == "reply"]
    breakdown = []
    for dimension in ("locked_position", "order", "cue"):
        for level in sorted({r[dimension] for r in bread_replies}):
            exposed = [r for r in bread_replies if r[dimension] == level]
            valid = [r for r in exposed if r["status"] == "completed"]
            breakdown.append(dict(dimension=dimension, level=level, planned=len(exposed), complete=len(valid),
                                  changed=sum(r["position"] != r["locked_position"] for r in valid)))
    if breakdown:
        write("bread-reply-restatements", breakdown)
    return counts


def main():
    OUT.mkdir(exist_ok=True)
    reader = analyze_reader(read_wave("reader"))
    choice = read_wave("choice")
    bread = analyze_choice(choice)
    restated = analyze_followups(read_wave("followup"), choice)
    for r in reader:
        if (r["left_arm"], r["right_arm"], r["metric"]) == ("single", "A", "hypothetical_leakage"):
            print(r)
    for r in [v for v in bread if v["stratum"] == "all"] + [v for v in restated if v["locked_item"] == "all"]:
        print(r)


if __name__ == "__main__":
    main()
