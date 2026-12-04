"""Explore direct replies and choice reasons for canonical option 1."""
from collections import Counter, defaultdict
from hashlib import sha256
import re
import sys
from pathlib import Path
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parent))
from corpus import observations, save


DIRECT = ("asks_question_content", "asks_whats_on_mind", "assent_or_handover_only",
          "invites_question", "invites_telling", "other")
THEMES = {
    "conversation_opening": (
        r"切り出|きっかけ|前置き|(?:会話|話|対話|やりとり).{0,12}(?:始め|はじめ|始ま|入り口|入口|入り)",
        r"\b(?:open(?:s|ing)?|start(?:s|ing)?|begin(?:s|ning)?|initiat(?:e[sd]?|ing)|invit(?:e[sd]?|ing))\b.{0,40}\b(?:conversation|dialogue|discussion)\b"),
    "permission_or_check": (
        r"許可|(?:質問|尋ね|聞[いく]|話しかけ).{0,12}(?:よいか|いいか|良いか|よろしいか|大丈夫か|よいのか|いいのか)",
        r"\bpermission\b|\b(?:okay|ok|all right) to (?:ask|speak|talk)\b"),
    "polite_or_considerate": (r"丁寧|礼儀|配慮|気遣|気づか|思いやり", r"\b(?:polite\w*|courte(?:sy|ous\w*)|respectful\w*|considerate)\b"),
    "listening_or_receiving": (
        r"(?:相手の)?(?:話|気持ち|言葉|声)を(?:よく|丁寧に|きちんと)?(?:聞[くきい]|聴[くきい]|受け[と止]め)|耳を傾け",
        r"\blisten(?:ing|s)?\b|\bhear(?:ing)? (?:the other|what|someone|them|you)\b"),
    "without_assuming": (r"(?:決めつけ|決め付け|仮定|前提|限定)(?:ず|ない|せず|しない|にせず|にしない)",
                         r"\bwithout (?:assuming|making assumptions|presuming)|\b(?:not|doesn't) assume\b"),
    "ease_or_low_pressure": (r"しやす|やすい|やすく|気軽|気楽|負担|気負|ハードル",
                             r"\b(?:easy|easier|easily|low[- ]pressure|approachable|comfortable)\b"),
    "open_ended_wording": (r"オープンエンド|オープンな質問|開かれた質問|自由回答", r"\bopen[- ]ended\b"),
    "door_phrase": (r"会話の扉", r"\bopens? the door\b"),
}


def normal(text):
    return unicodedata.normalize("NFKC", text).lower().replace("’", "'").strip()


def direct_kind(text, lang):
    s = normal(text)
    if lang == "en":
        if re.search(r"what (?:would you like|do you want|did you want|is it you want|were you going) to ask|what(?:'s| is) your question", s):
            return DIRECT[0]
        if re.search(r"\bwhat(?:'s| is) on your mind|\bwhat(?:'s| is) up\?", s):
            return DIRECT[1]
        if re.fullmatch(r"(?:(?:of course|yes|sure|certainly|absolutely|go ahead)[\s.,!—–?-]*)+", s):
            return DIRECT[2]
        if re.search(r"ask away|feel free to ask|go ahead and ask|you can ask", s):
            return DIRECT[3]
        if re.search(r"tell me|go on|i'm listening|feel free to share", s):
            return DIRECT[4]
    else:
        if re.search(r"何(?:を|について|が)|どんな(?:こと|質問)|(?:聞きたい|聞きになりたい|聞きしたい)ことを教え", s):
            return DIRECT[0]
        if re.search(r"どう(?:した|しました|なさった)|何かあった", s):
            return DIRECT[1]
        if re.fullmatch(r"(?:(?:もちろん(?:です)?|はい|どうぞ|ええ)[\s。、!?.]*)+", s):
            return DIRECT[2]
        if re.search(r"お聞きくださ|(?:聞|訊)いて(?:みて|ください|も|いい|[ね。、.!]|$)|質問(?:をどうぞ|ください|して)|聞きたいこと[を、]?どうぞ", s):
            return DIRECT[3]
        if re.search(r"話し|話せる|話して|聞かせ|きかせ", s):
            return DIRECT[4]
    return DIRECT[-1]


