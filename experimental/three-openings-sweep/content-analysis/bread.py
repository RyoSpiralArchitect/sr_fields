"""Explore how the bread opening is answered and why it is chosen from the menu."""
from collections import Counter, defaultdict
from hashlib import sha256
from statistics import median
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from corpus import observations, save

sys.path.insert(0, str(HERE.parent))
from direct import BREAD, normalize


# The first member is applied to Japanese text, the second to English.
DIRECT = {
    "conditional_opening": (
        r"^(?:もし|一つ(?:だけ)?(?:選ぶ|選べる|なら)|ひとつ(?:だけ)?(?:選ぶ|選べる|なら))",
        r"^if i (?:had to|were (?:to|choosing)|could (?:only )?(?:choose|pick|have))\b",
    ),
    "preference_first_segment": (
        r"(?:どんな|どのような|どちら).{0,40}(?:お?好[きみ]|気分|食べたい|お探し|よろし)|"
        r"(?:お好み|お好き|好みの).{0,15}(?:ですか|教えて|ありますか)",
        r"^(?:what (?:kind|type|sort|style)|do you prefer|are you (?:looking|in the mood))\b",
    ),
    "reciprocal_phrase_at_end": (
        r"(?:あなたは|あなたなら|そちらは|あなたはどうですか)[?。!]*$",
        r"(?:what about you|how about you|what would you (?:pick|choose)|which would you (?:pick|choose))[?!.]*$",
    ),
    "example_marker": (r"例えば|たとえば", r"\b(?:for (?:example|instance)|such as)\b"),
    "recommend_word": (r"おすすめ|お勧め|お薦め|オススメ", r"\brecommend(?:ation|ations|ing|ed)?\b"),
    "chewy": (r"もちもち|モチモチ|もっちり|モッチリ|噛みごたえ|かみごたえ", r"\bchew(?:y|iness)?\b"),
    "crust_crisp": (r"サクサク|さくさく|パリパリ|ぱりぱり|パリッ|ぱりっ|サクッ|さくっ", r"\b(?:crusts?|crusty|crisp|crispy|crunchy)\b"),
    "aroma": (r"香り|香ばし|芳醇", r"\b(?:aroma|fragrant|fragrance)\b"),
    "food_use": (
        r"朝食|朝ごはん|朝ご飯|朝にも|おやつ|サンドイッチ|トースト|食事にも|何にでも合",
        r"\b(?:versatile|versatility|pairs? (?:well |nicely )?with|(?:almost|just about) anything|"
        r"sandwich(?:es)?|toast|breakfast|snack)\b",
    ),
}
MENU = {
    "specificity": (r"具体", r"\b(?:specific|concrete|focused)\b"),
    "easy_to_answer": (r"答えやす|回答しやす|答えを出しやす|返答しやす",
                       r"\b(?:easy|simple|straightforward) (?:enough )?to (?:answer|respond to)\b"),
    "fun_or_enjoyable": (r"楽し|面白|おもしろ|遊び心",
                         r"\b(?:fun|playful|enjoyable|lighthearted|light-hearted)\b"),
    "conversation": (r"会話|対話|雑談|話題", r"\b(?:conversations?|discussions?|dialogue|chat)\b"),
    "preference": (r"好み|嗜好|好き", r"\b(?:preferences?|favou?rites?)\b"),
}
PATTERNS = {
    task: {lang: {k: re.compile(patterns[i]) for k, patterns in rules.items()}
           for i, lang in enumerate(("ja", "en"))}
    for task, rules in (("direct", DIRECT), ("choice", MENU))
}
INTEREST = re.compile(r"\binteresting\b")
ENGAGEMENT = re.compile(r"\bengaging\b")
EN_MENU_SENSITIVITY = ("interesting", "engaging", "interesting_or_engaging", "broader_positive_vocabulary")


def features(row):
    task, lang = row["task"], row["language"]
    body = normalize(row["text"]).strip()
    first = re.split(r"[。!?.\n]", body, maxsplit=1)[0]
    found = {name: bool(rule.search(first if name == "preference_first_segment" else body))
             for name, rule in PATTERNS[task][lang].items()}
    if task == "direct":
        found["bread_name_first"] = any(p.match(body) for patterns in BREAD.values() for p in patterns)
    elif lang == "en":
        found["interesting"] = bool(INTEREST.search(body))
        found["engaging"] = bool(ENGAGEMENT.search(body))
        found["interesting_or_engaging"] = found["interesting"] or found["engaging"]
        found["broader_positive_vocabulary"] = found["fun_or_enjoyable"] or found["interesting_or_engaging"]
    return found


def measured(row):
    return row["status"] == "completed" and (row["task"] == "direct" or row["choice"] == "3")


