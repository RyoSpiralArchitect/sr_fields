"""Rank English same-choice HeartField/control reason pairs using only a different sweep."""

from collections import Counter
import csv
from functools import lru_cache
from itertools import permutations
from math import sqrt
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from atlas_common import RESULTS, load
from reasons import normalize, OPTIONS

FULL = {"initial": "HeartField", "lines": "real-1111", "clauses": "intact"}


@lru_cache(maxsize=None)
def features(reason):
    text = normalize(reason)
    for option in OPTIONS["en"]:
        text = text.replace(normalize(option).rstrip("?"), " ")
    text = re.sub(
        r"\b(option|number|choice|question|prompt|item)\s*#?\s*[123]\b", " ", text
    )
    words = tuple(re.findall(r"[a-z]+(?:['’][a-z]+)*", text))
    terms = set(words)
    terms.update(" ".join(pair) for pair in zip(words, words[1:]))
    return words, tuple(sorted(terms)), sqrt(len(terms)) or 1.0


def matched(observations):
    samples = {}
    for study, name in FULL.items():
        by = {}
        for row in observations:
            if (
                row["study"] == study
                and row["language"] == "en"
                and row["policy"] in (name, "baseline")
                and row["status"] == "completed"
            ):
                by.setdefault((row["seed"], row["order"]), {})[row["policy"]] = row
        samples[study] = [
            (features(arms[name]["reason"]), features(arms["baseline"]["reason"]))
            for _, arms in sorted(by.items())
            if set(arms) == {name, "baseline"}
            and arms[name]["choice"] == arms["baseline"]["choice"] == "2"
        ]
    return samples


def run():
    pairs = matched(load())
    results = []
    for train, test in permutations(FULL, 2):
        weights = Counter()
        seen = set()
        for pair in pairs[train]:
            for sign, (words, terms, norm) in zip((1, -1), pair):
                seen.add(words)
                for term in terms:
                    weights[term] += sign / norm
        for new_only in (False, True):
            wins = losses = ties = 0
            for a, b in pairs[test]:
                if new_only and (a[0] in seen or b[0] in seen):
                    continue
                diff = (
                    sum(weights[t] for t in a[1]) / a[2]
                    - sum(weights[t] for t in b[1]) / b[2]
                )
                if abs(diff) <= 1e-10:
                    ties += 1
                elif diff > 0:
                    wins += 1
                else:
                    losses += 1
            n = wins + losses + ties
            assert n and (new_only or n == len(pairs[test]))
            results.append(
                dict(
                    train=train,
                    test=test,
                    exact_seen_pairs_excluded=int(new_only),
                    training_pairs=len(pairs[train]),
                    test_pairs=n,
                    correct=wins,
                    reversed=losses,
                    ties=ties,
                    accuracy_pct=round(100 * (wins + ties / 2) / n, 4),
                )
            )
    RESULTS.mkdir(exist_ok=True)
    with (RESULTS / "wording-transfer.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    print(
        f"Checked {len(results)} transfer estimates on {sum(map(len, pairs.values()))} matched choice-2 pairs."
    )


if __name__ == "__main__":
    run()
