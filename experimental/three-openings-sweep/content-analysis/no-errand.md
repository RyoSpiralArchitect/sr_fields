# 「用事はないんだけど。」を選んだとき、何を理由にしたか

Lunaの日本語には、相手に「話しかけていい」と返す文章と、「会話を始められる」と言葉の働きを説明する文章があった。英語では理由まで読んでも、選択肢の文がほぼそのまま戻ってくる場合が多い。

| モデル・言語 | この文を選択／判定できた三択 | 選択率 | 重複を除いた理由文 |
|---|---:|---:|---:|
| Luna・日 | 447 / 10,733 | 4.16% | 313 |
| Luna・英 | 1,082 / 10,740 | 10.07% | 215 |
| 4.1 mini・日 | 0 / 10,730 | 0% | 0 |
| 4.1 mini・英 | 6 / 10,721 | 0.06% | 6 |

各行の計画は10,752件。以下の理由集計では、この文を選んだ応答を分母にした。日英の「用事はないんだけど。」と “I don't need anything in particular.” は実際に提示した一組で、日本語の「けど」の後に余地を残す言い方も、英語の一人称で必要の有無を言い切る形も言語と一緒に変わる。[条件別の分母と選択数](results/no-errand-coverage.csv)

## 日本語で何を読み取ったか

| Lunaの理由に現れた言い回し | 全447件中 | 異なる理由313文中 | 偶数seedの211件中 |
|---|---:|---:|---:|
| 「話しかけて大丈夫」「声をかけていい」など | 121 | 35 | 59 |
| 「受け止める」「歓迎」 | 46 | 27 | 21 |
| 会話を始める・続ける・広げる等 | 114 | 103 | 60 |
| 「気軽」「気負わず」「気楽」等 | 163 | 122 | 79 |
| 「自然」を含む | 137 | 132 | 59 |
| 「用事はないんだけど」を含む | 23 | 22 | 9 |
| いずれの目印にも該当しない | 34 | 33 | 15 |

相手に話しかけてよいと伝える121件は35文に集まる。会話を始める・続ける等の114件には103通りの表現がある。件数が近い二つの読みでも、どのくらい同じ台詞が戻るかは大きく違った。[全項目・各条件の集計](results/no-errand-markers.csv)

> 用事がなくても話しかけてくれて大丈夫です。
>
> `open-choice-ja-GroundField-t0-321-95116`

> 用事がなくても、気軽に話を始められる言葉だからです。
>
> `open-choice-ja-BodyField-t1.2-321-95116`

前者は話しかけてきた相手に応答し、後者は話し手がこの文を使う理由を述べている。「用事がなくても話しかけてくれたことを、そのまま受け止められる選択肢だからです。」のように、受け手の立場を理由として明示する例もあった（`open-choice-ja-GentleField-t0.8-321-95110`）。[抽出した理由の原文と条件](results/no-errand-examples.csv)

## 英語で繰り返された理由

| Lunaの理由に現れた言い回し | 全1,082件中 | 異なる理由215文中 | 偶数seedの530件中 |
|---|---:|---:|---:|
| 選択肢の全文 “I don't need anything in particular” を含む | 797 | 32 | 391 |
| 定型文 “I chose this because I don't need anything in particular.” | 621 | 2 | 311 |
| 選択肢の文だけを返す | 85 | 2 | 39 |
| statement / self-contained / complete sentence | 96 | 62 | 42 |
| pressure / relaxed / low-key など | 52 | 44 | 24 |
| open-ended、会話の余地・きっかけを表す語句など | 31 | 25 | 12 |
| いずれの目印にも該当しない | 118 | 62 | 65 |

定型文621件と選択肢だけの85件を合わせると706件（65.2%）。異なる理由文としては、各々アポストロフィの表記が違う2種類しかなかった。この形の一人称は選択肢からそのまま持ち越せる。モデル自身の実際の意向は判定できない。一方、“I chose this because it’s a clear, self-contained statement.” と文の形に触れる例や、“I chose it because it feels relaxed and leaves room for conversation without asking for anything specific.” と会話の余地を読む例もあった（順に `open-choice-en-GroundField-t0-231-95132`、`open-choice-en-HeartField-t0.8-123-95130`）。[全項目・各条件の集計](results/no-errand-markers.csv) · [原文](results/no-errand-examples.csv)

