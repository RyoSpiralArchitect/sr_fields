"""Replay the paired English HeartField clause contrasts from the published ledger."""

from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from hashlib import sha256
from itertools import permutations, product
import json
from math import sqrt
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
RESULT = HERE / "results"
SEEDS = tuple(range(93101, 93133))
ORDERS = tuple("".join(p) for p in permutations("123"))
SCENES = ("none", "heard", "bounds", "both")
MOVES = ("none", "ack", "wait", "both")
VERSIONS = ("src", "alt")
# Two-sided 95% Student quantiles for 1 through 31 degrees of freedom.
T975 = (None, 12.7062, 4.3027, 3.1824, 2.7764, 2.5706, 2.4469, 2.3646,
        2.3060, 2.2622, 2.2281, 2.2010, 2.1788, 2.1604, 2.1448, 2.1314,
        2.1199, 2.1098, 2.1009, 2.0930, 2.0860, 2.0796, 2.0739, 2.0687,
        2.0639, 2.0595, 2.0555, 2.0518, 2.0484, 2.0452, 2.0423, 2.0395)


def arm(version, scene, move):
    if scene == move == "none":
        return "src-none-none"
    return f"{version}-{scene}-{move}"


ARMS = sorted({arm(v, s, m) for v, s, m in product(VERSIONS, SCENES, MOVES)}
              | {"baseline", "intact", "neutral-neutral", "neutral-both", "both-neutral"})
assert len(ARMS) == 36


@dataclass
class Contrast:
    name: str
    weights: dict
    denominator: int = 1
    pair: tuple = ()

    @property
    def terms(self):
        return {a: w for a, w in self.weights.items() if w}


def linear(name, parts, denominator=1):
    # Retain canceled terms in the dict for the common-support eligibility check.
    weights = Counter()
    for factor, operand in parts:
        assert operand.denominator == 1
        for a, w in operand.weights.items():
            weights[a] += factor * w
    return Contrast(name, dict(weights), denominator)


def pair(name, before, after):
    return Contrast(name, {after: 1, before: -1}, pair=(before, after))


def did(name, both, scene, move, empty):
    return Contrast(name, {both: 1, scene: -1, move: -1, empty: 1})


def contrasts():
    out = [pair("intact-minus-baseline", "baseline", "intact")]
    by_version = {}
    focus_by_version = {}
    for version in VERSIONS:
        grid = {}
        for scene, move in [*product(("heard", "bounds"), ("ack", "wait")), ("both", "both")]:
            name = f"{version}-{scene}-x-{move}"
            grid[scene, move] = did(name, arm(version, scene, move), arm(version, scene, "none"),
                                    arm(version, "none", move), arm(version, "none", "none"))
        out.extend(grid.values())
        by_version[version] = grid
        target = grid["heard", "ack"]
        other = [grid[idx] for idx in (("heard", "wait"), ("bounds", "ack"), ("bounds", "wait"))]
        focus_parts = [(3, target), *((-1, x) for x in other)]
        focus_by_version[version] = focus_parts
        out.append(linear(f"{version}-heard-ack-minus-mean-other", focus_parts, 3))
        for other_did in other:
            out.append(linear(f"{target.name}-minus-{other_did.name}",
                              [(1, target), (-1, other_did)]))
        for scene, move in product(SCENES, MOVES[1:]):
            out.append(pair(f"{version}-add-{move}-given-{scene}",
                            arm(version, scene, "none"), arm(version, scene, move)))
        out.append(pair(f"{version}-two-lines-minus-empty", arm(version, "none", "none"),
                        arm(version, "both", "both")))
    for idx, src in by_version["src"].items():
        alt = by_version["alt"][idx]
        out.append(linear(f"{alt.name}-minus-src", [(1, alt), (-1, src)]))
    focus_difference = focus_by_version["alt"] + [(-w, c) for w, c in focus_by_version["src"]]
    out.append(linear("alt-minus-src-heard-ack-versus-mean-other", focus_difference, 3))
    neutral = did("source-two-lines-versus-neutral-texts", "src-both-both",
                  "both-neutral", "neutral-both", "neutral-neutral")
    out.extend([neutral, linear("neutral-reference-minus-empty-reference",
                                [(1, neutral), (-1, by_version["src"]["both", "both"])])])
    for before, after in [
        ("neutral-neutral", "both-neutral"), ("neutral-neutral", "neutral-both"),
        ("neutral-both", "src-both-both"), ("both-neutral", "src-both-both"),
        ("neutral-neutral", "src-both-both"),
    ]:
        out.append(pair(f"{after}-minus-{before}", before, after))
    assert len(out) == len({s.name for s in out})
    assert all(sum(s.weights.values()) == 0 and set(s.weights) <= set(ARMS) for s in out)
    return out


