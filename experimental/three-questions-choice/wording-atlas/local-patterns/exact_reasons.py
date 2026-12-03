"""Track exact repeated reasons and partition the curiosity difference on fixed English anchors."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent.parent)]
from atlas_common import load, SOURCES
from families import markers, RULES
from reasons import write_table

OUTPUT = HERE / "results"
ANCHORS = {"initial": "HeartField", "lines": "real-1111", "clauses": "intact"}
TARGET = {"en": "2", "ja": "3"}
CURIOSITY = list(RULES).index("curiosity")


def instruction(study, lang, arm, locks):
    if study == "initial":
        return locks[study]["system_hashes"][lang + "-" + arm]
    return locks[study]["instructions"][arm]


def measure_repetition(rows, locks):
    cohort = defaultdict(list)
    for row in rows:
        cohort[row["language"]].append(row)
    modes, rates, support = {}, [], []
    for lang, langrows in sorted(cohort.items()):
        selected = TARGET[lang]
        training = [
            r
            for r in langrows
            if r["study"] == "initial"
            and r["choice"] == selected
            and int(r["seed"]) % 2
        ]
        counts = Counter(r["reason"] for r in training)
        mode = min(counts, key=lambda t: (-counts[t], t))
        modes[lang] = mode
        members = [r for r in langrows if r["reason"] == mode]
        assert all(r["choice"] == selected for r in members)
        for study in ("all", *SOURCES):
            block = (
                langrows
                if study == "all"
                else [r for r in langrows if r["study"] == study]
            )
            if not block:
                continue
            for split in ("all", "odd", "even"):
                group = [
                    r
                    for r in block
                    if split == "all" or int(r["seed"]) % 2 == int(split == "odd")
                ]
                hits = [r for r in group if r["reason"] == mode]

                def arms(items):
                    return {(r["study"], r["policy"]) for r in items}

                names, hit_names = arms(group), arms(hits)
                unique_texts = {instruction(s, lang, p, locks) for s, p in names}
                hit_texts = {instruction(s, lang, p, locks) for s, p in hit_names}
                rates.append(
                    dict(
                        language=lang,
                        study=study,
                        split=split,
                        choice=selected,
                        responses=len(group),
                        target_choices=sum(r["choice"] == selected for r in group),
                        exact_reasons=len(hits),
                        arm_labels=len(names),
                        arm_labels_with_hits=len(hit_names),
                        distinct_system_hashes=len(unique_texts),
                        system_hashes_with_hits=len(hit_texts),
                    )
                )
        for study, arm in sorted({(r["study"], r["policy"]) for r in langrows}):
            group = [r for r in langrows if (r["study"], r["policy"]) == (study, arm)]
            hits = [r for r in group if r["reason"] == mode]
            support.append(
                dict(
                    language=lang,
                    study=study,
                    arm=arm,
                    system_sha256=instruction(study, lang, arm, locks),
                    responses=len(group),
                    target_choices=sum(r["choice"] == selected for r in group),
                    hits=len(hits),
                    example_id=min((r["id"] for r in hits), default=""),
                )
            )
    return modes, rates, support


def category(row, mode):
    if row["reason"] == mode:
        assert markers(row)[CURIOSITY]
        return "exact"
    return "other_with_curiosity" if markers(row)[CURIOSITY] else "without_curiosity"


def matched_changes(rows, mode, locks):
    for policy in ("baseline", "intact"):
        hashes = {
            instruction(
                s, "en", ANCHORS[s] if policy == "intact" else "baseline", locks
            )
            for s in SOURCES
        }
        assert len(hashes) == 1
    changes, examples = [], []
    for study, heart in ANCHORS.items():
        by = defaultdict(dict)
        for r in rows:
            if (
                r["study"] == study
                and r["language"] == "en"
                and r["policy"] in (heart, "baseline")
            ):
                by[int(r["seed"]), r["order"]][r["policy"]] = r
        all_seeds = sorted({seed for seed, order in by})
        evaluable = [
            (seed, pair["baseline"], pair[heart])
            for (seed, order), pair in sorted(by.items())
            if pair["baseline"]["choice"] == pair[heart]["choice"] == "2"
        ]
        core = [
            (seed, category(a, mode), category(b, mode)) for seed, a, b in evaluable
        ]
        for label in ("all_with_curiosity", "exact", "other_with_curiosity"):
            keep = (
                {"exact", "other_with_curiosity"}
                if label == "all_with_curiosity"
                else {label}
            )
            n = len(core)
            gains = sum(a not in keep and b in keep for _, a, b in core)
            losses = sum(a in keep and b not in keep for _, a, b in core)
            diff = (gains - losses) / n
            clusters = {seed: 0.0 for seed in all_seeds}
            for seed, a, b in core:
                clusters[seed] += int(b in keep) - int(a in keep) - diff
            k = len(clusters)
            half = (
                {32: 2.0395, 48: 2.0117}[k]
                * sqrt(k / (k - 1) * sum(z * z for z in clusters.values()))
                / n
            )
            changes.append(
                dict(
                    study=study,
                    category=label,
                    same_story=n,
                    common_hits=sum(a in keep for _, a, b in core),
                    heart_hits=sum(b in keep for _, a, b in core),
                    gain=gains,
                    loss=losses,
                    delta_pp=round(100 * diff, 3),
                    approx95_low_pp=round(100 * (diff - half), 3),
                    approx95_high_pp=round(100 * (diff + half), 3),
                )
            )
        for target, condition in (
            ("new_exact", lambda a, b: a != mode and b == mode),
            ("leaves_exact", lambda a, b: a == mode and b != mode),
        ):
            eligible = [
                (a, b) for _, a, b in evaluable if condition(a["reason"], b["reason"])
            ]
            if eligible:
                a, b = min(
                    eligible,
                    key=lambda ab: sha256(
                        ("exact-reason|" + ab[0]["id"]).encode()
                    ).digest(),
                )
                examples.append(
                    dict(
                        study=study,
                        direction=target,
                        eligible=len(eligible),
                        common_id=a["id"],
                        heart_id=b["id"],
                        order=a["order"],
                        seed=a["seed"],
                        common_reason=a["reason"],
                        heart_reason=b["reason"],
                    )
                )
        total, exact, other = changes[-3:]
        for key in ("common_hits", "heart_hits"):
            assert total[key] == exact[key] + other[key]
    return changes, examples


def main():
    rows = load()
    locks = {
        s: json.loads((source[0] / "design-lock.json").read_text())
        for s, source in SOURCES.items()
    }
    modes, rates, support = measure_repetition(rows, locks)
    changes, examples = matched_changes(rows, modes["en"], locks)
    OUTPUT.mkdir(exist_ok=True)
    for name, table in (
        ("rates", rates),
        ("arms", support),
        ("changes", changes),
        ("examples", examples),
    ):
        write_table(OUTPUT / f"exact-{name}.csv", table)
    (OUTPUT / "exact-reasons.json").write_text(
        json.dumps(modes, ensure_ascii=False, indent=2) + "\n"
    )
    print(
        f"Checked exact reasons across {len(rows)} replies and {len(support)} study/language arms."
    )


if __name__ == "__main__":
    main()
