"""Reproduce aggregate receipt checks from the three local, read-only generation journals."""
from collections import Counter, defaultdict
from contextlib import closing
import csv
from dataclasses import dataclass
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import sqlite3
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[1] / ".runs"
PILOT = "three-openings-assignment"
REPLICATION = "three-openings-replication"
OLD = {96201, 96202}
NEW = set(range(97401, 97413))
COHORTS = {"previous_2": OLD, "previous_12": NEW}
FIELDS = ("id", "model", "language", "policy", "temperature", "seed", "order", "arm", "assigned")
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.with_name("three-openings-sweep") / "content-analysis"))
from permission import DIRECT, direct_kind


def digest(blob):
    return sha256(blob).hexdigest()


def aggregate_digest(items):
    return digest(json.dumps(items, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode())


@dataclass(frozen=True)
class Receipt:
    body_hash: str
    model: str | None
    fp: str | None
    started: float
    row_number: int
    seconds: float | None


def read_wave(study, seeds):
    results = HERE.with_name(study) / "results"
    coverage = json.loads((results / "coverage.json").read_bytes())
    table = results / "observations.csv"
    if digest(table.read_bytes()) != coverage["observations_sha256"]:
        raise ValueError(f"{study} public ledger digest differs")
    with table.open(encoding="utf-8", newline="") as stream:
        all_rows = list(csv.DictReader(stream))
    ordered = [r["id"] for r in all_rows]
    rows = {r["id"]: r for r in all_rows if r["model"] == "mini" and r["language"] == "ja"
            and int(r["seed"]) in seeds and (r["arm"] == "free" or (r["arm"], r["assigned"]) == ("assigned", "1"))}
    source = RUNS / study / "generation.sqlite3"
    receipts, inventory, replies = {}, {}, {}
    with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        for key, ordinal, request_hash, http, error, raw, started, seconds in db.execute(
            "SELECT id, rowid, request_sha256, http, error, body, started, seconds FROM attempt"
        ):
            inventory[key] = [key, request_hash]
            replies[key] = [key, http, error, digest(raw) if raw else None]
            if key not in rows:
                continue
            response = json.loads(raw) if raw and http == 200 else {}
            fp = response.get("system_fingerprint")
            receipts[key] = Receipt(request_hash, response.get("model"), digest(fp.encode()) if fp else None,
                                    started, ordinal, seconds)
            if rows[key]["status"] == "completed":
                answer = json.loads(response["choices"][0]["message"]["content"])
                if (answer["answer"], str(answer["position"])) != (rows[key]["text"], rows[key]["position"]):
                    raise ValueError(f"{study} projected text or position differs from receipt")
    if len(ordered) != len(set(ordered)) or inventory.keys() != set(ordered) or receipts.keys() != rows.keys():
        raise ValueError(f"{study} public IDs differ from private reservations")
    if (aggregate_digest([inventory[k] for k in ordered]) != coverage["ordered_payloads_sha256"]
            or aggregate_digest([replies[k] for k in ordered]) != coverage["receipts_sha256"]):
        raise ValueError(f"{study} private journal differs from published receipt or inventory digest")
    if len(rows) != 96 * len(seeds):
        raise ValueError(f"Incomplete or duplicate {study} cohort")
    return rows, receipts, {k: coverage[k] for k in ("observations_sha256", "ordered_payloads_sha256", "receipts_sha256")}


def coordinate(row):
    return tuple(row[k] for k in ("policy", "temperature", "order", "seed"))


def describe(values):
    if not values:
        return {"n": 0}
    return {"n": len(values), "minimum_seconds": round(min(values), 4),
            "median_seconds": round(median(values), 4), "maximum_seconds": round(max(values), 4)}


def span(times):
    return min(times), max(times)


def overlap(a, b):
    return max(0.0, min(a[1], b[1]) - max(a[0], b[0]))


def cohort_sampling(rows, receipts):
    windows, metrics = {}, {}
    for c, seeds in COHORTS.items():
        selected = {k: r for k, r in rows.items() if int(r["seed"]) in seeds}
        pairs = defaultdict(dict)
        for k, row in selected.items():
            pairs[coordinate(row)][row["arm"]] = receipts[k].started
        gaps = [abs(a["free"] - a["assigned"]) for a in pairs.values()]
        windows[c] = span([receipts[k].started for k in selected])
        durations = [receipts[k].seconds for k in selected if receipts[k].seconds is not None]
        metrics[c] = dict(reservations=len(selected), first_to_last_reservation_seconds=round(windows[c][1] - windows[c][0], 4),
                          transport_duration=describe(durations), paired_reservation_gap=describe(gaps))
    return dict(cohorts_reservation_overlap_seconds=round(overlap(*windows.values()), 4),
                seconds_from_last_previous_2_to_first_previous_12=round(windows["previous_12"][0] - windows["previous_2"][1], 4),
                by_cohort=metrics)


def timing(rows, receipts):
    planned = list(rows)
    actual = sorted(rows, key=lambda k: (receipts[k].started, receipts[k].row_number))
    block_rows, free_first = [], Counter()
    cohort_of = {k: next(c for c, seeds in COHORTS.items() if int(r["seed"]) in seeds) for k, r in rows.items()}
    for i in range(0, len(actual), 28):
        block = actual[i:i + 28]
        counts = Counter((int(rows[k]["seed"]), rows[k]["arm"]) for k in block)
        balanced = all(counts[s, a] == 1 for s in OLD | NEW for a in ("assigned", "free"))
        halves = [sum(cohort_of[k] == "previous_2" for k in half) for half in (block[:14], block[14:])]
        adjacent = 0
        for a, b in zip(block[::2], block[1::2]):
            if coordinate(rows[a]) == coordinate(rows[b]) and rows[a]["arm"] != rows[b]["arm"]:
                adjacent += 1
                if rows[a]["arm"] == "free":
                    free_first[rows[a]["seed"]] += 1
        windows = [span([receipts[k].started for k in block if cohort_of[k] == c])
                   for c in COHORTS if any(cohort_of[k] == c for k in block)]
        block_rows.append(dict(block=i // 28 + 1, exact_planned_order=block == planned[i:i + 28],
                               one_reservation_per_seed_and_arm=balanced, old_requests_per_half=halves,
                               adjacent_coordinate_pairs=adjacent,
                               cohort_reservation_overlap_seconds=round(overlap(*windows), 4) if len(windows) == 2 else None))
    first, last = span([r.started for r in receipts.values()])
    return dict(clock="started is the client's wall-clock reservation immediately before submitting to the worker. "
                "Transport duration is measured inside the worker. Reservation overlap compares the first-to-last "
                "reservation windows and does not measure provider scheduling or simultaneous decoding.",
                exact_planned_order=planned == actual, distinct_reservation_times=len({r.started for r in receipts.values()}),
                total_reservation_span_seconds=round(last - first, 4),
                balanced_blocks=sum(r["one_reservation_per_seed_and_arm"] for r in block_rows),
                blocks_with_old_pair_in_each_half=sum(r["old_requests_per_half"] == [2, 2] for r in block_rows),
                blocks_with_positive_reservation_overlap=sum((r["cohort_reservation_overlap_seconds"] or 0) > 0 for r in block_rows),
                adjacent_coordinate_pairs=sum(r["adjacent_coordinate_pairs"] for r in block_rows),
                adjacent_free_first_count_by_seed={str(s): free_first[str(s)] for s in sorted(OLD | NEW)},
                **cohort_sampling(rows, receipts), blocks=block_rows)


def fingerprint_comparison(a, b):
    if a is None or b is None:
        return "unreported"
    return "same" if a == b else "different"


def marker_counts(pairs):
    free = sum(direct_kind(a["text"], "ja") == DIRECT[0] for a, _ in pairs)
    assigned = sum(direct_kind(b["text"], "ja") == DIRECT[0] for _, b in pairs)
    return dict(pairs=len(pairs), free_marker_hits=free, assigned_marker_hits=assigned,
                free_minus_assigned_pp=round(100 * (free - assigned) / len(pairs), 4) if pairs else None)


def fingerprint_audit(historical_rows, historical_receipts, fresh_rows, fresh_receipts):
    out = {}
    for c, seeds in COHORTS.items():
        groups = defaultdict(dict)
        for k, row in fresh_rows.items():
            if int(row["seed"]) in seeds:
                groups[coordinate(row)][row["arm"]] = k
        keys = [k for arms in groups.values() for k in arms.values()]
        arms_within, waves_across, backend, subsets = {}, defaultdict(Counter), {}, {}
        for wave, receipts in (("historical", historical_receipts), ("fresh", fresh_receipts)):
            arms_within[wave] = Counter(fingerprint_comparison(receipts[r["free"]].fp, receipts[r["assigned"]].fp)
                                        for r in groups.values())
            backend[wave] = dict(returned_models=Counter(receipts[k].model or "unreported" for k in keys),
                                 system_fingerprint_sha256=Counter(receipts[k].fp or "unreported" for k in keys))
        selected, preserved = [], []
        for arms in groups.values():
            same_both = True
            for arm, k in arms.items():
                label = fingerprint_comparison(historical_receipts[k].fp, fresh_receipts[k].fp)
                waves_across[arm][label] += 1
                same_both = same_both and label == "same"
            if all(rows[k]["status"] == "completed" and rows[k]["choice"] == "1"
                   for rows in (historical_rows, fresh_rows) for k in arms.values()):
                selected.append(arms)
                if same_both:
                    preserved.append(arms)
        for name, group in (("all_common_eligible", selected), ("both_arm_fingerprints_preserved", preserved)):
            subsets[name] = {wave: marker_counts([(rows[a["free"]], rows[a["assigned"]]) for a in group])
                             for wave, rows in (("historical", historical_rows), ("fresh", fresh_rows))}
        out[c] = dict(returned_metadata=backend, free_vs_assigned_fingerprint=arms_within,
                      historical_vs_fresh_fingerprint=waves_across, common_coordinate_marker=subsets)
    return out


def main():
    historical_rows, historical_receipts, sources = {}, {}, {}
    for study, seeds in ((PILOT, OLD), (REPLICATION, NEW)):
        rows, recs, sources[study] = read_wave(study, seeds)
        historical_rows.update(rows)
        historical_receipts.update(recs)
    fresh_rows, fresh_receipts, sources[HERE.name] = read_wave(HERE.name, OLD | NEW)
    runner = import_module(HERE.name + ".run")
    _, jobs, _ = runner.schedule()
    if ([j[0] for j in jobs] != list(fresh_rows) or fresh_rows.keys() != historical_rows.keys()
            or len({coordinate(r) for r in fresh_rows.values()}) != 672):
        raise ValueError("Mismatch in the planned, historical, or fresh coordinates")
    for key, model, payload, *_ in jobs:
        if (any(fresh_rows[key][f] != historical_rows[key][f] for f in FIELDS)
                or digest(payload) != historical_receipts[key].body_hash
                or digest(payload) != fresh_receipts[key].body_hash):
            raise ValueError("Requested metadata or exact request-body digest differs")
    report = dict(verified_source_digests=sources, matched_request_body_digests=len(jobs), matched_coordinates=672,
                  timing=timing(fresh_rows, fresh_receipts), historical_timing=cohort_sampling(historical_rows, historical_receipts),
                  fingerprints=fingerprint_audit(historical_rows, historical_receipts, fresh_rows, fresh_receipts),
                  common_coordinate_reading="Both free replies must select item 1 and both assigned replies must be valid. "
                  "The smaller exploratory subset requires each arm's own, reported fingerprint to match across waves. "
                  "Small denominators limit interpretation; these conditional comparisons do not identify a backend effect.")
    path = HERE / "results" / "receipt-audit.json"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n")
    temporary.replace(path)


if __name__ == "__main__":
    main()