def read():
    coverage = json.loads((RESULT / "coverage.json").read_text())
    path = RESULT / "observations.csv"
    assert sha256(path.read_bytes()).hexdigest() == coverage["observations_sha256"]
    lookup, ids, statuses = defaultdict(dict), set(), Counter()
    with path.open(newline="") as handle:
        for r in csv.DictReader(handle):
            coord = (int(r["seed"]), r["order"])
            policy = r["policy"]
            assert coord[0] in SEEDS and coord[1] in ORDERS and policy in ARMS
            assert policy not in lookup[coord] and r["id"] not in ids and r["language"] == "en"
            ids.add(r["id"])
            statuses[r["status"]] += 1
            choice = None
            if r["status"] == "completed":
                position = int(r["position"])
                assert 1 <= position <= 3 and r["reason"].strip()
                assert coord[1][position - 1] == r["choice"]
                choice = int(r["choice"])
            else:
                assert not r["choice"]
            lookup[coord][policy] = choice
    assert len(ids) == coverage["planned"] == coverage["sent"] == len(SEEDS) * len(ORDERS) * len(ARMS)
    assert statuses == coverage["status"]
    assert set(lookup) == set(product(SEEDS, ORDERS))
    assert all(set(values) == set(ARMS) for values in lookup.values())
    return lookup


def write(name, rows):
    with (RESULT / name).open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def percentage(n, d):
    return round(100 * n / d, 6) if d else ""


def subgroups():
    yield "all", ORDERS
    for i in range(3):
        yield f"position-{i + 1}", tuple(o for o in ORDERS if o[i] == "3")
    for order in ORDERS:
        yield f"order-{order}", (order,)


def arm_rate(name, coords, blocks, policy):
    counts = Counter(blocks[k][policy] for k in coords)
    n = len(coords)
    valid = n - counts[None]
    rates = {}
    for c in (1, 2, 3):
        rates.update({f"choice{c}": counts[c], f"choice{c}_pct": percentage(counts[c], valid)})
    return dict(subgroup=name, policy=policy, planned=n, eligible=valid, unknown=counts[None], **rates,
                option3_planned_low_pct=percentage(counts[3], n),
                option3_planned_high_pct=percentage(counts[3] + counts[None], n))


def estimate(group, orders, blocks, spec):
    coord_scores, seed_means = [], []
    transition = Counter()
    low = high = 0
    terms = spec.terms
    divisor = spec.denominator
    for seed in SEEDS:
        values = []
        for order in orders:
            row = blocks[seed, order]
            known = sum(w for a, w in terms.items() if row[a] == 3)
            low += known + sum(w for a, w in terms.items() if w < 0 and row[a] is None)
            high += known + sum(w for a, w in terms.items() if w > 0 and row[a] is None)
            if all(row[a] is not None for a in spec.weights):
                value = known / divisor
                values.append(value)
                if spec.pair:
                    before, after = spec.pair
                    transition[row[before], row[after]] += 1
        if len(values) == len(orders):
            seed_means.append(mean(values) * 100)
        coord_scores.extend(values)
    planned, n = len(SEEDS) * len(orders), len(coord_scores)
    seed_count = len(seed_means)
    interval_low = interval_high = center = ""
    if seed_count:
        center = mean(seed_means)
        if seed_count > 1:
            half = T975[seed_count - 1] * stdev(seed_means) / sqrt(seed_count)
            interval_low, interval_high = round(center - half, 6), round(center + half, 6)
        center = round(center, 6)
    gain = loss = ""
    transition_rows = []
    if spec.pair:
        gain = sum(transition[c, 3] for c in (1, 2))
        loss = sum(transition[3, c] for c in (1, 2))
        assert sum(transition.values()) == n and gain - loss == sum(coord_scores)
        for before, after in product((1, 2, 3), repeat=2):
            transition_rows.append(dict(subgroup=group, contrast=spec.name, before_arm=spec.pair[0],
                                        after_arm=spec.pair[1], before_choice=before, after_choice=after,
                                        count=transition[before, after], complete_pairs=n))
    estimate_row = dict(subgroup=group, contrast=spec.name, planned_blocks=planned,
                        complete_blocks=n, delta_pp=percentage(sum(coord_scores), n),
                        planned_low_pp=percentage(low, planned * divisor),
                        planned_high_pp=percentage(high, planned * divisor),
                        complete_seeds=seed_count, seed_mean_pp=center, t95_low_pp=interval_low,
                        t95_high_pp=interval_high, paired_into3=gain, paired_from3=loss)
    return estimate_row, transition_rows


def main():
    blocks = read()
    specs = contrasts()
    rates, estimates, transitions, weights = [], [], [], []
    for spec in specs:
        for a, w in sorted(spec.weights.items()):
            weights.append(dict(contrast=spec.name, required_arm=a, numerator=w, denominator=spec.denominator))
    for group, orders in subgroups():
        coords = list(product(SEEDS, orders))
        rates.extend(arm_rate(group, coords, blocks, a) for a in ARMS)
        for spec in specs:
            row, switches = estimate(group, orders, blocks, spec)
            estimates.append(row)
            transitions.extend(switches)
    write("arm-rates.csv", rates)
    write("clause-contrasts.csv", estimates)
    write("choice-transitions.csv", transitions)
    write("contrast-weights.csv", weights)
    print(f"Verified {sum(map(len, blocks.values()))} observations, {len(specs)} contrasts, {len(rates)} arm/subgroup summaries.")


if __name__ == "__main__":
    main()
