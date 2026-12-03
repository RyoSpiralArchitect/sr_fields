"""Count reason-word families and partition matched changes by choice transitions."""

from collections import defaultdict
from hashlib import sha256
from itertools import product
from math import sqrt
from pathlib import Path
import re
from statistics import mean, stdev
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "heart-followup")]
from atlas_common import RESULTS, load
from first_round import SCENES, SIGNALS
from fresh_reasons import EXTRA
from reasons import OPTIONS, PATTERNS, normalize, write_table

EXPANDED_JA = {
    "sharing": r"共有|分かち合|わかち合|分け合|シェア",
    "reflection": r"内省|内観|振り返|ふり返|振りかえ|省み|見つめ直|見つめなお",
    "meaning": r"意味|意義",
    "story": r"物語|ストーリー",
}
RULES = {
    **PATTERNS,
    **{k: {"en": en, "ja": EXPANDED_JA[k]} for k, en in EXTRA.items()},
    "curiosity": {
        "en": r"\b(?:curious(?:ly)?|curiosity)\b",
        "ja": r"好奇心|興味|気になる|知りたい",
    },
    **{
        s: {lang: patterns[i] for lang, patterns in SCENES.items()}
        for i, s in enumerate(SIGNALS)
    },
}
COMPILED = {
    lang: [re.compile(rule[lang]) for rule in RULES.values()] for lang in OPTIONS
}
ORDER = tuple(product("123", repeat=2))
T975 = {32: 2.039513, 48: 2.011741}
FULL = {"initial": "HeartField", "lines": "real-1111", "clauses": "intact"}
ANCHOR = {"initial": "baseline", "lines": "real-0000", "clauses": "src-none-none"}


def markers(row):
    lang = row["language"]
    text = normalize(row["reason"])
    for option in OPTIONS[lang]:
        text = text.replace(normalize(option).rstrip("?"), " ")
    return tuple(int(pattern.search(text) is not None) for pattern in COMPILED[lang])


def pairs_to_compare(study, arms):
    anchor = ANCHOR[study]
    for arm in sorted(arms - {anchor}):
        yield "anchor", arm, anchor, [(arm, anchor)]
    if study != "initial":
        yield "replication", FULL[study], "baseline", [(FULL[study], "baseline")]
    if study == "clauses":
        for first in sorted(a for a in arms if a.startswith("alt-")):
            second = "src-" + first[4:]
            yield "wording", first, second, [(first, second)]
        for active, ref in [
            ("src-both-both", "neutral-neutral"),
            ("src-both-both", "both-neutral"),
            ("src-both-both", "neutral-both"),
        ]:
            yield "control", active, ref, [(active, ref)]
    if study == "lines":
        for first in sorted(a for a in arms if a.startswith("real-")):
            ref = "alias-" + first[5:]
            yield "name", first, ref, [(first, ref)]
        yield "context", "all", "other11", [("all", "other11")]
        for i, label in enumerate(
            ("name", "applicability", "acknowledgment", "decline", "warmth")
        ):
            edges = []
            for bits in product("01", repeat=5):
                if bits[i] != "1":
                    continue

                def key(b):
                    return ("real-" if b[0] == "1" else "alias-") + "".join(b[1:])

                ref = list(bits)
                ref[i] = "0"
                edges.append((key(bits), key(ref)))
            yield "factor", label + "-on", label + "-off", edges


def pct(value, n):
    return round(100 * value / n, 5) if n else ""


def decompose(meta, pairs, edges):
    n = len(pairs)
    by_seed = defaultdict(list)
    for a, b in pairs:
        by_seed[a["seed"]].append((a, b))
    expected = 6 * edges
    assert all(len(part) == expected for part in by_seed.values())
    assert len(by_seed) in T975
    rows = []
    transitions = []
    for idx, name in enumerate(RULES):
        cells = {choices: [0, 0, 0, 0, 0] for choices in ORDER}
        seed_deltas = []
        for cluster in by_seed.values():
            net = 0
            for a, b in cluster:
                av, bv = a["markers"][idx], b["markers"][idx]
                counts = cells[b["choice"], a["choice"]]
                counts[0] += 1
                counts[1] += av
                counts[2] += bv
                counts[3] += av > bv
                counts[4] += av < bv
                net += av - bv
            seed_deltas.append(100 * net / expected)
        strata = {}
        for same in (True, False):
            vals = [v for (bc, ac), v in cells.items() if (bc == ac) == same]
            strata[same] = tuple(map(sum, zip(*vals)))
        sn, sa, sb, sg, sl = strata[True]
        tn, ta, tb, tg, tl = strata[False]
        delta = sa + ta - sb - tb
        assert sn + tn == n and sg - sl == sa - sb and tg - tl == ta - tb
        estimate = 100 * delta / n
        assert abs(mean(seed_deltas) - estimate) < 1e-9
        width = T975[len(by_seed)] * stdev(seed_deltas) / sqrt(len(by_seed))
        rows.append(
            dict(
                **meta,
                family=name,
                n=n,
                same_n=sn,
                switch_n=tn,
                arm_hits=sa + ta,
                ref_hits=sb + tb,
                same_arm_hits=sa,
                same_ref_hits=sb,
                switch_arm_hits=ta,
                switch_ref_hits=tb,
                same_gains=sg,
                same_losses=sl,
                switch_gains=tg,
                switch_losses=tl,
                delta_pp=pct(delta, n),
                same_contribution_pp=pct(sa - sb, n),
                switch_contribution_pp=pct(ta - tb, n),
                same_conditional_pp=pct(sa - sb, sn),
                switch_conditional_pp=pct(ta - tb, tn),
                seed_t95_low_pp=round(estimate - width, 5),
                seed_t95_high_pp=round(estimate + width, 5),
            )
        )
        # Wide format keeps all nine denominators, including empty transition cells.
        data = dict(**meta, family=name)
        for (bc, ac), counts in cells.items():
            data[f"ref{bc}_arm{ac}"] = "/".join(map(str, counts))
        transitions.append(data)
    return rows, transitions


