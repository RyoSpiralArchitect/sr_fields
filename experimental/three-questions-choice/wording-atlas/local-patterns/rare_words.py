"""Look for low-frequency phrases that recur at the same canonical choice on separate seeds."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from atlas_common import load
from phrases import INTACT, MENU, REFERENCE, STOP, candidates, prompt_hashes, schedule
from reasons import normalize, write_table

RESULTS = HERE / "results"
LATER = {"initial": ("lines", "clauses"), "lines": ("clauses",), "clauses": ()}
JA_UNIT = re.compile(r"[一-龯々〆ヵヶァ-ヺー]+")


@lru_cache(maxsize=None)
def units(lang, reason):
    terms = candidates(reason, lang)
    if lang == "en":
        return {
            t for t in terms if t.split()[0] not in STOP and t.split()[-1] not in STOP
        }
    text = normalize(reason)
    for phrase in MENU[lang]:
        text = text.replace(phrase, "|")
    return terms.intersection(JA_UNIT.findall(text))


@dataclass(frozen=True)
class Pick:
    study: str
    lang: str
    arm: str
    ref: str
    choice: str
    term: str
    direction: str
    discovery_pairs: int
    global_hits: int
    global_n: int
    favored_hits: int
    favored_seeds: int
    distinct_texts: int

    def rank(self):
        return (
            -self.favored_seeds,
            -self.favored_hits,
            -self.distinct_texts,
            self.global_hits,
            -len(self.term),
            self.term,
            self.arm,
            self.ref,
            self.choice,
        )

    def identity(self):
        return (
            self.study,
            self.lang,
            self.arm,
            self.ref,
            self.choice,
            self.direction,
            self.term,
        )


def discover(contrast, group, global_hits, global_n):
    study, lang, arm, ref, choice = contrast
    if len(group) < 24:
        return
    only = [defaultdict(list), defaultdict(list)]
    for a, b in group:
        left, right = units(lang, a["reason"]), units(lang, b["reason"])
        for words, dest, row in (
            (left - right, only[0], a),
            (right - left, only[1], b),
        ):
            for term in words:
                if 100 * global_hits[term] <= global_n:
                    dest[term].append(row)
    for side, direction in enumerate(("rises", "falls")):
        for term, rows in only[side].items():
            if term in only[1 - side] or not 4 <= len(rows) <= 10:
                continue
            n_seeds = len({r["seed"] for r in rows})
            n_texts = len({normalize(r["reason"]) for r in rows})
            if n_seeds >= 3 and n_texts >= 3:
                yield Pick(
                    study,
                    lang,
                    arm,
                    ref,
                    choice,
                    term,
                    direction,
                    len(group),
                    global_hits[term],
                    global_n,
                    len(rows),
                    n_seeds,
                    n_texts,
                )


def evaluate(p, pairs, target, arm, ref):
    kept = [(a, b) for a, b in pairs if a["choice"] == p.choice]
    sides = ([], [])
    both = 0
    for a, b in kept:
        a_hit = p.term in units(p.lang, a["reason"])
        b_hit = p.term in units(p.lang, b["reason"])
        if a_hit and b_hit:
            both += 1
        elif a_hit or b_hit:
            sides[0 if a_hit else 1].append((a, b))
    favored, opposite = sides if p.direction == "rises" else reversed(sides)
    n_seed = len({a["seed"] for a, b in favored})
    delta = len(favored) - len(opposite)
    result = dict(
        discovery_study=p.study,
        language=p.lang,
        discovery_arm=p.arm,
        discovery_reference=p.ref,
        canonical_choice=p.choice,
        phrase=p.term,
        direction=p.direction,
        evaluation_study=target,
        arm=arm,
        reference=ref,
        n_pairs=len(kept),
        arm_hits=both + len(sides[0]),
        ref_hits=both + len(sides[1]),
        favored_only=len(favored),
        opposite_only=len(opposite),
        distinct_favored_seeds=n_seed,
        sign=("same" if delta > 0 else "reversed" if delta < 0 else "tie")
        if kept
        else "no pairs",
        stable=int(delta > 0 and n_seed >= 3),
    )
    example = None
    if favored:
        a, b = min(
            favored,
            key=lambda pair: sha256("|".join(r["id"] for r in pair).encode()).digest(),
        )
        example = dict(
            **result,
            arm_id=a["id"],
            ref_id=b["id"],
            order=a["order"],
            seed=a["seed"],
            arm_reason=a["reason"],
            ref_reason=b["reason"],
        )
    return result, example


def modifier_context(groups):
    """Resolve the adjective in two selected, superficially similar English phrases."""
    rows = []
    for study, arm in (("initial", "HeartField"), *INTACT.items()):
        for fold in ("discovery", "heldout", "all"):
            matched = [
                (a, b)
                for a, b in schedule(groups, study, "en", arm, "baseline", fold)
                if a["choice"] == "2"
            ]
            for noun in ("exploration", "understanding"):
                counts = Counter()
                for a, b in matched:
                    nouns, phrases = [], []
                    for response in (a, b):
                        text = normalize(response["reason"])
                        nouns.append(bool(re.search(rf"\b{noun}\b", text)))
                        phrases.append("deeper " + noun in units("en", text))
                    assert all(
                        not hit or present for hit, present in zip(phrases, nouns)
                    )
                    counts.update(
                        dict(
                            arm_noun=nouns[0],
                            ref_noun=nouns[1],
                            both_noun=all(nouns),
                            arm_phrase=phrases[0],
                            ref_phrase=phrases[1],
                            both_noun_arm_phrase=all(nouns) and phrases[0],
                            both_noun_ref_phrase=all(nouns) and phrases[1],
                        )
                    )
                rows.append(
                    dict(
                        study=study,
                        arm=arm,
                        reference="baseline",
                        seeds=fold,
                        canonical_choice="2",
                        n_pairs=len(matched),
                        noun=noun,
                        **counts,
                    )
                )
    return rows


def main():
    rows = load()
    by = defaultdict(dict)
    freq = defaultdict(Counter)
    counts = Counter()
    for row in rows:
        st, lg, field = row["study"], row["language"], row["policy"]
        coord = int(row["seed"]), row["order"]
        by[st, lg, field][coord] = row
        if row["status"] == "completed" and coord[0] % 2:
            counts[st, lg] += 1
            freq[st, lg].update(units(lg, row["reason"]))
    contrasts = [(s, l, a, REFERENCE[s]) for s, l, a in sorted(by) if a != REFERENCE[s]]
    contrasts.extend((s, "en", a, "baseline") for s, a in INTACT.items())
    anchors = {
        ("initial", "en", "HeartField", "baseline"),
        ("lines", "en", INTACT["lines"], "baseline"),
    }
    pool = defaultdict(list)
    for st, lg, arm, ref in contrasts:
        odd = schedule(by, st, lg, arm, ref, "discovery")
        for choice in "123":
            filtered = [(a, b) for a, b in odd if a["choice"] == choice]
            for item in discover(
                (st, lg, arm, ref, choice), filtered, freq[st, lg], counts[st, lg]
            ):
                pool[st, lg, "all arms", item.direction].append(item)
                if (st, lg, arm, ref) in anchors:
                    pool[st, lg, "intact/common", item.direction].append(item)
    selections, heldout, transfers, examples = [], [], [], []
    chosen = {}
    hashes = prompt_hashes()
    for st, lg in sorted(counts):
        scopes = ["all arms"]
        if (st, lg) in {(s, l) for s, l, _, _ in anchors}:
            scopes.append("intact/common")
        for scope, direction in product(scopes, ("rises", "falls")):
            options = pool[st, lg, scope, direction]
            item = min(options, key=Pick.rank, default=None)
            info = dict(
                study=st,
                language=lg,
                scope=scope,
                direction=direction,
                eligible_candidates=len(options),
            )
            fields = [
                "arm",
                "ref",
                "choice",
                "term",
                "discovery_pairs",
                "global_hits",
                "global_n",
                "favored_hits",
                "favored_seeds",
                "distinct_texts",
            ]
            selections.append(
                dict(
                    **info,
                    **{key: getattr(item, key) if item else "" for key in fields},
                )
            )
            if item:
                chosen[item.identity()] = item
    assert len(selections) == 12
    for item in chosen.values():
        st, lg, arm, ref = item.study, item.lang, item.arm, item.ref
        even = schedule(by, st, lg, arm, ref, "heldout")
        row, example = evaluate(item, even, st, arm, ref)
        heldout.append(row)
        if example:
            examples.append(example)
        if lg != "en":
            continue
        for later in LATER[st]:
            reverse = {val: key for key, val in hashes[later].items()}
            target_arm, target_ref = (
                reverse.get(hashes[st][field]) for field in (arm, ref)
            )
            if target_arm is None or target_ref is None:
                continue
            peers = schedule(by, later, lg, target_arm, target_ref, "all")
            row, _ = evaluate(item, peers, later, target_arm, target_ref)
            transfers.append(row)
    RESULTS.mkdir(exist_ok=True)
    write_table(RESULTS / "words-selections.csv", selections)
    write_table(RESULTS / "words-holdout.csv", heldout)
    write_table(RESULTS / "words-transfer.csv", transfers)
    write_table(RESULTS / "words-examples.csv", examples)
    write_table(RESULTS / "words-modifier-context.csv", modifier_context(by))
    print(
        f"{len(chosen)} distinct selections, {sum(x['stable'] for x in heldout)} stable in the even-seed subset, "
        f"{len(transfers)} transfers and {len(examples)} examples."
    )


if __name__ == "__main__":
    main()
