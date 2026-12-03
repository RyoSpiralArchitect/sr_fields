"""Discover phrases on odd seeds and measure their paired counts on other seeds."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from atlas_common import RESULTS, load

sys.path.insert(0, str(HERE.parent))
from reasons import OPTIONS, normalize, write_table


REFERENCE = {"initial": "baseline", "lines": "real-0000", "clauses": "src-none-none"}
INTACT = {"lines": "real-1111", "clauses": "intact"}
STOP = set(
    "a an the of and or nor to for in from on at with by as is are am were was be "
    "been being it its this that these those they them their my i me we us our he "
    "she his her you your when how why where who which what than then so but also "
    "both can could would will should may might has have had do does did because "
    "choose choosing chosen chose pick picked option options number question".split()
)
MENU = {
    lang: [normalize(q).rstrip("?") for q in options]
    for lang, options in OPTIONS.items()
}
EN_SEG = re.compile(r"[a-z]+(?:[’'][a-z]+)?(?: +[a-z]+(?:[’'][a-z]+)?)*")
JA_SEG = re.compile(r"[一-龯々〆ヵヶぁ-ゖァ-ヺー]+")
JA_CONTENT = re.compile(r"[一-龯々ァ-ヺ]")


def candidates(reason, lang):
    text = normalize(reason)
    for menu in MENU[lang]:
        text = text.replace(menu, "|")
    out = set()
    if lang == "en":
        for segment in EN_SEG.findall(text):
            words = segment.split()
            for n in (2, 3):
                for i in range(len(words) - n + 1):
                    window = words[i : i + n]
                    if sum(w not in STOP for w in window) >= 2:
                        out.add(" ".join(window))
    else:
        for segment in JA_SEG.findall(text):
            for n in range(3, min(8, len(segment)) + 1):
                for i in range(len(segment) - n + 1):
                    phrase = segment[i : i + n]
                    if len(JA_CONTENT.findall(phrase)) >= 2:
                        out.add(phrase)
    return {x for x in out if all(x not in q for q in MENU[lang])}


def schedule(groups, study, lang, arm, reference, fold):
    a = groups[study, lang, arm]
    b = groups[study, lang, reference]
    assert a.keys() == b.keys()
    pairs = []
    for key in sorted(a):
        left, right = a[key], b[key]
        if fold != "all" and (int(left["seed"]) % 2 == 1) != (fold == "discovery"):
            continue
        if (
            left["status"] == right["status"] == "completed"
            and left["choice"] == right["choice"]
        ):
            pairs.append((left, right))
    return pairs


def count_terms(pairs, lang):
    pos, neg = Counter(), Counter()
    for left, right in pairs:
        a, b = candidates(left["reason"], lang), candidates(right["reason"], lang)
        pos.update(a - b)
        neg.update(b - a)
    return pos, neg


def pick(pos, neg):
    eligible = [p for p, v in pos.items() if v >= 4 and v - neg[p] >= 3]
    return min(eligible, key=lambda p: (neg[p] - pos[p], -len(p), p), default="")


def eval_phrase(pairs, term, lang, direction):
    stats = {choice: Counter() for choice in ("all", "1", "2", "3")}
    examples = []
    for left, right in pairs:
        a = term in candidates(left["reason"], lang)
        b = term in candidates(right["reason"], lang)
        for c in ["all", left["choice"]]:
            t = stats[c]
            t["n"] += 1
            t["arm"] += a
            t["ref"] += b
            t["gain"] += a and not b
            t["loss"] += b and not a
        if term and (a and not b if direction == "increase" else b and not a):
            examples.append((left["id"], right["id"]))
    full = stats["all"]
    assert full["arm"] - full["ref"] == full["gain"] - full["loss"]
    for key in ("n", "arm", "ref", "gain", "loss"):
        assert full[key] == sum(stats[c][key] for c in "123")
    example = min(
        examples, key=lambda p: sha256("|".join(p).encode()).digest(), default=("", "")
    )
    rate = (
        round(100 * (full["gain"] - full["loss"]) / len(pairs), 3)
        if pairs and term
        else ""
    )
    return {
        "n": len(pairs),
        "arm_hits": full["arm"] if term else "",
        "ref_hits": full["ref"] if term else "",
        "gain": full["gain"] if term else "",
        "loss": full["loss"] if term else "",
        "delta_pp": rate,
        "example_arm_id": example[0],
        "example_ref_id": example[1],
        **{
            f"c{c}_{k}": stats[c][k] if term or k == "n" else ""
            for c in "123"
            for k in ("n", "gain", "loss")
        },
    }


def prompt_hashes():
    out = {}
    for study, folder in (
        ("initial", "."),
        ("lines", "heart-followup"),
        ("clauses", "heart-clauses"),
    ):
        d = json.loads((HERE.parent / folder / "design-lock.json").read_text())
        if study == "initial":
            out[study] = {
                k.removeprefix("en-"): v
                for k, v in d["system_hashes"].items()
                if k.startswith("en-")
            }
        else:
            out[study] = d["instructions"]
        assert len(set(out[study].values())) == len(out[study])
    return out


def main():
    groups = defaultdict(dict)
    for row in load():
        dest = groups[row["study"], row["language"], row["policy"]]
        coord = (int(row["seed"]), row["order"])
        assert coord not in dest
        dest[coord] = row
    compare = [
        (s, l, p, REFERENCE[s]) for s, l, p in sorted(groups) if p != REFERENCE[s]
    ]
    compare.extend((s, "en", intact, "baseline") for s, intact in INTACT.items())
    assert len(set(compare)) == len(compare)
    hashes = prompt_hashes()
    rows, transfer = [], []
    for study, lang, arm, reference in compare:
        discover = schedule(groups, study, lang, arm, reference, "discovery")
        heldout = schedule(groups, study, lang, arm, reference, "heldout")
        assert {a["seed"] for a, _ in discover}.isdisjoint(
            a["seed"] for a, _ in heldout
        )
        pos, neg = count_terms(discover, lang)
        for direction, term in (
            ("increase", pick(pos, neg)),
            ("decrease", pick(neg, pos)),
        ):
            base = dict(
                study=study,
                language=lang,
                arm=arm,
                reference=reference,
                discovery_direction=direction,
                phrase=term,
                discovery_n=len(discover),
                discovery_gain=pos[term] if term else "",
                discovery_loss=neg[term] if term else "",
            )
            rows.append({**base, **eval_phrase(heldout, term, lang, direction)})
            if lang != "en":
                continue
            later = {
                "initial": ("lines", "clauses"),
                "lines": ("clauses",),
                "clauses": (),
            }[study]
            for target in later:
                reverse = {v: k for k, v in hashes[target].items()}
                a, b = (reverse.get(hashes[study][k]) for k in (arm, reference))
                if a is not None and b is not None:
                    pairs = schedule(groups, target, lang, a, b, "all")
                    transfer.append(
                        {
                            **base,
                            "target_study": target,
                            "target_arm": a,
                            "target_ref": b,
                            **eval_phrase(pairs, term, lang, direction),
                        }
                    )
    RESULTS.mkdir(exist_ok=True)
    write_table(RESULTS / "phrase-holdout.csv", rows)
    write_table(RESULTS / "phrase-transfer.csv", transfer)
    print(
        f"{len(compare)} paired contrasts, {len(rows)} held-out directions, {len(transfer)} transferred directions."
    )


if __name__ == "__main__":
    main()
