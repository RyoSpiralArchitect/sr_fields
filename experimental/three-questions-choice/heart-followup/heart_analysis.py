"""Finite, matched option-3 contrasts for the HeartField name × four-clause factorial.

All output proportions and contrasts use 0..100 units. Main effects average the
16 one-bit on/off edges in one intact cube. Interactions average the eight
four-cell differences of differences. Block = presented order × requested seed.
"""

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from itertools import combinations, permutations, product
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent
FACTORS = ("name", "when", "acknowledge", "boundaries", "warmth")
BITS = tuple(product((0, 1), repeat=5))
ORDERS = tuple("".join(o) for o in permutations("123"))


def arm(bits):
    return ("real-" if bits[0] else "alias-") + "".join(str(x) for x in bits[1:])


CUBE = tuple(map(arm, BITS))
ALL_ARMS = (*CUBE, "baseline", "other11", "all")


@dataclass
class Contrast:
    name: str
    kind: str
    weights: dict
    divisor: int
    required: tuple
    edges: tuple = ()


def edge(name, kind, plus, minus):
    return Contrast(name, kind, {plus: 1, minus: -1}, 1, (plus, minus), ((plus, minus),))


def matches(bits, fixed):
    return all(bits[f] == v for f, v in fixed.items())


def main_effect(factor, fixed=None, name=None, kind="factorial_main", intact=True):
    fixed = fixed or {}
    low = [bits for bits in BITS if bits[factor] == 0 and matches(bits, fixed)]
    edges = []
    for bits in low:
        enabled = list(bits)
        enabled[factor] = 1
        edges.append((arm(enabled), arm(bits)))
    weights = {a: s for pos, neg in edges for a, s in ((pos, 1), (neg, -1))}
    return Contrast(
        name or FACTORS[factor],
        kind,
        weights,
        len(edges),
        CUBE if intact else tuple(weights),
        tuple(edges),
    )


def build_contrasts():
    contrasts = []
    for i, name in enumerate(FACTORS):
        contrasts.append(main_effect(i))
        # Pair with identical settings of every other factor.
        for bits in BITS:
            if bits[i]:
                continue
            fixed = {j: bits[j] for j in range(5) if j != i}
            contrasts.append(
                main_effect(i, fixed, name=f"{name}_from_{arm(bits)}", kind="one_bit", intact=False)
            )
    for i, j in combinations(range(5), 2):
        weights = {arm(b): 1 if b[i] == b[j] else -1 for b in BITS}
        contrasts.append(
            Contrast(f"{FACTORS[i]}_x_{FACTORS[j]}", "factorial_interaction", weights, 8, CUBE)
        )
        # Both values of each moderator use the same intact blocks as the interaction.
        for active, moderator in ((i, j), (j, i)):
            for v in (0, 1):
                contrasts.append(
                    main_effect(
                        active,
                        {moderator: v},
                        name=f"{FACTORS[active]}_at_{FACTORS[moderator]}{v}",
                        kind="moderated_simple",
                    )
                )
    for i, name in enumerate(FACTORS[1:], start=1):
        bits = [1] * 5
        bits[i] = 0
        contrasts.append(edge(f"full_named_minus_without_{name}", "drop_one", "real-1111", arm(bits)))
    for plus, minus, name in [
        ("real-1111", "baseline", "full_heart_minus_baseline"),
        ("alias-1111", "baseline", "full_alias_minus_baseline"),
        ("real-0000", "baseline", "named_empty_minus_baseline"),
        ("alias-0000", "baseline", "alias_empty_minus_baseline"),
        ("all", "other11", "all_minus_other11"),
        ("all", "baseline", "all_minus_baseline"),
        ("other11", "baseline", "other11_minus_baseline"),
        ("real-1111", "alias-1111", "full_named_minus_alias"),
    ]:
        contrasts.append(edge(name, "anchor", plus, minus))
    interaction = {"all": 1, "other11": -1, "real-1111": -1, "baseline": 1}
    contrasts.append(
        Contrast("context_interaction", "context_interaction", interaction, 1, tuple(interaction))
    )
    assert len({s.name for s in contrasts}) == len(contrasts)
    return contrasts


def percent(n, d):
    return round(100 * n / d, 6) if d else ""