def illustrative_pairs(groups):
    # These contrasts describe some of the larger changes seen in the completed runs.
    targets = (
        ("initial", "en", "GentleField", "baseline", "curiosity", -1),
        ("initial", "ja", "HeartField", "baseline", "reception", 1),
        ("initial", "ja", "GroundField", "baseline", "exchange", 1),
        ("clauses", "en", "alt-bounds-none", "src-bounds-none", "curiosity", 1),
    )
    examples = []
    for study, lang, arm, ref, marker, direction in targets:
        current, base = groups[study, lang][arm], groups[study, lang][ref]
        idx = tuple(RULES).index(marker)
        eligible = [
            (a, base[k])
            for k, a in current.items()
            if a["choice"] == base[k]["choice"]
            and a["markers"][idx] - base[k]["markers"][idx] == direction
        ]
        a, b = min(
            eligible,
            key=lambda pair: sha256(
                ("wording-atlas-family-example|" + pair[0]["id"]).encode()
            ).digest(),
        )
        examples.append(
            dict(
                study=study,
                language=lang,
                arm=arm,
                reference=ref,
                family=marker,
                direction=direction,
                eligible=len(eligible),
                choice=a["choice"],
                seed=a["seed"],
                order=a["order"],
                arm_id=a["id"],
                ref_id=b["id"],
                arm_reason=a["reason"],
                ref_reason=b["reason"],
            )
        )
    return examples


def main():
    groups = defaultdict(lambda: defaultdict(dict))
    ledger = load()
    for row in ledger:
        if row["status"] != "completed":
            raise ValueError(
                "This replay expects the fully eligible, hash-checked ledgers."
            )
        g = groups[row["study"], row["language"]][row["policy"]]
        coord = (row["seed"], row["order"])
        assert coord not in g
        g[coord] = dict(row, markers=markers(row))
    comparisons, transitions, levels = [], [], []
    for (study, lang), grouped in sorted(groups.items()):
        for arm, rows in sorted(grouped.items()):
            for choice in ("all", "1", "2", "3"):
                subset = [
                    r for r in rows.values() if choice == "all" or r["choice"] == choice
                ]
                vals = dict.fromkeys(RULES, 0)
                if subset:
                    vals = dict(
                        zip(RULES, map(sum, zip(*(r["markers"] for r in subset))))
                    )
                levels.append(
                    dict(
                        study=study,
                        language=lang,
                        policy=arm,
                        choice=choice,
                        n=len(subset),
                        **vals,
                    )
                )
        for kind, arm, ref, edges in pairs_to_compare(study, set(grouped)):
            pairs = []
            for active, base in edges:
                aa, bb = grouped[active], grouped[base]
                assert aa.keys() == bb.keys()
                pairs.extend((aa[k], bb[k]) for k in sorted(aa))
            info = dict(
                study=study, language=lang, contrast=kind, arm=arm, reference=ref
            )
            change, cells = decompose(info, pairs, len(edges))
            comparisons.extend(change)
            transitions.extend(cells)
    RESULTS.mkdir(exist_ok=True)
    write_table(RESULTS / "families-examples.csv", illustrative_pairs(groups))
    write_table(RESULTS / "families-levels.csv", levels)
    write_table(RESULTS / "families-paired.csv", comparisons)
    write_table(RESULTS / "families-transitions.csv", transitions)
    print(
        f"{len(ledger)} reasons; {len(RULES)} word families; {len(comparisons) // len(RULES)} contrasts"
    )


if __name__ == "__main__":
    main()
