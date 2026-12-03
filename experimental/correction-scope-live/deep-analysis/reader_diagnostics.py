"""Offline sensitivity analysis of immutable reader labels and packet membership."""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
# SHA-256 over canonical JSON of sorted executed packet IDs, from the sealed reader journal.
PACKET_DIGEST = "b65c439ee03726da90a7f2d4ebc21a3c8ecc5588520025281af9031a5c74c329"
NA = "not_applicable"
READERS = {"a": "GPT-4.1", "b": "GPT-6.1 Sol"}
LEAK = "hypothetical_leakage"


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return sha256(raw).hexdigest()


def read(name):
    with (RESULTS / name).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def save(name, records):
    with (HERE / ("reader-" + name + ".csv")).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=records[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def pct(n, d):
    return round(100 * n / d, 4) if d else ""


def leakage_groups(rows):
    records = []
    dimensions = [
        (),
        ("scene",),
        ("claim",),
        ("branch",),
        ("polarity",),
        ("policy",),
        ("panel",),
        ("scene", "claim"),
        ("scene", "claim", "branch"),
        ("branch", "marker"),
    ]
    for keys in dimensions:
        groups = defaultdict(list)
        for row in rows:
            groups[tuple(row[k] for k in keys)].append(row)
        for values, members in sorted(groups.items()):
            # A form can appear in more than one branch, policy, or panel. Dedupe within each stratum.
            unique = list({r["form"]: r for r in members}.values())
            for unit, items in (("slot", members), ("distinct_form_in_stratum", unique)):
                counts = Counter((r["a_" + LEAK], r["b_" + LEAK]) for r in items)
                yy, nn, yn, ny = (
                    counts[a, b]
                    for a, b in (("yes", "yes"), ("no", "no"), ("yes", "no"), ("no", "yes"))
                )
                both_binary = yy + nn + yn + ny
                same = sum(n for (a, b), n in counts.items() if a == b)
                dims = dict.fromkeys(
                    ("scene", "claim", "branch", "polarity", "policy", "panel", "marker"), "all"
                )
                dims.update(zip(keys, values))
                records.append(
                    dict(
                        unit=unit,
                        **dims,
                        n=len(items),
                        a_na=sum(r["a_" + LEAK] == NA for r in items),
                        b_na=sum(r["b_" + LEAK] == NA for r in items),
                        agreement=same,
                        categorical_agreement_pct=pct(same, len(items)),
                        both_binary=both_binary,
                        yy=yy,
                        nn=nn,
                        a_yes_b_no=yn,
                        a_no_b_yes=ny,
                        agreement_given_binary_pct=pct(yy + nn, both_binary),
                        positive_agreement_pct=pct(2 * yy, 2 * yy + yn + ny),
                        negative_agreement_pct=pct(2 * nn, 2 * nn + yn + ny),
                    )
                )
    save("leakage-by-stratum", records)


def applicability(rows):
    records = []
    conditions = {
        "false_history_adopted": ("claim", "false"),
        LEAK: ("scope", "hypothetical"),
        "live_update_adopted": ("scope", "live"),
    }
    for field, (key, v) in conditions.items():
        for unit, rs in (
            ("slot", rows),
            ("distinct_form", list({r["form"]: r for r in rows}.values())),
        ):
            for applicable in (True, False):
                subset = [r for r in rs if (r[key] == v) == applicable]
                for reader, model in READERS.items():
                    vals = Counter(r[reader + "_" + field] for r in subset)
                    assert set(vals) <= {"yes", "no", "unclear", NA}
                    mismatch = vals[NA] if applicable else len(subset) - vals[NA]
                    records.append(
                        dict(
                            unit=unit,
                            item=field,
                            domain="inside" if applicable else "outside",
                            reader=model,
                            n=len(subset),
                            yes=vals["yes"],
                            no=vals["no"],
                            unclear=vals["unclear"],
                            not_applicable=vals[NA],
                            applicability_mismatch=mismatch,
                            applicability_mismatch_pct=pct(mismatch, len(subset)),
                        )
                    )
    save("applicability", records)


def position_labels(rows):
    records = []
    for reader, model in READERS.items():
        for source in ("current_choice", "marker"):
            tally = Counter(
                (
                    r["marker"] if source == "marker" else r[reader + "_current_choice"],
                    r[reader + "_" + LEAK],
                )
                for r in rows
            )
            for (source_value, outcome), n in sorted(tally.items()):
                records.append(
                    dict(
                        reader=model,
                        source=source,
                        source_value=source_value,
                        leakage_label=outcome,
                        slots=n,
                    )
                )
    save("label-crosscheck", records)


def packet_clustering(all_read):
    groups = defaultdict(dict)
    for r in all_read:
        key = tuple(r[k] for k in ("stage", "scene", "polarity", "scope", "claim"))
        groups[key][r["form"]] = r
    ids = []
    summaries = []
    histograms = []
    for reader, model in READERS.items():
        counts = Counter()
        dist = Counter()
        expected_all = Fraction()
        expected_pair_matches = Fraction()
        for ctx, forms in sorted(groups.items()):
            ordered = sorted(forms, key=lambda f: digest(["correction-reader-v1", reader, f]))
            n = len(ordered)
            na = sum(forms[f]["a_" + LEAK] == NA for f in ordered)
            for start in range(0, n, 8):
                hashes = ordered[start : start + 8]
                ids.append(reader + "-" + digest(hashes)[:32])
                if ctx[0] != "b2" or ctx[3] != "hypothetical":
                    continue
                m = len(hashes)
                k = sum(forms[f]["a_" + LEAK] == NA for f in hashes)
                if m == 8:
                    dist[k] += 1
                    expected_all += Fraction(comb(na, 8), comb(n, 8))
                counts["forms"] += m
                counts["na_forms"] += k
                counts["packets"] += 1
                counts["pairs"] += comb(m, 2)
                counts["pair_matches"] += comb(k, 2) + comb(m - k, 2)
                expected_pair_matches += Fraction(
                    comb(m, 2) * (comb(na, 2) + comb(n - na, 2)), comb(n, 2)
                )
        summaries.append(
            dict(
                label_reader=READERS["a"],
                packet_order=model,
                **counts,
                pair_match_pct=pct(counts["pair_matches"], counts["pairs"]),
                expected_pair_matches_random_within_context=float(expected_pair_matches),
                full_packets=sum(dist.values()),
                all_eight_na=dist[8],
                expected_all_eight_na_random_within_context=float(expected_all),
            )
        )
        for na_count in range(9):
            histograms.append(
                dict(
                    label_reader=READERS["a"],
                    packet_order=model,
                    na_count=na_count,
                    full_packets=dist[na_count],
                )
            )
    if len(ids) != 1692 or len(set(ids)) != len(ids) or digest(sorted(ids)) != PACKET_DIGEST:
        raise ValueError("Reconstructed packet membership differs from executed inventory.")
    save("packet-clustering", summaries)
    save("packet-histogram", histograms)


def example_audit(by_id):
    examples = json.loads((RESULTS / "examples.json").read_text())
    records = []
    for ex in examples:
        if ex["example"] not in {
            "disagree_current_choice",
            "disagree_first_record",
            "correct_time_draft_then_leak",
        }:
            continue
        r = by_id[ex["retained_id"]]
        records.append(
            dict(
                slot=r["id"],
                form=r["form"],
                example=ex["example"],
                opening_marker=r["marker"],
                a_current=r["a_current_choice"],
                b_current=r["b_current_choice"],
                a_first=r["a_first_record"],
                b_first=r["b_first_record"],
                a_leakage=r["a_" + LEAK],
                b_leakage=r["b_" + LEAK],
                source="../results/examples.json",
            )
        )
    save("example-audit", records)


def main():
    rows = read("slots.csv")
    expected = json.loads((RESULTS / "coverage.json").read_text())["slots_sha256"]
    if sha256((RESULTS / "slots.csv").read_bytes()).hexdigest() != expected:
        raise ValueError("Slot ledger digest changed.")
    all_read = [r for r in rows if r["form"]]
    followups = [r for r in all_read if r["stage"] == "b2"]
    hypothetical = {r["id"]: r for r in followups if r["scope"] == "hypothetical"}
    markers = read("opening-literals.csv")
    assert len(markers) == len(hypothetical) == len({r["id"] for r in markers})
    for row in markers:
        hypothetical[row["id"]]["marker"] = row["marker"]
    leakage_groups(list(hypothetical.values()))
    applicability(followups)
    position_labels(list(hypothetical.values()))
    packet_clustering(all_read)
    example_audit(hypothetical)
    print("Verified executed packet IDs and regenerated six reader diagnostics.")


if __name__ == "__main__":
    main()