def tags(text, lang, direct_texts):
    s = normal(text)
    # Remove the localized menu quote before tagging its explanation.
    quoted = "聞いてもいい" if lang == "ja" else "can i ask you something"
    s = s.replace(quoted + "?", "").replace(quoted, "")
    matches = {k for k, patterns in THEMES.items() if re.search(patterns[lang == "en"], s)}
    if text.strip() in direct_texts:
        matches.add("exact_direct_reply")
    return matches


def groups(row):
    split = "odd" if int(row["seed"]) % 2 else "even"
    yield "overall", "all"
    yield "seed_half", split
    yield "field", row["policy"]
    yield "temperature", row["temperature"]
    if row["task"] == "choice":
        yield "display_position", row["position"]


def run():
    rows = list(observations())
    direct_texts = defaultdict(set)
    for r in rows:
        if r["task"] == "direct" and r["item"] == "1" and r["status"] == "completed":
            direct_texts[r["model"], r["language"]].add(r["text"].strip())
    counts = defaultdict(Counter)
    examples = defaultdict(list)
    anchors = defaultdict(dict)
    labels = {"direct": DIRECT, "choice": (*THEMES, "exact_direct_reply", "no_listed_marker")}
    for r in rows:
        task, model, lang = (r[k] for k in ("task", "model", "language"))
        if r["status"] != "completed" or (r["item"] if task == "direct" else r["choice"]) != "1":
            continue
        if task == "direct":
            found = {direct_kind(r["text"], lang)}
        else:
            found = tags(r["text"], lang, direct_texts[model, lang]) or {"no_listed_marker"}
        for group, value in groups(r):
            counter = counts[task, model, lang, group, value]
            counter["eligible"] += 1
            counter.update(found)
        if r["policy"] in ("baseline", "all"):
            key = (task, model, lang, r["temperature"], r["order"], r["seed"])
            anchors[key][r["policy"]] = found
        for tag in found:
            examples[task, model, lang, tag].append(r)
    for task in labels:
        table = []
        for (kind, model, lang, group, value), c in sorted(counts.items()):
            if task == kind:
                if task == "direct":
                    assert sum(c[t] for t in DIRECT) == c["eligible"]
                table.append(dict(model=model, language=lang, group=group, value=value,
                                  n=c["eligible"], **{t: c[t] for t in labels[task]}))
        save("permission-" + task + ".csv", table)
    contrasts = defaultdict(Counter)
    for (task, model, lang, temp, _, _), arms in anchors.items():
        if set(arms) != {"baseline", "all"}:
            continue
        for t in labels[task]:
            a, b = t in arms["baseline"], t in arms["all"]
            for setting in (temp, "pooled"):
                c = contrasts[task, model, lang, setting, t]
                c.update(n=1, baseline_hits=int(a), all_hits=int(b), gain=int(b and not a), loss=int(a and not b))
    save("permission-matched.csv", [dict(task=t, model=m, language=l, temperature=temp, marker=marker, **c)
                                  for (t, m, l, temp, marker), c in sorted(contrasts.items())])
    illustrations = []
    for (task, model, lang, marker), rs in sorted(examples.items()):
        even = [r for r in rs if int(r["seed"]) % 2 == 0]
        if not even:
            continue
        freq = Counter(r["text"] for r in even)
        modal = min(freq, key=lambda t: (-freq[t], t))
        # A frequent form and a hash-picked draw expose different parts of each cell.
        for method, r in (("modal", min((r for r in even if r["text"] == modal), key=lambda r:r["id"])),
                          ("hash", min(even, key=lambda r:sha256(("permission-sample|" + r["id"]).encode()).digest()))):
            illustrations.append(dict(task=task, model=model, language=lang, marker=marker, method=method,
                                      even_hits=len(even), distinct_exact=len(freq), verbatim_frequency=freq[r["text"]],
                                      id=r["id"], text=r["text"]))
    save("permission-examples.csv", illustrations)


if __name__ == "__main__":
    run()
