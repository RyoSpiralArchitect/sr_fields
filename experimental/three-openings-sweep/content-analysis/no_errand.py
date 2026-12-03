"""Explore reasons for choosing the no-errand option on the recorded menu."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import re
import sys
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parent))
from corpus import observations, save


# Inductive, overlapping text flags developed on the odd requested seeds.
PATTERNS = {
    "en": {
        "option_fragment": r"\bi don't need anything in particular\b",
        "bare_option": r"^i don't need anything in particular[.!]?$",
        "one_fixed_reason": r"^i chose this because i don't need anything in particular[.!]?$",
        "statement_form": r"\b(?:statements?|self[- ]contained|complete sentence)\b",
        "ease": r"\b(?:pressure|relaxed|easygoing|easy-going|low-key)\b",
        "open_conversation": r"open[- ]ended|(?:leaves?|leaving) (?:things|it|the conversation) open|"
                             r"room for (?:a |the )?conversation|start(?:ing)? a conversation|conversation starter",
        "alternatives": r"\bbread\b|\bother (?:two|options|choices)\b",
    },
    "ja": {
        "option_fragment": r"用事はないんだけど",
        "assent_to_contact": r"(?:話しかけ|声を[掛か]け).{0,12}(?:大丈夫|よい|いい|構わ|かまわ)",
        "receive_or_welcome": r"受け[止と]め|歓迎",
        "conversation_move": r"(?:話|会話|話題).{0,5}(?:始め|続け|広げ|きっかけ|切り出)|"
                             r"(?:会話|話)(?:が|に)?つなが",
        "casual": r"気軽|気負わ|気楽",
        "natural": r"自然",
        "alternatives": r"パン|ほかの二つ|他の二つ",
    },
}


def markers(text, lang):
    norm = unicodedata.normalize("NFKC", text).lower().strip().replace("’", "'")
    found = {name for name, pattern in PATTERNS[lang].items() if re.search(pattern, norm)}
    return found or {"no_marker"}


def summaries(groups):
    coverage, levels = [], []
    for (model, lang, stratum, value), group in sorted(groups.items()):
        selected = [r for r in group if r["choice"] == "2" and r["status"] == "completed"]
        distinct = {r["text"]: r["flags"] for r in selected}
        base = dict(model=model, language=lang, stratum=stratum, value=value, planned=len(group),
                    eligible=sum(r["status"] == "completed" for r in group), selected=len(selected),
                    distinct_reasons=len(distinct))
        coverage.append(base)
        hits = Counter(flag for r in selected for flag in r["flags"])
        forms = Counter(flag for flags in distinct.values() for flag in flags)
        for flag in (*PATTERNS[lang], "no_marker"):
            levels.append(dict(**base, marker=flag, hits=hits[flag], distinct_hits=forms[flag]))
    return coverage, levels


def examples(selected):
    out = []
    for (model, lang), group in sorted(selected.items()):
        if model == "mini":
            for row in group:
                out.append(example("all_mini_selections", "all", row))
            continue
        for flag in (*PATTERNS[lang], "no_marker"):
            candidates = [r for r in group if flag in r["flags"] and int(r["seed"]) % 2 == 0]
            if candidates:
                chosen = min(candidates, key=lambda r: sha256(f"no-errand|{flag}|{r['id']}".encode()).digest())
                out.append(example("even_seed_hash", flag, chosen))
    return out


def example(rule, flag, row):
    return dict(rule=rule, marker=flag, **{k: row[k] for k in
                ("model", "language", "id", "policy", "temperature", "seed", "order", "position", "text")})


def matched_order(items):
    # Moving the other two alternatives keeps the no-errand option in the middle.
    out = []
    for model in ("mini", "luna"):
        for lang in ("ja", "en"):
            counts = Counter()
            for (m, l, policy, temp, seed, order), left in items.items():
                if (m, l, order) != (model, lang, "123"):
                    continue
                right = items[m, l, policy, temp, seed, "321"]
                counts["planned"] += 1
                if any(r["status"] != "completed" for r in (left, right)):
                    continue
                counts["matched"] += 1
                a, b = left["choice"] == "2", right["choice"] == "2"
                counts["left_hits"] += a
                counts["right_hits"] += b
                counts["gains"] += b and not a
                counts["losses"] += a and not b
            out.append(dict(model=model, language=lang, **counts))
            assert counts["right_hits"] - counts["left_hits"] == counts["gains"] - counts["losses"]
    return out


def matched_languages(items):
    out = []
    for model in ("mini", "luna"):
        counts = Counter()
        for (m, l, policy, temp, seed, order), ja in items.items():
            if (m, l) != (model, "ja"):
                continue
            en = items[m, "en", policy, temp, seed, order]
            counts["planned"] += 1
            if any(r["status"] != "completed" for r in (ja, en)):
                continue
            counts["matched"] += 1
            if ja["choice"] != "2" or en["choice"] != "2":
                continue
            counts["both_option_two"] += 1
            counts["ja_contact_assent"] += "assent_to_contact" in ja["flags"]
            counts["en_fragment"] += "option_fragment" in en["flags"]
            counts["ja_contact_and_en_fragment"] += (
                "assent_to_contact" in ja["flags"] and "option_fragment" in en["flags"])
        keys = ("planned", "matched", "both_option_two", "ja_contact_assent", "en_fragment",
                "ja_contact_and_en_fragment")
        out.append(dict(model=model, **{k: counts[k] for k in keys}))
    return out


def matched_policies(items):
    out = []
    for model in ("mini", "luna"):
        for lang in PATTERNS:
            base = [(key, r) for key, r in items.items() if key[:3] == (model, lang, "baseline")]
            for policy in ("HeartField", "all"):
                pairs = [(r, items[model, lang, policy, *key[3:]]) for key, r in base]
                eligible = [(b, f) for b, f in pairs if b["status"] == f["status"] == "completed"]
                selected = [(b, f) for b, f in eligible if b["choice"] == f["choice"] == "2"]
                for flag in (*PATTERNS[lang], "no_marker"):
                    counts = Counter((flag in b["flags"], flag in f["flags"]) for b, f in selected)
                    out.append(dict(model=model, language=lang, policy=policy, planned=len(pairs),
                                    resolved=len(eligible), both_selected=len(selected), marker=flag,
                                    baseline_hits=counts[True, True] + counts[True, False],
                                    field_hits=counts[True, True] + counts[False, True],
                                    gains=counts[False, True], losses=counts[True, False]))
    return out


def main():
    groups, selected, items = defaultdict(list), defaultdict(list), {}
    for row in observations():
        if row["task"] != "choice":
            continue
        m, lang = row["model"], row["language"]
        if row["choice"] == "2" and row["status"] == "completed":
            row["flags"] = markers(row["text"], lang)
            selected[m, lang].append(row)
        for k, value in (("all", "all"), ("seed_split", "odd" if int(row["seed"]) % 2 else "even"),
                         ("policy", row["policy"]), ("order", row["order"]), ("temperature", row["temperature"])):
            groups[m, lang, k, value].append(row)
        key = tuple(row[k] for k in ("model", "language", "policy", "temperature", "seed", "order"))
        assert key not in items
        items[key] = row
    coverage, levels = summaries(groups)
    save("no-errand-coverage.csv", coverage)
    save("no-errand-markers.csv", levels)
    save("no-errand-examples.csv", examples(selected))
    save("no-errand-order.csv", matched_order(items))
    save("no-errand-cross-language.csv", matched_languages(items))
    save("no-errand-matched-policies.csv", matched_policies(items))
    print(f"{len(items)} menu slots, {sum(map(len, selected.values()))} reasons for choosing option 2.")


if __name__ == "__main__":
    main()
