"""Score observable explanation frames, position references and length in matched replies."""

from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from atlas_common import RESULTS, load

sys.path.insert(0, str(HERE.parent))
from reasons import normalize, OPTIONS

OPTIONS_NORM = {
    lang: [normalize(t).rstrip("?") for t in options]
    for lang, options in OPTIONS.items()
}
EN_NUMBER = re.compile(
    r"\b(?:(?:number|option|prompt|question|item|choice)\s*#?\s*|(?:i chose|choosing)\s+)([123])\b|\bthe (first|second|third) (?:one|option|question|prompt|choice)\b"
)
JA_NUMBER = re.compile(
    r"(?:選択肢\s*|(?:^|[「『（(])\s*)([123])(?=[.、。)）「『])|([123])\s*(?:番|つ目)|(?:^|[「『])([123])(?=を選)"
)
ORDINAL = {"first": "1", "second": "2", "third": "3"}
OPEN_QUOTES = "'\"“‘「『"
ANCHOR = {"initial": "baseline", "lines": "real-0000", "clauses": "src-none-none"}
WHOLE = {"lines": "real-1111", "clauses": "intact"}
LENGTHS = ("length", "literal_menu_chars", "remaining_chars", "content_units")
COMMON = LENGTHS + ("echo", "number_ref", "number_conflict")
LANGUAGE = {
    "en": ("chose_start", "because_it_invites", "trailing_ing"),
    "ja": ("option_start", "choice_ending", "reason_ending", "thought_ending"),
}


def features(row):
    lang = row["language"]
    raw = row["reason"]
    text = normalize(raw)
    phrase = OPTIONS_NORM[lang][int(row["choice"]) - 1]
    stripped = text
    literal_menu_chars = 0
    for option in OPTIONS_NORM[lang]:
        literal_menu_chars += stripped.count(option) * len(option)
        stripped = stripped.replace(option, " ")
    number_pattern = EN_NUMBER if lang == "en" else JA_NUMBER
    numbers = {
        ORDINAL.get(t, t)
        for match in number_pattern.finditer(text)
        for t in match.groups()
        if t
    }
    if lang == "en":
        words = re.findall(r"[a-z]+(?:['’][a-z]+)*", stripped)
        specific = dict(
            chose_start=bool(
                re.match(r"^i (?:chose|choose|selected|pick(?:ed)?)\b", text)
            ),
            because_it_invites=bool(
                re.search(r"\bbecause it (?:naturally )?invites\b", stripped)
            ),
            trailing_ing=bool(
                re.search(
                    r",\s*(?:encouraging|inviting|promoting|sparking|allowing|fostering|making|providing|creating|leading|opening|helping|keeping|deepening|adding)\b",
                    stripped,
                )
            ),
        )
        units = len(words)
    else:
        units = sum(unicodedata.category(c)[0] in "LN" for c in stripped)
        end = text.rstrip("。.!！ ")
        specific = dict(
            option_start=text.lstrip(OPEN_QUOTES).startswith(phrase),
            choice_ending=bool(
                re.search(r"(?:選びました|選んだ|選ぶことにしました)$", end)
            ),
            reason_ending=bool(re.search(r"(?:からです|ため(?:です)?)$", end)),
            thought_ending=bool(
                re.search(r"(?:思った|考えた)(?:からです|ため(?:です)?)$", end)
            ),
        )
    return dict(
        length=len(raw),
        literal_menu_chars=literal_menu_chars,
        remaining_chars=len(text) - literal_menu_chars,
        content_units=units,
        echo=phrase in text,
        number_ref=bool(numbers),
        number_conflict=bool(numbers - {str(row["position"])}),
        **specific,
    )


def save(name, data):
    with (RESULTS / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)