def write(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def load(path):
    blocks = defaultdict(dict)
    ids = set()
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            key = row["order"], row["seed"]
            policy = row["policy"]
            if (
                row["language"] != "en"
                or row["id"] in ids
                or policy in blocks[key]
                or policy not in ALL_ARMS
            ):
                raise ValueError("Unexpected language, arm, or duplicate")
            ids.add(row["id"])
            value = None
            if row["status"] == "completed":
                value = int(row["choice"])
                assert key[0][int(row["position"]) - 1] == str(value)
            blocks[key][policy] = value
    seeds = {s for o, s in blocks}
    assert len(seeds) == 32 and set(blocks) == set(product(ORDERS, seeds))
    assert all(set(b) == set(ALL_ARMS) for b in blocks.values())
    return dict(blocks)


def summarize(sample, spec):
    positive = negative = complete = blocks_up = blocks_down = blocks_tie = 0
    low = high = gain = loss = 0
    for row in sample:
        for a, w in spec.weights.items():
            choice = row[a]
            if choice is None:
                low += min(0, w)
                high += max(0, w)
            elif choice == 3:
                low += w
                high += w
        if any(row[a] is None for a in spec.required):
            continue
        complete += 1
        pos = sum(w for a, w in spec.weights.items() if w > 0 and row[a] == 3)
        neg = sum(-w for a, w in spec.weights.items() if w < 0 and row[a] == 3)
        positive += pos
        negative += neg
        blocks_up += pos > neg
        blocks_down += pos < neg
        blocks_tie += pos == neg
        for p, m in spec.edges:
            gain += row[p] == 3 and row[m] != 3
            loss += row[p] != 3 and row[m] == 3
    if spec.edges:
        assert positive - negative == gain - loss
    # Counts are of option-3 cells. An interaction has two positive and two
    # negative cells per elementary four-cell group, not two single-arm rates.
    mass = sum(w for w in spec.weights.values() if w > 0)
    assert mass == -sum(w for w in spec.weights.values() if w < 0)
    return dict(
        planned_blocks=len(sample),
        complete_blocks=complete,
        required_arms=len(spec.required),
        positive_arms_per_block=mass,
        elementary_groups_per_block=spec.divisor,
        positive_option3=positive,
        negative_option3=negative,
        positive_cells=complete * mass,
        negative_cells=complete * mass,
        edge_gain=gain if spec.edges else "",
        edge_loss=loss if spec.edges else "",
        blocks_up=blocks_up,
        blocks_tied=blocks_tie,
        blocks_down=blocks_down,
        delta_pp=percent(positive - negative, complete * spec.divisor),
        planned_low_pp=percent(low, len(sample) * spec.divisor),
        planned_high_pp=percent(high, len(sample) * spec.divisor),
    )


def rates(sample, order):
    rows = []
    for a in ALL_ARMS:
        counts = Counter(row[a] for row in sample)
        n = len(sample) - counts[None]
        rows.append(
            dict(
                order=order,
                policy=a,
                planned=len(sample),
                eligible=n,
                missing=counts[None],
                choice1=counts[1],
                choice2=counts[2],
                choice3=counts[3],
                option3_pct=percent(counts[3], n),
                planned_low_pct=percent(counts[3], len(sample)),
                planned_high_pct=percent(counts[3] + counts[None], len(sample)),
            )
        )
    return rows


def verify_sql(blocks, specs, out):
    # Recompute every contrast on every order using integer SQL joins and the
    # required support, independently of the imperative accumulation above.
    db = sqlite3.connect(":memory:")
    db.execute("create table slots(ord text,seed text,arm text,c integer,primary key(ord,seed,arm))")
    db.executemany(
        "insert into slots values (?,?,?,?)",
        [(o, s, a, c) for (o, s), vals in blocks.items() for a, c in vals.items()],
    )
    db.execute("create table def(name text,arm text,w integer,primary key(name,arm))")
    db.executemany(
        "insert into def values(?,?,?)",
        [(h.name, a, h.weights.get(a, 0)) for h in specs for a in h.required],
    )
    for col in ("ord", "'all'"):
        sql = f"""with blocks as (
        select name,ord,seed,
            count(c)=count(*) as ok,
            sum(case when w>0 and c=3 then w else 0 end) as pos,
            sum(case when w<0 and c=3 then -w else 0 end) as neg,
            sum(case when c is null then min(w,0) when c=3 then w else 0 end) as low,
            sum(case when c is null then max(w,0) when c=3 then w else 0 end) as high
        from slots join def using(arm) group by name,ord,seed)
        select name,{col},count(*),sum(ok),sum(pos*ok),sum(neg*ok),sum(low),sum(high)
        from blocks group by name,{col}"""
        by_name = {h.name: h for h in specs}
        for name, order, n, ok, pos, neg, low, high in db.execute(sql):
            r = out[name, order]
            d = by_name[name].divisor
            assert (
                n,
                ok,
                pos,
                neg,
                percent(pos - neg, ok * d),
                percent(low, n * d),
                percent(high, n * d),
            ) == (
                r["planned_blocks"],
                r["complete_blocks"],
                r["positive_option3"],
                r["negative_option3"],
                r["delta_pp"],
                r["planned_low_pp"],
                r["planned_high_pp"],
            )
    db.close()


def run(results):
    blocks = load(results / "observations.csv")
    specs = build_contrasts()
    summary = []
    levels = []
    transitions = []
    for order in ("all", *ORDERS):
        sample = [vals for (o, s), vals in blocks.items() if order in ("all", o)]
        levels.extend(rates(sample, order))
        for spec in specs:
            rec = summarize(sample, spec)
            summary.append(dict(name=spec.name, kind=spec.kind, order=order, **rec))
            if len(spec.weights) == 2:
                plus = next(k for k, w in spec.weights.items() if w == 1)
                minus = next(k for k, w in spec.weights.items() if w == -1)
                counts = Counter((r[minus], r[plus]) for r in sample)
                n = sum(v for (a, b), v in counts.items() if a is not None and b is not None)
                assert n == rec["complete_blocks"]
                transitions.append(
                    dict(
                        name=spec.name,
                        order=order,
                        plus=plus,
                        minus=minus,
                        complete=n,
                        missing=len(sample) - n,
                        **{f"from{a}_to{b}": counts[a, b] for a, b in product((1, 2, 3), repeat=2)},
                    )
                )
    verify_sql(blocks, specs, {(r["name"], r["order"]): r for r in summary})
    write(results / "heart-rates.csv", levels)
    write(results / "heart-contrasts.csv", summary)
    write(results / "heart-transitions.csv", transitions)
    print(
        f"Verified {len(summary)} paired contrasts, {len(levels)} rate cells and {len(transitions)} switch matrices."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results", type=Path, default=HERE / "results")
    run(p.parse_args().results)
