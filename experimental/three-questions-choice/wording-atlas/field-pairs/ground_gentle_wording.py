"""Count alternative phrasings among Ground/Gentle reasons with shared lexical content."""

from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pair_data import RESULTS, pairs
from families import markers, RULES
from reasons import OPTIONS, normalize, write_table

# The broad lexical indicators are inherited. The Japanese literal spans and
# English phrases are narrower, retrospective descriptions of wording.
MEASURES = {
    "ja": ("emotion", {"気持ち": "気持ち", "感情": "感情", "心情": "心情"}),
    "en": (
        "action",
        {
            "continuation and development": r"\bcontinuation and development\b",
            "invites continuation and": r"\binvites continuation and\b",
        },
    ),
}


def score(row):
    broad, phrases = MEASURES[row["language"]]
    text = normalize(row["reason"])
    for option in OPTIONS[row["language"]]:
        text = text.replace(normalize(option).rstrip("?"), " ")
    hit = bool(markers(row)[list(RULES).index(broad)])
    return hit, {
        key: bool(re.search(pattern, text)) for key, pattern in phrases.items()
    }


def emotion_terms(response):
    hits = response[1]
    return hits["感情"], hits["気持ち"]


def main():
    matched = pairs()
    result = []
    switches = []
    for lang, (family, phrases) in MEASURES.items():
        eligible = [
            (int(a["seed"]), a["choice"], score(a), score(b))
            for a, b in matched[lang, "GroundField", "GentleField"]
            if a["choice"] == b["choice"]
        ]
        for half in ("all", "even", "odd"):
            for choice in ("all", "1", "2", "3"):
                group = [
                    (a, b)
                    for seed, c, a, b in eligible
                    if (half == "all" or (seed % 2 == 0) == (half == "even"))
                    and (choice == "all" or c == choice)
                ]
                both = [(a, b) for a, b in group if a[0] and b[0]]
                if lang == "ja":
                    kanjo, kimochi = (True, False), (False, True)
                    switches.append(
                        dict(
                            seeds=half,
                            choice=choice,
                            both_family_n=len(both),
                            kanjo_to_kimochi=sum(
                                emotion_terms(a) == kanjo
                                and emotion_terms(b) == kimochi
                                for a, b in both
                            ),
                            kimochi_to_kanjo=sum(
                                emotion_terms(a) == kimochi
                                and emotion_terms(b) == kanjo
                                for a, b in both
                            ),
                        )
                    )
                for key in phrases:
                    result.append(
                        dict(
                            language=lang,
                            seeds=half,
                            choice=choice,
                            family=family,
                            phrase=key,
                            same_choice_n=len(group),
                            ground_family=sum(a[0] for a, b in group),
                            gentle_family=sum(b[0] for a, b in group),
                            both_family_n=len(both),
                            ground_phrase=sum(a[1][key] for a, b in group),
                            gentle_phrase=sum(b[1][key] for a, b in group),
                            both_family_ground_phrase=sum(a[1][key] for a, b in both),
                            both_family_gentle_phrase=sum(b[1][key] for a, b in both),
                        )
                    )
    RESULTS.mkdir(exist_ok=True)
    write_table(RESULTS / "ground-gentle-wording.csv", result)
    write_table(RESULTS / "ground-gentle-emotion-terms.csv", switches)


if __name__ == "__main__":
    main()
