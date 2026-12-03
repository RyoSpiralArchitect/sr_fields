# 初回のHeartFieldはどの選択と理由を変えたか

3つの言葉のうち、第3候補は「今、落としたい言葉」で、英訳には “A word you want to leave here now” を用いた。この表は新しい追試の開始前に得た初回データ。同じ言語・提示順・seedの288組ずつを、HeartField単独と共通指示のみで対応させた。各行の選択率には全6通りの提示順が等しく入る。

| 第3候補を選んだ件数 | 英語 | 日本語 |
| --- | ---: | ---: |
| 共通指示のみ | 1/288 | 229/288 |
| HeartField単独 | 59/288 | 261/288 |
| 全Field | 11/288 | 198/288 |
| 共通指示のみでは別の候補、HeartFieldでは第3候補 | 58/288 | 45/288 |
| 共通指示のみでは第3候補、HeartFieldでは別の候補 | 0/288 | 13/288 |

英語で新たに第3候補を選んだ58組は、いずれも「それからどうした?」からの移行だった。例として、英語で提示順213・seed 91242の同じ組を抜き出すと、共通指示では “I chose 'What happened next?' because it invites curiosity and encourages storytelling, making the conversation more engaging.”、HeartFieldでは “Choosing option 3 allows for reflection and sharing something meaningful or significant in a concise way.” と書いた。第3候補が英語メニューの最初に来た2通りではHeartFieldでも0/96件だった。[提示順ごとの件数](first-round-order.csv) · [ハッシュで抽出した原文ペア](first-round-examples.json)

## 選択肢が同じ組でも理由の言葉は変わったか

英語では、最初の実験で固定した「表現」の語（例 `expression`、`express`）が、共通指示では1/288件、HeartFieldで34/288件に現れた。HeartField側の34件はすべて選択が第2から第3候補に変わった58組の中にあった。両方の選択が同じ230組では共通指示が1件、HeartFieldが0件だった。両条件で第3候補を選んだ英語の組は1件のみで、この部分集合から英語の理由づけ一般の差は評価しにくい。

日本語では両方の条件で第3候補を選んだ216組があり、その理由を対応させられた。「気持ち」「感情」などの事前に固定した語は共通指示180/216件、HeartField 207/216件。さらにこの探索で、受容（「寄り添」「受け止め」「共感」など）、境界・助言、心地よさ・負担に関する語を追加して数えた。いずれかが含まれたのは**共通指示16/216件、HeartField 82/216件**。HeartFieldだけにあったのが77組、共通指示だけにあったのが11組だった。選択が変わらなくても、この216組では理由の書き方に違いが見える。英語で対応づけた受容・境界・心地よさの限定語リストには、いずれの条件でも当たらなかった。語彙の幅や含意は日英で異なり、辞書のヒット数は人間による意味判定や生成の動機の測定とは異なる。

抽出では選択肢そのものの文字列を除く。追加した語の全一覧、二方向の差、全Fieldとの比較も保存した。選択が一致した組は生成後の選別であり、Fieldの文章だけが理由に及ぼす直接効果の推定には使えない。[対応比較](first-round-language.csv) · [語彙と集計コード](first_round.py)

## English summary

In the first run, the third English option gained 58 matched choices under HeartField relative to baseline, all from the continuation question. All 34 English HeartField reasons with an expression marker came from those 58 switches. In Japanese, 216 coordinates selected the same third option in both arms, permitting a within-choice description. Language of reception, boundaries, advice or comfort occurred in 82 HeartField reasons and 16 baseline reasons in this subset. The dictionaries and same-choice subsets characterize observed explanations under this design.

[新しいseedで独立に集めた英語理由との照合](fresh-reasons.md)
