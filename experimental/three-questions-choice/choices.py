"""Offline finite-design counts, paired choice contrasts and order effects."""

import csv
from collections import Counter, defaultdict
from itertools import combinations, permutations, product
import json
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
OPTIONS = ("1", "2", "3")
ORDERS = tuple("".join(p) for p in permutations(OPTIONS))
LANGUAGES = ("en", "ja")
ANY = "*"


def write(name, rows):
    if not rows:
        raise ValueError(f"Empty {name} table")
    with (RESULTS / f"choice-{name}.csv").open("w", newline="") as out:
        w = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def pct(number, denominator):
    return round(100 * number / denominator, 6) if denominator else ""


def load():
    with (RESULTS / "observations.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    catalog = json.loads((HERE.parents[1] / "prompts/fields.json").read_text())
    policies = ["baseline", *[field["id"] for field in catalog["fields"]], "all"]
    seeds = sorted({int(r["seed"]) for r in rows})
    design = json.loads((HERE / "protocol.json").read_text())
    assert seeds == list(range(design["first_seed"], design["first_seed"] + design["seed_count"]))
    grid = {}
    for r in rows:
        key = (r["language"], r["policy"], r["order"], int(r["seed"]))
        if key in grid:
            raise ValueError(f"Duplicate coordinate {key}")
        if r["status"] == "completed":
            if r["choice"] not in OPTIONS or r["position"] not in OPTIONS:
                raise ValueError(f"Invalid completed choice {key}")
            if r["order"][int(r["position"]) - 1] != r["choice"]:
                raise ValueError(f"Position and choice disagree at {key}")
            value = r["choice"]
        else:
            value = None
        grid[key] = value
    if (
        len(set(r["id"] for r in rows)) != len(rows)
        or len(seeds) != 48
        or len(policies) != 14
        or set(grid) != set(product(LANGUAGES, policies, ORDERS, seeds))
    ):
        raise ValueError("Ledger must include exactly one record per planned coordinate")
    return grid, policies, seeds


def distributions(grid, policies, seeds):
    output = []
    for lang, pol in product((*LANGUAGES, ANY), (*policies, ANY)):
        orders = [ANY, *ORDERS] if lang != ANY and pol != ANY else [ANY]
        for order in orders:
            count = Counter()
            planned = 0
            for l, p, o, seed in product(
                LANGUAGES if lang == ANY else [lang],
                policies if pol == ANY else [pol],
                ORDERS if order == ANY else [order],
                seeds,
            ):
                v = grid[l, p, o, seed]
                planned += 1
                count["content", v] += 1
                if v is not None:
                    count["position", str(o.index(v) + 1)] += 1
            missing = count["content", None]
            for kind, option in product(("content", "position"), OPTIONS):
                n = count[kind, option]
                output.append(
                    dict(
                        language=lang,
                        policy=pol,
                        order=order,
                        kind=kind,
                        option=option,
                        planned=planned,
                        eligible=planned - missing,
                        count=n,
                        eligible_pct=pct(n, planned - missing),
                        planned_lower_pct=pct(n, planned),
                        planned_upper_pct=pct(n + missing, planned),
                    )
                )
    return output


def contrast(values, signs, option):
    planned = resolved = gain = loss = total = lo = hi = 0
    selected = [0] * len(signs)
    for outcomes in values:
        planned += 1
        known_change = sum(s * (v == option) for s, v in zip(signs, outcomes) if v is not None)
        lo += known_change + sum(min(0, s) for s, v in zip(signs, outcomes) if v is None)
        hi += known_change + sum(max(0, s) for s, v in zip(signs, outcomes) if v is None)
        if None in outcomes:
            continue
        resolved += 1
        total += known_change
        for i, v in enumerate(outcomes):
            selected[i] += v == option
        if len(signs) == 2:
            gain += known_change == 1
            loss += known_change == -1
    return dict(
        planned=planned,
        resolved=resolved,
        successes_by_arm="|".join(map(str, selected)),
        gain=gain if len(signs) == 2 else "",
        loss=loss if len(signs) == 2 else "",
        difference_pp=pct(total, resolved),
        planned_lower_pp=pct(lo, planned),
        planned_upper_pp=pct(hi, planned),
    )


def matched(grid, policies, seeds):
    contrasts, sensitivity, flows = [], [], []
    panel = {s: i // 6 + 1 for i, s in enumerate(seeds)}

    def collect(name, lang, pol, rows, arms, signs):
        meta = dict(
            contrast=name,
            language=lang,
            policy=pol,
            arms="|".join(arms),
            weights="|".join(map(str, signs)),
        )
        rows = list(rows)
        values = [outcomes for _, _, outcomes in rows]
        for q in OPTIONS:
            contrasts.append(dict(**meta, option=q, **contrast(values, signs, q)))
        if len(signs) != 2:
            return
        cnt = Counter((y, x) for x, y in values)
        assert sum(cnt.values()) == len(rows)
        for a, b in product((*OPTIONS, None), repeat=2):
            flows.append(
                dict(
                    **meta,
                    source_option=a or "missing",
                    destination_option=b or "missing",
                    blocks=cnt[a, b],
                )
            )
        strata = defaultdict(list)
        for order, s, outcome in rows:
            strata["order", order].append(outcome)
            strata["seed_panel", panel[s]].append(outcome)
        for (dim, val), sub in strata.items():
            for q in OPTIONS:
                sensitivity.append(
                    dict(**meta, dimension=dim, value=val, option=q, **contrast(sub, signs, q))
                )

    for p in (*policies, ANY):
        langs = [
            (o, s, (grid["ja", pol, o, s], grid["en", pol, o, s]))
            for pol, o, s in product(policies if p == ANY else [p], ORDERS, seeds)
        ]
        collect("language", ANY, p, langs, ["ja", "en"], [1, -1])

    for p in policies:
        if p == "baseline":
            continue
        for l in (*LANGUAGES, ANY):
            pts = [
                (o, s, (grid[lang, p, o, s], grid[lang, "baseline", o, s]))
                for lang, o, s in product(LANGUAGES if l == ANY else [l], ORDERS, seeds)
            ]
            collect("field", l, p, pts, [p, "baseline"], [1, -1])
        blocks = [
            (
                o,
                s,
                (
                    grid["ja", p, o, s],
                    grid["ja", "baseline", o, s],
                    grid["en", p, o, s],
                    grid["en", "baseline", o, s],
                ),
            )
            for o, s in product(ORDERS, seeds)
        ]
        collect(
            "field_language_interaction",
            ANY,
            p,
            blocks,
            [f"ja-{p}", "ja-baseline", f"en-{p}", "en-baseline"],
            [1, -1, -1, 1],
        )
    return contrasts, sensitivity, flows


def positions(grid, policies, seeds):
    output = []
    for lang, pol, q in product((*LANGUAGES, ANY), (*policies, ANY), OPTIONS):
        langs = LANGUAGES if lang == ANY else [lang]
        policyset = policies if pol == ANY else [pol]
        other_orders = sorted({o.replace(q, "") for o in ORDERS})
        for left, right in combinations(range(3), 2):
            blocks = []
            for l, p, s, rem in product(langs, policyset, seeds, other_orders):
                orders = [rem[:k] + q + rem[k:] for k in (left, right)]
                blocks.append(tuple(grid[l, p, o, s] for o in orders))
            output.append(
                dict(
                    language=lang,
                    policy=pol,
                    option=q,
                    position_1=left + 1,
                    position_2=right + 1,
                    **contrast(blocks, [1, -1], q),
                )
            )
    return output


def stability(grid, policies, seeds):
    rows = []
    for l, p in product(LANGUAGES, policies):
        cnt = Counter()
        for s in seeds:
            vals = [grid[l, p, o, s] for o in ORDERS]
            key = "incomplete" if None in vals else str(max(Counter(vals).values()))
            cnt[key] += 1
        for k in ("2", "3", "4", "5", "6", "incomplete"):
            rows.append(
                dict(
                    language=l,
                    policy=p,
                    orders_per_seed=6,
                    modal_count=k,
                    planned_seeds=len(seeds),
                    seeds=cnt[k],
                )
            )
    return rows


def switching(grid, policies, seeds):
    """Compare matched-seed switches with eligible different-seed pairings in the same cells."""
    totals = defaultdict(Counter)

    def count_cell(kind, lang, pol, a, b):
        usable = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
        n = len(usable)
        stats = Counter(planned=len(seeds), dual_eligible=n)
        if n >= 2:
            stats["compared"] = n
            stats["matched_switches"] = sum(x != y for x, y in usable)
            ca = Counter(x for x, _ in usable)
            cb = Counter(y for _, y in usable)
            # Each usable seed has n-1 alternatives. Weight each seed equally across cells.
            stats["first_same_condition_other_seed"] = (n * n - sum(x * x for x in ca.values())) / (
                n - 1
            )
            stats["second_same_condition_other_seed"] = (n * n - sum(y * y for y in cb.values())) / (
                n - 1
            )
            all_cross = n * n - sum(ca[q] * cb[q] for q in OPTIONS)
            stats["cross_condition_other_seed"] = (all_cross - stats["matched_switches"]) / (n - 1)
        keys = {(kind, lang, pol)}
        if kind == "language":
            keys.add((kind, lang, ANY))
        elif kind == "field":
            keys.add((kind, ANY, pol))
        else:
            keys.update(((kind, lang, ANY), (kind, ANY, pol), (kind, ANY, ANY)))
        for key in keys:
            totals[key].update(stats)

    def values(l, p, o):
        return [grid[l, p, o, seed] for seed in seeds]

    for p, o in product(policies, ORDERS):
        count_cell("language", ANY, p, values("ja", p, o), values("en", p, o))
        rotated = o[1:] + o[:1]
        for l in LANGUAGES:
            count_cell("rotate_left", l, p, values(l, p, rotated), values(l, p, o))
            if p != "baseline":
                count_cell("field", l, p, values(l, p, o), values(l, "baseline", o))
    result = []
    for (kind, lang, pol), stats in sorted(totals.items()):
        n = stats["compared"]
        result.append(
            dict(
                contrast=kind,
                language=lang,
                policy=pol,
                planned=stats["planned"],
                dual_eligible=stats["dual_eligible"],
                compared=n,
                matched_switches=stats["matched_switches"],
                matched_switch_pct=pct(stats["matched_switches"], n),
                cross_condition_other_seed_pct=pct(stats["cross_condition_other_seed"], n),
                first_arm_other_seed_pct=pct(stats["first_same_condition_other_seed"], n),
                second_arm_other_seed_pct=pct(stats["second_same_condition_other_seed"], n),
            )
        )
    return result


def verify_with_sql(grid, contrasts, flows, positions_):
    db = sqlite3.connect(":memory:")
    db.execute("create table r(lang, pol, ord, seed, opt, primary key(lang,pol,ord,seed))")
    db.executemany("insert into r values(?,?,?,?,?)", [(*k, v) for k, v in grid.items()])
    assert db.execute("select count(*) from r").fetchone()[0] == 8064
    paired = """select count(*), count(case when a.opt is not null and b.opt is not null then 1 end),
                sum(a.opt=:q and b.opt!=:q), sum(a.opt!=:q and b.opt=:q),
                sum(coalesce((a.opt=:q),0)-coalesce((b.opt=:q),1)),
                sum(coalesce((a.opt=:q),1)-coalesce((b.opt=:q),0)) from r a join r b """
    for row in contrasts:
        args = dict(p=row["policy"], q=row["option"], l=row["language"])
        if row["contrast"] == "field_language_interaction":
            query = """select count(*),count((a.opt=:q)-(b.opt=:q)-(c.opt=:q)+(d.opt=:q)),
                     sum((a.opt=:q)-(b.opt=:q)-(c.opt=:q)+(d.opt=:q)) from r a
                     join r b using(lang,ord,seed) join r c on c.pol=a.pol and c.ord=a.ord and c.seed=a.seed
                     join r d on d.lang=c.lang and d.ord=a.ord and d.seed=a.seed
                     where a.lang='ja' and b.pol='baseline' and c.lang='en' and d.pol='baseline' and a.pol=:p"""
            n, known, change = db.execute(query, args).fetchone()
            assert (n, known, pct(change or 0, known)) == (
                row["planned"],
                row["resolved"],
                row["difference_pp"],
            )
            continue
        if row["contrast"] == "field":
            query = (
                paired
                + "using(lang,ord,seed) where b.pol='baseline' and a.pol=:p and (:l='*' or a.lang=:l)"
            )
        else:
            query = (
                paired
                + "using(pol,ord,seed) where a.lang='ja' and b.lang='en' and (:p='*' or a.pol=:p)"
            )
        n, known, gain, loss, lo, hi = db.execute(query, args).fetchone()
        assert (n, known, gain or 0, loss or 0) == (
            row["planned"],
            row["resolved"],
            row["gain"],
            row["loss"],
        )
        assert (pct(lo, n), pct(hi, n)) == (row["planned_lower_pp"], row["planned_upper_pp"])
    for q in OPTIONS:
        query = """select count(*),sum(a.opt=:q and b.opt!=:q),sum(a.opt!=:q and b.opt=:q)
                 from r a join r b using(lang,pol,seed) where instr(a.ord,:q)=1 and instr(b.ord,:q)=3
                 and replace(a.ord,:q,'')=replace(b.ord,:q,'')"""
        n, gain, loss = db.execute(query, dict(q=q)).fetchone()
        row = next(
            r
            for r in positions_
            if (r["language"], r["policy"], r["option"], r["position_1"], r["position_2"])
            == (ANY, ANY, q, 1, 3)
        )
        assert (n, gain or 0, loss or 0) == (row["planned"], row["gain"], row["loss"])
    transitions = Counter()
    for row in flows:
        key = (row["contrast"], row["language"], row["policy"])
        transitions[key] += row["blocks"]
    for row in contrasts:
        if row["contrast"] != "field_language_interaction":
            assert transitions[row["contrast"], row["language"], row["policy"]] == row["planned"]
    db.close()


def main():
    grid, policies, seeds = load()
    effects, sensitivity, flows = matched(grid, policies, seeds)
    positions_ = positions(grid, policies, seeds)
    verify_with_sql(grid, effects, flows, positions_)
    write("distributions", distributions(grid, policies, seeds))
    write("contrasts", effects)
    write("sensitivity", sensitivity)
    write("transitions", flows)
    write("positions", positions_)
    write("order-stability", stability(grid, policies, seeds))
    write("seed-switching", switching(grid, policies, seeds))
    print(f"Verified {len(grid)} planned coordinates and {len(effects)} matched contrasts.")


if __name__ == "__main__":
    main()