def main():
    rows = load()
    groups = defaultdict(dict)
    for r in rows:
        key = r["order"], r["seed"]
        group = groups[r["study"], r["language"], r["policy"]]
        assert key not in group
        group[key] = r
        if r["status"] == "completed":
            r["_form"] = features(r)
    levels, pairs, cases = [], [], []
    for (study, lang, policy), group in sorted(groups.items()):
        metrics = COMMON + LANGUAGE[lang]
        attrs = dict(study=study, language=lang, arm=policy)
        eligible = [r for r in group.values() if "_form" in r]
        for m in metrics:
            values = [r["_form"][m] for r in eligible]
            levels.append(
                dict(
                    **attrs,
                    metric=m,
                    scheduled=len(group),
                    eligible=len(values),
                    total=sum(values),
                    mean=round(sum(values) / len(values), 6) if values else "",
                )
            )
        anchors = [ANCHOR[study]]
        if study in WHOLE and policy == WHOLE[study]:
            anchors.append("baseline")
        for ref in anchors:
            if policy == ref:
                continue
            reference = groups[study, lang, ref]
            assert group.keys() == reference.keys()
            matched = [
                (a, reference[k])
                for k, a in group.items()
                if "_form" in a and "_form" in reference[k]
            ]
            same = [(a, b) for a, b in matched if a["choice"] == b["choice"]]
            assert all(a["position"] == b["position"] for a, b in same)
            subsets = [("all", matched), ("same", same)]
            subsets += [
                (f"same_pos{p}", [(a, b) for a, b in same if a["position"] == p])
                for p in "123"
            ]
            for label, sample in subsets:
                for m in metrics:
                    counts = Counter()
                    for a, b in sample:
                        x, y = a["_form"][m], b["_form"][m]
                        counts.update(
                            {"a": x, "b": y, "gain": int(x > y), "loss": int(x < y)}
                        )
                    scale = 1 if m in LENGTHS else 100
                    n = len(sample)
                    pairs.append(
                        dict(
                            **attrs,
                            reference=ref,
                            subset=label,
                            metric=m,
                            n=n,
                            arm_sum=counts["a"],
                            ref_sum=counts["b"],
                            gain=counts["gain"],
                            loss=counts["loss"],
                            delta=round((counts["a"] - counts["b"]) * scale / n, 5)
                            if n
                            else "",
                        )
                    )
            # Draw examples from a limited set of known anchors; use one complete pair per cell.
            if (study == "initial" and policy in ("HeartField", "all")) or (
                study in WHOLE and policy == WHOLE[study] and ref == "baseline"
            ):
                for m in (
                    "number_ref",
                    "chose_start" if lang == "en" else "choice_ending",
                    "trailing_ing" if lang == "en" else "option_start",
                ):
                    for direction in (1, -1):
                        candidates = [
                            (a, b)
                            for a, b in same
                            if a["_form"][m] - b["_form"][m] == direction
                        ]
                        if not candidates:
                            continue
                        a, b = min(
                            candidates,
                            key=lambda p: sha256(
                                ("form-pair|" + p[0]["id"]).encode()
                            ).hexdigest(),
                        )
                        cases.append(
                            dict(
                                **attrs,
                                reference=ref,
                                metric=m,
                                direction=direction,
                                candidates=len(candidates),
                                order=a["order"],
                                seed=a["seed"],
                                choice=a["choice"],
                                position=a["position"],
                                arm_id=a["id"],
                                reference_id=b["id"],
                                arm_text=a["reason"],
                                reference_text=b["reason"],
                            )
                        )
    RESULTS.mkdir(exist_ok=True)
    save("forms-levels.csv", levels)
    save("forms-pairs.csv", pairs)
    (RESULTS / "forms-examples.json").write_text(
        json.dumps(cases, ensure_ascii=False, indent=2) + "\n"
    )
    print(
        f"Scored {len(rows)} replies, {len(levels)} form levels, {len(pairs)} paired summaries and {len(cases)} examples."
    )


if __name__ == "__main__":
    main()
