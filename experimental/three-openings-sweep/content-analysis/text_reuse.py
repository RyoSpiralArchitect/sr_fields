"""Count exact reuse between the direct reply and menu reason for the same option."""
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from corpus import observations, save


def coordinate(row):
    return row["policy"], row["temperature"], row["seed"]


def main():
    direct = defaultdict(dict)
    menus = defaultdict(list)
    for row in observations():
        if row["status"] != "completed":
            continue
        group = row["model"], row["language"], row["item"] or row["choice"]
        if row["task"] == "direct":
            direct[group][coordinate(row)] = row
        else:
            menus[group].append(row)

    totals, examples = [], []
    for group in product(("mini", "luna"), ("ja", "en"), "123"):
        labels = dict(zip(("model", "language", "option"), group))
        replies = direct[group]
        reasons = menus[group]
        direct_texts = Counter(row["text"] for row in replies.values())
        menu_texts = Counter(row["text"] for row in reasons)
        overlap = direct_texts.keys() & menu_texts.keys()
        paired = [row for row in reasons if coordinate(row) in replies]
        paired_hits = sum(row["text"] == replies[coordinate(row)]["text"] for row in paired)
        totals.append(dict(
            **labels, direct_replies=len(replies), menu_reasons=len(reasons),
            unique_direct_texts=len(direct_texts), unique_menu_texts=len(menu_texts),
            shared_texts=len(overlap),
            direct_rows_with_shared_text=sum(direct_texts[text] for text in overlap),
            menu_rows_with_shared_text=sum(menu_texts[text] for text in overlap),
            menu_rows_with_paired_direct=len(paired), identical_at_paired_coordinate=paired_hits,
        ))
        for text in sorted(overlap):
            matching_direct = [row for row in replies.values() if row["text"] == text]
            for order in sorted({r["order"] for r in reasons if r["text"] == text}):
                matching_menu = [r for r in reasons if r["order"] == order and r["text"] == text]
                examples.append(dict(
                    **labels, text=text, order=order, direct_rows=len(matching_direct),
                    menu_rows_in_order=sum(r["order"] == order for r in reasons),
                    menu_rows_with_text=len(matching_menu),
                    example_menu_id=min(r["id"] for r in matching_menu),
                    example_direct_id=min(r["id"] for r in matching_direct),
                ))
    save("cross-task-text.csv", totals)
    save("cross-task-matches.csv", examples)


if __name__ == "__main__":
    main()
