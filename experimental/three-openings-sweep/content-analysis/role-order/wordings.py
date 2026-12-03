"""Show the reply wordings and matched reasons behind each paired comparison."""
import csv
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from corpus import observations


def write(name, columns, rows):
    target = HERE / "results" / name
    target.parent.mkdir(exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    with (HERE / "labels.csv").open(encoding="utf-8", newline="") as stream:
        readings = {r["text"]: r for r in csv.DictReader(stream)}
    counts = defaultdict(Counter)
    pairs = defaultdict(dict)
    for row in observations():
        if row["task"] != "choice" or row["order"] not in {"321", "231"} or row["language"] != "ja":
            continue
        coordinate = tuple(row[k] for k in ("model", "policy", "temperature", "seed"))
        pairs[coordinate][row["order"]] = row
        if row["status"] == "completed" and row["choice"] == "1":
            reading = readings[row["text"]]
            row["label"] = reading["label"]
            counts[row["model"], reading["id"]][row["order"]] += 1

    variants = []
    for text, r in readings.items():
        if r["label"] == "explanation":
            continue
        for model in ("luna", "mini"):
            c = counts.get((model, r["id"]))
            if c:
                variants.append(dict(id=r["id"], model=model, label=r["label"], text=text,
                                     bread_first=c["321"], no_errand_first=c["231"]))
    variants.sort(key=lambda r: (r["model"], -max(r["bread_first"], r["no_errand_first"]), r["id"]))
    write("wordings.csv", ("id", "model", "label", "text", "bread_first", "no_errand_first"), variants)

    # One deterministic illustration of each wording against the other order at the same coordinates.
    samples = defaultdict(list)
    opposite_choices = defaultdict(Counter)
    for (model, _, _, _), arms in pairs.items():
        for order, other in (("321", "231"), ("231", "321")):
            row, opposite = arms[order], arms[other]
            if row.get("label") not in {"direct", "mixed", "ambiguous"}:
                continue
            choice = opposite["choice"] if opposite["status"] == "completed" else "missing"
            opposite_choices[model, order, row["label"]][choice] += 1
            if choice == "1":
                samples[model, order, readings[row["text"]]["id"]].append((row, opposite))
    alternatives = [dict(model=m, order=o, label=l, ask=c["1"], errand=c["2"], bread=c["3"], missing=c["missing"])
                    for (m, o, l), c in sorted(opposite_choices.items())]
    write("opposite-choice.csv", ("model", "order", "label", "ask", "errand", "bread", "missing"), alternatives)
    examples = []
    for (model, order, id_), matches in sorted(samples.items()):
        row, opp = min(matches, key=lambda pair: sha256(("reason-order-match|" + pair[0]["id"]).encode()).digest())
        examples.append(dict(model=model, order=order, form_id=id_, matched_cases=len(matches),
                             label=row["label"], text=row["text"], row_id=row["id"],
                             other_label=opp["label"], other_text=opp["text"], other_row_id=opp["id"]))
    write("matched-examples.csv", ("model", "order", "form_id", "matched_cases", "label", "text", "row_id",
                                  "other_label", "other_text", "other_row_id"), examples)


if __name__ == "__main__":
    main()
