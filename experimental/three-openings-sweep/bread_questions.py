"""Exploratory cross-tabulation of fixed bread names, question marks and their location.

For each listed-name occurrence in normalized text, read through the next run of
.!?。 or a line break. The occurrence is in question-mark-terminated text when
that terminating punctuation run contains ?. A line break or the end of the
reply alone does not qualify. Compute locations at the occurrence level so a
repeated name can contribute to both locations. Quotation, mixed punctuation,
sentence fragments, abbreviations and ellipsis may complicate interpretation.
The resulting categories make no inference about the speaker or preference.
"""
from collections import Counter, defaultdict
import hashlib
from itertools import product
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import direct


ENDING = re.compile(r"[.!?。]+|[\r\n]")
QUESTION_LOCATIONS = ("names_only_in_question_segments", "names_in_both_segment_types",
                      "names_only_outside_question_segments")
CATEGORIES = ("named_question", "named_no_question", "unnamed_question", "unnamed_no_question")


def category(row):
    named = row["hits"]["named_bread"]
    question = row["hits"]["question_mark"]
    if not (named and question):
        return ("named_no_question" if named else "unnamed_question" if question else "unnamed_no_question"), ""
    text = direct.normalize(row["text"])
    locations = set()
    for name in row["breads"]:
        for pattern in direct.BREAD[name]:
            for occurrence in pattern.finditer(text):
                end = ENDING.search(text, occurrence.start())
                locations.add(end is not None and "?" in end.group())
    if locations == {True, False}:
        placement = "names_in_both_segment_types"
    elif locations == {True}:
        placement = "names_only_in_question_segments"
    elif locations == {False}:
        placement = "names_only_outside_question_segments"
    else:
        raise ValueError("A reply marked as named has no listed occurrence")
    return "named_question", placement


def tables(root):
    counts = []
    eligible = defaultdict(dict)
    for model, study in (("mini", root), ("luna", root / "luna")):
        cells, _ = direct.load(study / "results")
        for (language, item, policy, temperature), cell in sorted(cells.items()):
            if item != "3":
                continue
            numbers = Counter()
            for seed, row in cell.items():
                if row["status"] != "completed":
                    continue
                kind, placement = category(row)
                numbers[kind] += 1
                if placement:
                    numbers[placement] += 1
                eligible[language, policy, temperature, seed][model] = (row, kind, placement)
            valid = sum(numbers[k] for k in CATEGORIES)
            assert valid == sum(row["status"] == "completed" for row in cell.values())
            assert numbers["named_question"] == sum(numbers[k] for k in QUESTION_LOCATIONS)
            counts.append(dict(model=model, language=language, policy=policy, temperature=temperature,
                               planned=len(cell), eligible=valid,
                               **{k: numbers[k] for k in (*CATEGORIES, *QUESTION_LOCATIONS)}))
    candidates = defaultdict(list)
    for (language, policy, temp, seed), pair in eligible.items():
        if set(pair) != {"mini", "luna"}:
            continue
        for question_model, other in (("mini", "luna"), ("luna", "mini")):
            _, kind, placement = pair[question_model]
            if kind == "named_question" and pair[other][1] == "named_no_question":
                rank = hashlib.sha256(f"bread-location|{language}|{policy}|{temp}|{seed}".encode()).hexdigest()
                candidates[language, question_model, placement].append((rank, policy, temp, seed, pair))
    examples = []
    for language, model, placement in product(("ja", "en"), ("mini", "luna"), QUESTION_LOCATIONS):
        group = candidates[language, model, placement]
        row = dict(language=language, question_model=model, listed_name_location=placement,
                   eligible_candidates=len(group), policy="", temperature="", seed="",
                   mini_id="", mini_text="", luna_id="", luna_text="")
        if group:
            _, policy, temp, seed, pair = min(group, key=lambda x: x[0])
            row.update(policy=policy, temperature=temp, seed=seed)
            for side, (reply, _, _) in pair.items():
                row[side + "_id"], row[side + "_text"] = reply["id"], reply["text"]
        examples.append(row)
    return counts, examples


if __name__ == "__main__":
    summary, illustrations = tables(HERE)
    direct.save(HERE / "results", "bread-questions.csv", summary)
    direct.save(HERE / "results", "bread-question-examples.csv", illustrations)
    print(f"{len(summary)} cells; {sum(bool(row['mini_id']) for row in illustrations)} paired examples")
