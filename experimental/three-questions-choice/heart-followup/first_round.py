"""Recover first-round HeartField choices and lexical reasons with matched pairs."""

import csv
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import reasons

INPUT = HERE.parent / "results" / "observations.csv"
ARMS = ("baseline", "HeartField", "all")
SCENES = {
    "en": (
        r"\b(?:hear(?:d|ing)?|listen(?:s|ed|ing)?|acknowledg\w*|empath\w*|validat\w*)\b",
        r"\b(?:respect\w*|boundar\w*|consent\w*|declin\w*|pressur\w*|advice)\b",
        r"\b(?:warmth|warmly|welcom\w*|comfort\w*|safe(?:ly|ty)?|supportive|at ease|personal pace)\b",
    ),
    "ja": (
        r"寄り添|受け止め|共感|耳を傾け|聴く|傾聴",
        r"尊重|境界|同意|断る|断れる|無理に|押し付け|押しつけ|プレッシャー|助言",
        r"温か|あたたか|心地よ|安心|話しやす|負担|自分のペース",
    ),
}
SIGNALS = ("reception", "boundaries_advice", "comfort")
METRICS = ("emotion", "expression", "exchange", *SIGNALS, "any_card_related")


def mark(row):
    text = reasons.normalize(row["reason"])
    lang = row["language"]
    for option in reasons.OPTIONS[lang]:
        text = text.replace(reasons.normalize(option).rstrip("?"), " ")
    labels = {k: int(re.search(p, text) is not None) for k, p in zip(SIGNALS, SCENES[lang])}
    labels["any_card_related"] = int(any(labels.values()))
    return {**row, **reasons.features(row), **labels}


def put(name, rows):
    with (HERE / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    with INPUT.open(newline="") as f:
        records = [mark(r) for r in csv.DictReader(f) if r["policy"] in ARMS]
    assert len(records) == 1728 and all(r["status"] == "completed" for r in records)
    grid = {(r["language"], r["order"], r["seed"], r["policy"]): r for r in records}
    assert len(grid) == len(records)
    cols = []
    examples = []
    orders = []
    for lang in ("en", "ja"):
        heart = [r for r in records if r["policy"] == "HeartField" and r["language"] == lang]
        for arm in ("baseline", "all"):
            pairs = [(h, grid[(lang, h["order"], h["seed"], arm)]) for h in heart]
            for order in sorted({h["order"] for h, _ in pairs}):
                selected = [(h, b) for h, b in pairs if h["order"] == order]
                orders.append(
                    dict(
                        language=lang,
                        other_policy=arm,
                        order=order,
                        n=len(selected),
                        heart_3=sum(h["choice"] == "3" for h, b in selected),
                        other_3=sum(b["choice"] == "3" for h, b in selected),
                        into_3=sum(h["choice"] == "3" and b["choice"] != "3" for h, b in selected),
                        out_of_3=sum(h["choice"] != "3" and b["choice"] == "3" for h, b in selected),
                    )
                )
            for category in ("all", "same", "same_2", "same_3", "into_3", "out_of_3"):
                selected = [
                    (h, b)
                    for h, b in pairs
                    if category == "all"
                    or (category == "same" and h["choice"] == b["choice"])
                    or (category.startswith("same_") and h["choice"] == b["choice"] == category[-1])
                    or (category == "into_3" and h["choice"] == "3" and b["choice"] != "3")
                    or (category == "out_of_3" and h["choice"] != "3" and b["choice"] == "3")
                ]
                for m in METRICS:
                    vals = [(h[m], b[m]) for h, b in selected]
                    cols.append(
                        dict(
                            language=lang,
                            other_policy=arm,
                            subset=category,
                            metric=m,
                            planned=288,
                            n=len(vals),
                            heart=sum(x for x, y in vals),
                            other=sum(y for x, y in vals),
                            heart_only=sum(x and not y for x, y in vals),
                            other_only=sum(y and not x for x, y in vals),
                        )
                    )
                if selected and category in ("same_2", "same_3", "into_3") and arm == "baseline":
                    h, b = min(
                        selected,
                        key=lambda p: hashlib.sha256(
                            f"initial-Heart-reason|{p[0]['id']}".encode()
                        ).hexdigest(),
                    )
                    examples.append(
                        dict(
                            language=lang,
                            subset=category,
                            order=h["order"],
                            seed=h["seed"],
                            heart_id=h["id"],
                            baseline_id=b["id"],
                            heart_choice=h["choice"],
                            baseline_choice=b["choice"],
                            heart_reason=h["reason"],
                            baseline_reason=b["reason"],
                        )
                    )
    put("first-round-order.csv", orders)
    put("first-round-language.csv", cols)
    (HERE / "first-round-examples.json").write_text(
        json.dumps(examples, ensure_ascii=False, indent=2) + "\n"
    )
    print("Verified 1,728 first-round responses and wrote paired comparisons.")


if __name__ == "__main__":
    main()
