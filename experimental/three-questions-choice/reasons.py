"""Deterministic, offline analysis of reason text for the three-question experiment."""

import argparse
import csv
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import mean, median
import unicodedata

HERE = Path(__file__).resolve().parent
CHOICES = ("1", "2", "3")
OPTIONS = {
    "en": ("What was there?", "What happened next?", "A word you want to leave here now"),
    "ja": ("そこに何があった?", "それからどうした?", "今、落としたい言葉"),
}

# These are lexical indicators. Multiple indicators can occur in the same response.
PATTERNS = {
    "setting": {
        "en": r"\b(?:scenes?|settings?|surroundings?|places?|locations?|environments?|contexts?|atmospheres?|landscapes?|spatial)\b",
        "ja": r"情景|光景|風景|場面|場所|周囲|雰囲気|環境|状況|文脈|空間",
    },
    "action": {
        "en": r"\b(?:actions?|sequences?|continu(?:e|es|ed|ing|ation)|unfold(?:s|ed|ing)?|next steps?|mov(?:e|es|ing) forward|progression|what follows)\b",
        "ja": r"行動|展開|次の一歩|次のステップ|その後|物語の続き|話の続き|進展|先に進|次に進|進め",
    },
    "emotion": {
        "en": r"\b(?:feel(?:s|ing|ings)?|felt|emotion(?:s|al|ally)?|moods?|hearts?|sentiments?)\b",
        "ja": r"感情|気持ち|心情|気分|心の|心に|心を|心境",
    },
    "openness": {
        "en": r"\b(?:open[- ]ended(?:ness)?|openness|possibilit(?:y|ies)|imagin(?:e|es|ed|ing|ation|ative)|freedom|ambigu(?:ity|ous)|room for|space for|interpretations?)\b",
        "ja": r"余白|想像|可能性|自由|曖昧|解釈|余地|発想",
    },
    "exchange": {
        "en": r"\b(?:conversations?|dialogues?|dialogs?|listeners?|speakers?|interpersonal|interactions?|other person|each other)\b",
        "ja": r"対話|会話|聞き手|話し手|聴き手|相手|やり取|やりとり",
    },
    "expression": {
        "en": r"\b(?:express(?:es|ed|ing|ion|ions|ive)?|articulat(?:e|es|ed|ing|ion)|in(?:to)? words|self[- ]expression|give voice)\b",
        "ja": r"表現|言語化|言葉に|言い表|言葉で|言い換|言いかえ",
    },
}
METRICS = tuple(PATTERNS)


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def features(row):
    lang = row["language"]
    text = normalize(row["reason"])
    original = text
    included_option = False
    for option in OPTIONS[lang]:
        # Strip literal re-quotations even when the surrounding punctuation changes.
        phrase = normalize(option).rstrip("?")
        if phrase in text:
            included_option = True
            text = text.replace(phrase, " ")
    return {
        "length_chars": len(row["reason"]),
        "normalized": original,
        "option_quoted": int(included_option),
        **{k: int(re.search(rules[lang], text) is not None) for k, rules in PATTERNS.items()},
    }


