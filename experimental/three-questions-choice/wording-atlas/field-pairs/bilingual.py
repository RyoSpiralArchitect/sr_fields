"""Describe the shared choice support of four replies at the same seed and order."""

from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from pair_data import PAIRS, RESULTS, pairs
from families import RULES, markers
from reasons import write_table

CHOICES = ("1", "2", "3")
LANGUAGES = ("ja", "en")


def output_feature_rows(subset, sample, fields):
    components = {lang: Counter() for lang in LANGUAGES}
    changes = [Counter() for _ in RULES]
    for block in sample:
        language_changes = {}
        for lang in LANGUAGES:
            left, right = block[lang]
            a, b = markers(left), markers(right)
            language_changes[lang] = [y - x for x, y in zip(a, b)]
            for i, (x, y) in enumerate(zip(a, b)):
                components[lang][i, "left"] += x
                components[lang][i, "right"] += y
        for i, deltas in enumerate(zip(language_changes["ja"], language_changes["en"])):
            changes[i][deltas] += 1
    out = []
    for i, family in enumerate(RULES):
        outrow = dict(**fields, choice=subset, n=len(sample), family=family)
        for lang, component in components.items():
            outrow[f"{lang}_left_hits"] = component[i, "left"]
            outrow[f"{lang}_right_hits"] = component[i, "right"]
        for delta, label in ((-1, "loss"), (0, "flat"), (1, "gain")):
            for other, other_label in ((-1, "loss"), (0, "flat"), (1, "gain")):
                outrow[f"ja_{label}_en_{other_label}"] = changes[i][delta, other]
        assert sum(changes[i].values()) == len(sample)
        out.append(outrow)
    return out


def main():
    indexed = pairs()
    choice_counts, support, vocabulary, examples = [], [], [], []
    within_language = []
    for left, right in PAIRS:
        fields = dict(left=left, right=right)
        cells = {}
        for lang in LANGUAGES:
            for a, b in indexed[lang, left, right]:
                coord = a["seed"], a["order"]
                assert coord == (b["seed"], b["order"])
                assert a["status"] == b["status"] == "completed"
                at_coord = cells.setdefault(coord, {})
                assert lang not in at_coord
                at_coord[lang] = (a, b)
        assert len(cells) == 288 and all(
            set(v) == set(LANGUAGES) for v in cells.values()
        )
        transitions, shared = Counter(), []
        for block in cells.values():
            key = tuple(r["choice"] for lang in LANGUAGES for r in block[lang])
            transitions[key] += 1
            if len(set(key)) == 1:
                assert (
                    len({r["position"] for lang in LANGUAGES for r in block[lang]}) == 1
                )
                shared.append(block)
        for ja_l, ja_r, en_l, en_r in product(CHOICES, repeat=4):
            choice_counts.append(
                dict(
                    **fields,
                    ja_left=ja_l,
                    ja_right=ja_r,
                    en_left=en_l,
                    en_right=en_r,
                    n=transitions[ja_l, ja_r, en_l, en_r],
                )
            )
        # On these coordinates both Fields agree in each language, even when
        # the agreed Japanese question differs from the agreed English one.
        joint_counts = {
            (ja, en): transitions[ja, ja, en, en]
            for ja, en in product(CHOICES, repeat=2)
        }
        assert sum(joint_counts[choice, choice] for choice in CHOICES) == len(shared)
        for (ja, en), n in joint_counts.items():
            within_language.append(
                dict(
                    **fields,
                    ja_choice=ja,
                    en_choice=en,
                    planned_coordinates=len(cells),
                    both_fields_agree_in_each_language=sum(joint_counts.values()),
                    n=n,
                )
            )
        for choice in ("all", *CHOICES):
            group = [
                v for v in shared if choice == "all" or v["ja"][0]["choice"] == choice
            ]
            same = {
                lang: sum(
                    v[lang][0]["choice"] == v[lang][1]["choice"]
                    and choice in ("all", v[lang][0]["choice"])
                    for v in cells.values()
                )
                for lang in LANGUAGES
            }
            places = Counter(v["ja"][0]["position"] for v in group)
            support.append(
                dict(
                    **fields,
                    choice=choice,
                    planned_coordinates=len(cells),
                    same_ja=same["ja"],
                    same_en=same["en"],
                    same_all_four=len(group),
                    shared_first=places["1"],
                    shared_middle=places["2"],
                    shared_last=places["3"],
                )
            )
            vocabulary.extend(output_feature_rows(choice, group, fields))
            if group and choice != "all":

                def order_key(v):
                    row = v["ja"][0]
                    return sha256(
                        f"four-way|{left}|{right}|{choice}|{row['seed']}|{row['order']}".encode()
                    ).hexdigest()

                v = min(group, key=order_key)
                first = v["ja"][0]
                parts = [
                    dict(
                        language=lang, field=r["policy"], id=r["id"], reason=r["reason"]
                    )
                    for lang in LANGUAGES
                    for r in v[lang]
                ]
                examples.append(
                    dict(
                        **fields,
                        choice=choice,
                        eligible=len(group),
                        seed=first["seed"],
                        order=first["order"],
                        position=first["position"],
                        reasons=parts,
                    )
                )
    RESULTS.mkdir(exist_ok=True)
    write_table(RESULTS / "bilingual-support.csv", support)
    write_table(RESULTS / "bilingual-choices.csv", choice_counts)
    write_table(RESULTS / "bilingual-within-language-choices.csv", within_language)
    write_table(RESULTS / "bilingual-families.csv", vocabulary)
    (RESULTS / "bilingual-examples.json").write_text(
        json.dumps(examples, ensure_ascii=False, indent=2) + "\n"
    )
    print(
        f"Verified {sum(r['n'] for r in choice_counts)} four-response blocks across {len(PAIRS)} comparisons."
    )


if __name__ == "__main__":
    main()