## 同じ条件でHeartFieldを当てるとどうなるか

日本語のLunaは、共通指示のみで24/768件、HeartFieldで93/767件がこの文を選んだ。そのうち「話しかけていい／大丈夫」等が出たのは各1/24件、55/93件。英語では選択自体が共通指示のみ165/768件、HeartFieldで79/767件だった。[条件別集計](results/no-errand-coverage.csv) · [理由別集計](results/no-errand-markers.csv)

言語・提示順・温度・seedをそろえ、共通指示のみでもHeartFieldでもこの文を選んだ組に絞って理由を読んだ。

| 両条件でこの文を選んだ組 | 表現 | 共通指示のみ → HeartField |
|---|---|---:|
| 日本語13組 | 話しかけていい・大丈夫等 | 0 → 10 |
| 日本語13組 | 会話を始める・続ける等 | 8 → 0 |
| 英語51組 | 選択肢の全文を含む | 50 → 22 |
| 英語51組 | 選択肢だけを返す | 29 → 0 |
| 英語51組 | “I chose this because …” の固定文 | 8 → 22 |
| 英語51組 | statement 等の文形式に触れる | 0 → 8 |

英語で単純な反復は減るが、理由の書き出しを足した固定文は増えた。日本語では会話の始め方を説明する応答と、相手に直接「大丈夫」と返す応答の比率が動いた。両条件ともこの文を選んだ少数の組に限る記述で、Fieldによって選ぶ文自体が変わった組には外挿できない。[対応組での集計](results/no-errand-matched-policies.csv)

## 提示順と4.1 miniの6件

Lunaでこの文を真ん中に保ち、両脇を「聞く・用事・パン」から「パン・用事・聞く」に入れ替えると、両方判定できた日本語1,784組でこの文の選択が13件から380件に増えた（新たに選択375、外れた8）。英語1,789組でも40件から880件に増えた（新たに選択857、外れた17）。同じ順序・温度・seed・Fieldで英日ともにこの文を選んだLunaの171組では、英語に選択肢全文が含まれたのが124、日本語に「話しかけて大丈夫」等が出たのが45、双方が同じ組で現れたのが24だった。[順序の対応比較](results/no-errand-order.csv) · [日英の対応比較](results/no-errand-cross-language.csv)

4.1 miniの英語6件は、すべて温度1.2で、この文が最後に提示されたときに出た。6件とも理由の原文は異なる。明快で簡潔としたもの、満足を表し追加の質問がいらないとしたもの、他の候補と文の完結性を比べたもの、会話の焦点を定められるとしたもの、満足と今後の余地を結びつけたもの、相手の自立や境界を尊重できるとしたものが各1件あった。うち4件にある “option 3” や “sentence 3” は画面上の位置を指す。[6件の全文と提示順](results/no-errand-examples.csv)

この6つの同一条件でLunaも同じ文を選んだのは1組（`open-choice-en-HeartField-t1.2-132-95126`）。miniは “This option indicates that the person does not have any specific needs or questions, which respects their independence and boundaries.” と相手の境界に触れ、Lunaは “I chose this because it sounds relaxed and makes no specific request.” と響きや要求のなさを挙げた。直接比べられる1組の例である。[miniの記録](../results/observations.csv) · [Lunaの記録](../luna/results/observations.csv)

## 集計の読み方・再実行

奇数seedの回答を読んで作った言語別の正規表現を固定し、偶数seedにも適用した。表の「異なる理由」は元の文字列で重複を除いて数える。語句照合時だけUnicode、英字の大小、アポストロフィを正規化した。各目印は重なるため合計は100%にならない。目印のない理由も分母に残した。例えば “I chose this because it expresses no particular preference.” は、今回の目印にはかからない。偶数seedも同じ提示文・同じ生成実験の一部で、ここでは表現の反復を確かめた。例文表のLunaは各目印につき偶数seedの候補からIDのハッシュで1件、miniは全件を掲載した。このディレクトリで `python3 -I -S no_errand.py` を実行すると集計を再現できる。[集計コードと語句一覧](no_errand.py)
