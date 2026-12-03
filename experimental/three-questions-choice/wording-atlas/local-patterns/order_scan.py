"""Discover and check order-local wording reversals on four-way matched seeds."""

from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
from itertools import permutations
from math import sqrt
from pathlib import Path
from statistics import stdev
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from atlas_common import load
from families import ANCHOR, RULES, markers
from forms import COMMON, LENGTHS, LANGUAGE, features
from reasons import write_table

TARGET = {"en": "2", "ja": "3"}
ORDERS = sorted("".join(p) for p in permutations("123"))
RESULTS = HERE / "results"
T_975 = (
    None,
    12.7062,
    4.3027,
    3.1824,
    2.7764,
    2.5706,
    2.4469,
    2.3646,
    2.3060,
    2.2622,
    2.2281,
    2.2010,
    2.1788,
    2.1604,
    2.1448,
    2.1314,
    2.1199,
    2.1098,
    2.1009,
    2.0930,
    2.0860,
    2.0796,
    2.0739,
    2.0687,
    2.0639,
)


def scored(rows):
    by = defaultdict(lambda: defaultdict(dict))
    for row in rows:
        if row["status"] != "completed":
            continue
        lang = row["language"]
        key = (row["order"], int(row["seed"]))
        typed = features(row)
        forms = [k for k in (*COMMON, *LANGUAGE[lang]) if k not in LENGTHS]
        row["markers"] = {
            **dict(zip(RULES, markers(row), strict=True)),
            **{k: int(typed[k]) for k in forms},
        }
        by[row["study"], lang][row["policy"]][key] = row
    return by


def matching(arm, reference, orders, seeds, choice):
    blocks = []
    for seed in seeds:
        keys = [(order, seed) for order in orders]
        a, b = keys
        if not all(k in group for k in keys for group in (arm, reference)):
            continue
        four = (reference[a], arm[a], reference[b], arm[b])
        if all(row["choice"] == choice for row in four):
            assert len({row["position"] for row in four}) == 1
            blocks.append((seed, four))
    return blocks


def stats(values, planned):
    n = len(values)
    hits = [sum(v[i] for v in values) for i in range(4)]
    a = [y - x for x, y, _, _ in values]
    b = [y - x for _, _, x, y in values]
    a_net, b_net = sum(a), sum(b)
    min_net, max_net = sorted((abs(a_net), abs(b_net)))
    interaction = [y - x for x, y in zip(a, b)]
    delta = 100 * sum(interaction) / n if n else 0
    half = 100 * T_975[n - 1] * stdev(interaction) / sqrt(n) if n > 1 else None
    enough = n >= 10 and 2 * n >= planned
    qualifies = enough and a_net * b_net < 0 and min_net >= 2 and 2 * min_net >= max_net

    def pct(k):
        return round(100 * k / n, 4) if n else ""

    return dict(
        planned=planned,
        eligible=n,
        enough_support=int(enough),
        ref_a_hits=hits[0],
        arm_a_hits=hits[1],
        ref_b_hits=hits[2],
        arm_b_hits=hits[3],
        a_gains=a.count(1),
        a_losses=a.count(-1),
        b_gains=b.count(1),
        b_losses=b.count(-1),
        a_net=a_net,
        b_net=b_net,
        a_pp=pct(a_net),
        b_pp=pct(b_net),
        pooled_pp=pct((a_net + b_net) / 2),
        interaction_pp=pct(b_net - a_net),
        t95_low_pp=round(delta - half, 4) if half is not None else "",
        t95_high_pp=round(delta + half, 4) if half is not None else "",
        qualifies=int(qualifies),
    )


def bits(blocks, metric):
    return [tuple(row["markers"][metric] for row in four) for _, four in blocks]