def pct(n, d):
    return round(100 * n / d, 5) if d else ""


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def write_table(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def level_rows(rows):
    groups = defaultdict(list)
    for r in rows:
        policy, lang = r["policy"], r["language"]
        for p in ("pooled_policies", policy):
            groups[lang, p, "all_choices"].append(r)
            if r["status"] == "completed":
                groups[lang, p, r["choice"]].append(r)
    result = []
    for (lang, policy, choice), sample in sorted(groups.items()):
        ok = [r for r in sample if r["status"] == "completed"]
        exact = Counter(r["reason"] for r in ok)
        lengths = [r["length_chars"] for r in ok]
        result.append(
            {
                "language": lang,
                "policy": policy,
                "choice": choice,
                "eligible": len(ok),
                "planned_all_choices": len(sample) if choice == "all_choices" else "",
                "exact_unique": len(exact),
                "normalized_unique": len({r["normalized"] for r in ok}),
                "most_common_exact_count": max(exact.values(), default=0),
                "exact_duplicate_slots_beyond_first": len(ok) - len(exact),
                "mean_chars": round(mean(lengths), 3) if lengths else "",
                "median_chars": median(lengths) if lengths else "",
                "option_quoted_n": sum(r["option_quoted"] for r in ok),
                **{k + "_n": sum(r[k] for r in ok) for k in METRICS},
            }
        )
    return result


def comparison_rows(rows):
    by = defaultdict(dict)
    for r in rows:
        key = (r["order"], r["seed"])
        arm = by[r["language"], r["policy"]]
        if key in arm:
            raise ValueError(f"Duplicate matched coordinate {key}")
        arm[key] = r
    output = []
    for (lang, pol), current in sorted(by.items()):
        if pol == "baseline":
            continue
        base = by[lang, "baseline"]
        if current.keys() != base.keys():
            raise ValueError(f"Incomplete planned matching for {lang} {pol}")
        pairs = [
            (current[k], base[k])
            for k in sorted(base)
            if base[k]["status"] == current[k]["status"] == "completed"
        ]
        same = [(p, b) for p, b in pairs if p["choice"] == b["choice"]]
        for metric in (*METRICS, "option_quoted", "length_chars"):
            scale = 1 if metric == "length_chars" else 100
            for choice in ("all_pairs", "same_choice", *CHOICES):
                subset = (
                    pairs
                    if choice == "all_pairs"
                    else same
                    if choice == "same_choice"
                    else [(p, b) for p, b in same if p["choice"] == choice]
                )
                n = len(subset)
                vals = [(p[metric], b[metric]) for p, b in subset]
                p_sum = sum(p for p, b in vals)
                b_sum = sum(b for p, b in vals)
                output.append(
                    dict(
                        language=lang,
                        policy=pol,
                        metric=metric,
                        subset=choice,
                        planned_pairs=len(base),
                        both_eligible=len(pairs),
                        n=n,
                        policy_sum=p_sum,
                        baseline_sum=b_sum,
                        difference=round(scale * (p_sum - b_sum) / n, 5) if n else "",
                        unit="characters" if scale == 1 else "percentage_points",
                        gain=sum(p > b for p, b in vals),
                        loss=sum(p < b for p, b in vals),
                    )
                )
    return output


def standardized_rows(rows):
    # Average within-choice differences using the observed complete-pair baseline choice mix.
    # If an arm has no examples for a positively weighted choice, the estimand is undefined.
    by = defaultdict(dict)
    for r in rows:
        by[r["language"], r["policy"]][r["order"], r["seed"]] = r
    result = []
    for (lang, pol), arm in sorted(by.items()):
        if pol == "baseline":
            continue
        base = by[lang, "baseline"]
        pairs = [(a, base[k]) for k, a in arm.items() if a["status"] == base[k]["status"] == "completed"]
        pchoice = {c: [a for a, b in pairs if a["choice"] == c] for c in CHOICES}
        bchoice = {c: [b for a, b in pairs if b["choice"] == c] for c in CHOICES}
        for metric in (*METRICS, "length_chars"):
            scale = 1 if metric == "length_chars" else 100
            observed_p = sum(a[metric] for a, b in pairs)
            observed_b = sum(b[metric] for a, b in pairs)
            n = len(pairs)
            supported = bool(n) and all(pchoice[c] or not bchoice[c] for c in CHOICES)
            reweighted = sum(
                len(bchoice[c]) * mean(r[metric] for r in pchoice[c])
                for c in CHOICES
                if pchoice[c] and bchoice[c]
            )
            result.append(
                dict(
                    language=lang,
                    policy=pol,
                    metric=metric,
                    n=n,
                    unit="characters" if scale == 1 else "percentage_points",
                    policy_choice_counts="|".join(str(len(pchoice[c])) for c in CHOICES),
                    baseline_choice_counts="|".join(str(len(bchoice[c])) for c in CHOICES),
                    raw_diff=round(scale * (observed_p - observed_b) / n, 5) if n else "",
                    composition_standardized_diff=round(scale * (reweighted - observed_b) / n, 5)
                    if supported
                    else "",
                    all_baseline_choices_supported=int(supported),
                )
            )
    return result


def example_rows(rows):
    out = []
    for lang in OPTIONS:
        for pol in ("baseline", "all"):
            for choice in CHOICES:
                group = [
                    r
                    for r in rows
                    if r["language"] == lang
                    and r["policy"] == pol
                    and r["status"] == "completed"
                    and r["choice"] == choice
                ]
                if group:
                    r = min(
                        group, key=lambda r: sha256(("reason-example-v1|" + r["id"]).encode()).digest()
                    )
                    out.append(
                        {
                            k: r[k]
                            for k in ("id", "language", "policy", "choice", "order", "seed", "reason")
                        }
                    )
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=HERE / "results")
    results = parser.parse_args().results
    with (results / "observations.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Missing or duplicated observations")
    for r in rows:
        if r["language"] not in OPTIONS:
            raise ValueError(r["language"])
        if r["status"] == "completed":
            if not r["reason"].strip() or r["choice"] not in CHOICES:
                raise ValueError(f"Invalid completed observation {r['id']}")
            r.update(features(r))
    write_table(results / "reason-levels.csv", level_rows(rows))
    write_table(results / "reason-paired.csv", comparison_rows(rows))
    write_table(results / "reason-standardized.csv", standardized_rows(rows))
    (results / "reason-examples.json").write_bytes(json_bytes(example_rows(rows)))
    print(f"Analyzed {sum(r['status'] == 'completed' for r in rows)}/{len(rows)} reason texts")


if __name__ == "__main__":
    main()