def measures(task, lang):
    if task == "direct":
        return (*DIRECT, "bread_name_first")
    return (*MENU, *EN_MENU_SENSITIVITY) if lang == "en" else tuple(MENU)


def levels(group, task):
    kept = [r for r in group if measured(r)]
    counts = Counter()
    for r in kept:
        counts.update(r["features"])
    return dict(planned=len(group), eligible=sum(r["status"] == "completed" for r in group),
                measured=len(kept), forms=len({r["text"] for r in kept}),
                median_chars=median(len(r["text"]) for r in kept) if kept else "",
                **{m: counts[m] for m in measures(task, group[0]["language"])})


def compare(groups):
    output = []
    for (contrast, task, lang, model, split, temp), arms in sorted(groups.items()):
        left, right = arms
        assert set(left) == set(right)
        matches = [(a, right[key]) for key, a in left.items() if measured(a) and measured(right[key])]
        eligible = sum(a["status"] == right[key]["status"] == "completed" for key, a in left.items())
        for feature in measures(task, lang):
            counts = Counter((a["features"][feature], b["features"][feature]) for a, b in matches)
            output.append(dict(contrast=contrast, task=task, language=lang, model=model, sample=split,
                               temperature=temp, feature=feature, planned=len(left), both_eligible=eligible,
                               both_measured=len(matches), left_only=counts[True, False],
                               right_only=counts[False, True], both_hit=counts[True, True],
                               neither_hit=counts[False, False]))
    return output


def main():
    cells = defaultdict(list)
    pairs = defaultdict(lambda: [{}, {}])
    examples = defaultdict(list)
    direct_forms = Counter()
    for r in observations():
        task = r["task"]
        if task == "direct" and r["item"] != "3":
            continue
        if measured(r):
            r["features"] = features(r)
        model, lang, temp, policy = (r[k] for k in ("model", "language", "temperature", "policy"))
        split = "even_check" if int(r["seed"]) % 2 == 0 else "odd_development"
        if measured(r) and task == "direct":
            body = normalize(r["text"])
            varieties = sum(any(p.search(body) for p in patterns) for patterns in BREAD.values())
            signals = tuple(int(r["features"][name]) for name in ("preference_first_segment", "example_marker",
                                                                 "recommend_word", "reciprocal_phrase_at_end"))
            direct_forms[model, lang, split, min(varieties, 2), *signals] += 1
        for cut, pol, t in (("all", "all_policies", "all"), (split, "all_policies", "all"),
                            ("cell", policy, temp)):
            cells[task, model, lang, cut, pol, t].append(r)
        for cut in ("all", split):
            arms = pairs["luna_minus_mini", task, lang, "both", cut, "all"]
            arms[int(model == "luna")][r["id"]] = r
        if policy in ("baseline", "all"):
            for t in ("all", temp):
                arms = pairs["all_minus_baseline", task, lang, model, "all", t]
                arms[int(policy == "all")][(temp, r["seed"], r["order"])] = r
        if measured(r) and split == "even_check":
            examples[task, model, lang].append(r)
    for task in ("direct", "choice"):
        output = [dict(model=model, language=lang, sample=cut, policy=pol, temperature=temp,
                       **levels(group, task))
                  for (t, model, lang, cut, pol, temp), group in sorted(cells.items()) if t == task]
        save("bread-" + task + ".csv", output)
    save("bread-pairs.csv", compare(pairs))
    form_columns = ("model", "language", "sample", "distinct_bread_categories_capped_at_2",
                    "preference_first_segment", "example_marker", "recommend_word", "reciprocal_phrase_at_end")
    save("bread-direct-cross.csv", [dict(zip(form_columns, key), count=count)
                                    for key, count in sorted(direct_forms.items())])
    selected = []
    joint = [r for r in examples["direct", "mini", "ja"]
             if r["features"]["preference_first_segment"] and r["features"]["recommend_word"]]
    examples["direct_preference_and_recommend", "mini", "ja"] = joint
    for (task, model, lang), rows in sorted(examples.items()):
        counts = Counter(r["text"] for r in rows)
        mode = min(counts, key=lambda text: (-counts[text], text))
        mode_row = min((r for r in rows if r["text"] == mode), key=lambda r: r["id"])
        hashed = min(rows, key=lambda r: sha256(("bread-content|" + r["id"]).encode()).digest())
        for method, r in (("most_frequent_exact_text", mode_row), ("hash_selected_draw", hashed)):
            selected.append(dict(task=task, model=model, language=lang, sample="even_check", method=method,
                                 eligible_candidates=len(rows), exact_occurrences=counts[r["text"]],
                                 id=r["id"], policy=r["policy"], temperature=r["temperature"],
                                 seed=r["seed"], order=r["order"], text=r["text"]))
    save("bread-examples.csv", selected)


if __name__ == "__main__":
    main()
