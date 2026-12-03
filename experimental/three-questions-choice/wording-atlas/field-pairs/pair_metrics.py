"""Compare the two requested Field pairs directly on coincident seed and menu order."""

from collections import Counter, defaultdict
from itertools import product
from math import sqrt
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from pair_data import RESULTS, pairs
from families import RULES, markers
from forms import COMMON, LANGUAGE, LENGTHS, features
from reasons import write_table

T_975_DF47 = 2.0117405
CHOICES = "123"


def score(row):
    return {**dict(zip(RULES, markers(row), strict=True)), **features(row)}


def summarize(group, metric, unit, subset, total):
    n = len(group)
    left = right = gains = losses = 0
    seed_counts = Counter()
    seed_differences = Counter()
    for seed, _, _, a, b in group:
        x, y = a[metric], b[metric]
        left += x
        right += y
        gains += x < y
        losses += x > y
        seed_counts[seed] += 1
        seed_differences[seed] += y - x
    scale = 100 if unit == "pp" else 1
    if unit == "pp":
        assert gains - losses == right - left
    delta = scale * (right - left) / n if n else None
    lower = upper = ""
    if subset in ("all", "same") and n:
        # Ratio estimator across 48 seed clusters. Absent clusters have a zero
        # residual. Their contribution to the squared-residual sum is zero.
        estimate = (right - left) / n
        squares = sum(
            (seed_differences[seed] - estimate * size) ** 2
            for seed, size in seed_counts.items()
        )
        half = T_975_DF47 * scale * sqrt(48 / 47 * squares) / n
        lower, upper = round(delta - half, 5), round(delta + half, 5)
    return dict(
        n=n,
        left_sum=left,
        right_sum=right,
        gains=gains,
        losses=losses,
        left_mean=round(scale * left / n, 5) if n else "",
        right_mean=round(scale * right / n, 5) if n else "",
        delta=round(delta, 5) if n else "",
        contribution_to_all=round(scale * (right - left) / total, 5),
        unit=unit,
        seed_support=len(seed_counts),
        seed_ci95_lo=lower,
        seed_ci95_hi=upper,
    )


def analyze():
    metrics, transitions = [], []
    for (language, left, right), matched in pairs().items():
        meta = dict(language=language, left=left, right=right)
        all_rows = []
        matrix = Counter()
        for a, b in matched:
            assert (a["seed"], a["order"]) == (b["seed"], b["order"])
            assert a["status"] == b["status"] == "completed"
            assert (a["choice"] == b["choice"]) == (a["position"] == b["position"])
            all_rows.append((a["seed"], a["choice"], b["choice"], score(a), score(b)))
            matrix[a["choice"], b["choice"]] += 1
        assert len(all_rows) == 288
        assert set(Counter(r[0] for r in all_rows).values()) == {6}
        subsets = defaultdict(list)
        for row in all_rows:
            _, a, b, _, _ = row
            subsets["all"].append(row)
            subsets["same" if a == b else "switched"].append(row)
            if a == b:
                subsets["same" + a].append(row)
        assert len(subsets["same"]) + len(subsets["switched"]) == len(all_rows)
        assert sum(len(subsets["same" + c]) for c in CHOICES) == len(subsets["same"])
        for subset in ("all", "same", "switched", "same1", "same2", "same3"):
            for kind, names in (
                ("family", RULES),
                ("form", COMMON + LANGUAGE[language]),
            ):
                for metric in names:
                    unit = "pp"
                    if metric in LENGTHS:
                        unit = "characters"
                        if metric == "content_units":
                            unit = "words" if language == "en" else "letters_digits"
                    item = summarize(
                        subsets[subset], metric, unit, subset, len(all_rows)
                    )
                    metrics.append(
                        dict(**meta, subset=subset, kind=kind, metric=metric, **item)
                    )
        for a, b in product(CHOICES, repeat=2):
            transitions.append(
                dict(
                    **meta,
                    left_choice=a,
                    right_choice=b,
                    pairs=matrix[a, b],
                    left_choice_total=sum(matrix[a, c] for c in CHOICES),
                    right_choice_total=sum(matrix[c, b] for c in CHOICES),
                    total=len(all_rows),
                )
            )
    RESULTS.mkdir(exist_ok=True, parents=True)
    write_table(RESULTS / "direct-metrics.csv", metrics)
    write_table(RESULTS / "choice-transitions.csv", transitions)
    print(
        f"Wrote {len(metrics)} matched metric strata and {len(transitions)} choice-transition cells."
    )


if __name__ == "__main__":
    analyze()