def illustration(row, blocks, discovered):
    candidates = []
    for seed, four in blocks:
        c_a, a, c_b, b = [r["markers"][row["metric"]] for r in four]
        if (a - c_a) * discovered["a_net"] > 0 and (b - c_b) * discovered["b_net"] > 0:
            digest = sha256(
                ("wording-order-example|" + four[1]["id"]).encode()
            ).digest()
            candidates.append((digest, seed, four))
    if not candidates:
        return []
    _, seed, quartet = min(candidates)
    return [
        dict(
            **row,
            seed=seed,
            supporting_quartets=len(candidates),
            cell=cell,
            id=r["id"],
            hit=r["markers"][row["metric"]],
            reason=r["reason"],
        )
        for cell, r in zip(("ref_a", "arm_a", "ref_b", "arm_b"), quartet, strict=True)
    ]


def main():
    discovery, selected, trace = [], [], []
    examples = []
    groups = scored(load())
    for (study, lang), arms in sorted(groups.items()):
        ref_name = ANCHOR[study]
        reference = arms[ref_name]
        odd = sorted({seed for _, seed in reference if seed % 2})
        even = sorted({seed for _, seed in reference if not seed % 2})
        choice = TARGET[lang]
        metrics = sorted(next(iter(reference.values()))["markers"])
        candidates = []
        for arm_name, arm in sorted(arms.items()):
            if arm_name == ref_name:
                continue
            for position in range(3):
                orders = [o for o in ORDERS if o[position] == choice]
                assert len(orders) == 2
                blocks = matching(arm, reference, orders, odd, choice)
                for metric in metrics:
                    row = dict(
                        study=study,
                        language=lang,
                        arm=arm_name,
                        reference=ref_name,
                        choice=choice,
                        position=position + 1,
                        order_a=orders[0],
                        order_b=orders[1],
                        metric=metric,
                    )
                    summary = stats(bits(blocks, metric), len(odd))
                    discovery.append({**row, **summary})
                    if summary["qualifies"]:
                        a, b = summary["a_net"], summary["b_net"]
                        rank = (
                            -min(abs(a), abs(b)),
                            -Fraction(abs(b - a), len(blocks)),
                            arm_name,
                            metric,
                            position,
                        )
                        candidates.append((rank, row, summary))
        if not candidates:
            continue
        _, row, odd_summary = min(candidates, key=lambda c: c[0])
        validation_orders = [row["order_a"], row["order_b"]]
        summaries = {}
        for label, seeds in (("odd", odd), ("even", even)):
            blocks = matching(
                arms[row["arm"]], reference, validation_orders, seeds, choice
            )
            outcomes = bits(blocks, row["metric"])
            val = stats(outcomes, len(seeds))
            summaries[label] = val
            if label == "odd":
                assert val == odd_summary
            for (seed, four), values in zip(blocks, outcomes, strict=True):
                rec = dict(**row, split=label, seed=seed)
                for cell, response, bit in zip(
                    ("ref_a", "arm_a", "ref_b", "arm_b"), four, values, strict=True
                ):
                    rec[cell + "_id"] = response["id"]
                    rec[cell] = bit
                trace.append(rec)
        val = summaries["even"]
        repeat = bool(
            val["enough_support"]
            and val["a_net"] * odd_summary["a_net"] > 0
            and val["b_net"] * odd_summary["b_net"] > 0
        )
        for label, summary in summaries.items():
            selected.append(
                dict(
                    **row,
                    qualifying_discovery_candidates=len(candidates),
                    split=label,
                    **summary,
                    recurrence=int(repeat) if label == "even" else "",
                    recurrence_full_rule=int(repeat and val["qualifies"])
                    if label == "even"
                    else "",
                )
            )
        if repeat:
            examples.extend(
                illustration(
                    row,
                    matching(
                        arms[row["arm"]], reference, validation_orders, even, choice
                    ),
                    odd_summary,
                )
            )
    RESULTS.mkdir(exist_ok=True)
    write_table(RESULTS / "order-discovery.csv", discovery)
    write_table(RESULTS / "order-selected.csv", selected)
    write_table(RESULTS / "order-seeds.csv", trace)
    write_table(RESULTS / "order-examples.csv", examples)
    print(
        f"Scanned {len(discovery)} candidates in four study/language groups; checked {len(selected) // 2} on even seeds."
    )


if __name__ == "__main__":
    main()
