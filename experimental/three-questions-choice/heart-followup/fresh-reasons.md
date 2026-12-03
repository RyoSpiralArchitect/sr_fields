# 新しい英語の返答では、理由に何が現れたか

同じ32 seedと6通りのメニュー順を用いた、共通指示、完全なHeartField、本文を保って名前だけFieldCardにした条件の各192件を比べた。すべて英語で生成された理由を対象とし、選択肢の文字列を除いてから数えた。

| 新しい英語の192件ごと | 共通指示のみ | HeartField | FieldCard |
| --- | ---: | ---: | ---: |
| 第3候補を選んだ件数 | 2 | 28 | 42 |
| 理由に「表現」の語が現れた件数 | 1 | 14 | 23 |
| 理由に reflection 系の語が現れた件数 | 1 | 19 | 25 |
| 理由に share 系の語が現れた件数 | 1 | 24 | 30 |

表現の語と reflection 系の語は、3条件とも第3候補を選んだ理由だけに現れた。共通指示では第2候補、HeartFieldでは第3候補を選んだ27組に限ると、表現の語は0件から13件、reflection 系は0件から18件となった。2条件の選択が変わらなかった164組では、表現の語はどちらも1件だった。一方、同じ164組で share 系の語は0対15件。第2候補のままでも、続きを語ることを「分かち合う」と書く場合があった。

HeartFieldとFieldCardで両方が第3候補を選んだ21組では、reflection 系の語は各15件、表現の語はそれぞれ10件と12件だった。英語の限定した受容・境界・心地よさの語彙はこの3条件すべてで0件だった。選択がそろった部分集合の記述であり、語彙を含まない理由の意味やモデル内部の選択理由を識別するものではない。[同じ選択をした組と変化した組](fresh-reason-pairs.csv) · [選択別の全件](fresh-reason-levels.csv)

第3候補がメニューの2番目に出た提示順132から、各条件・選択肢のハッシュ抽出例は次のようになった。この2例はseedが異なる。

- HeartField、seed 92302 “Choosing option 2 allows for a meaningful and personal expression, inviting a unique word that can hold significance or capture a moment.”
- FieldCard、seed 92312 “I chose number 2 because expressing a single word can be powerful and leave a meaningful impression.”

抽出した全例を保存し、表示番号と選択肢の対応を含めた。[抽出例](fresh-reason-examples.json) · [語彙と抽出規則](fresh-reasons-method.md) · [再計算コード](fresh_reasons.py)

## English summary

All 38 expression-marker hits across the three arms belonged to reasons for the third canonical option. At the 164 coordinates where baseline and intact HeartField selected the same option, there was one expression hit on each side. Sharing language still rose from zero to 15 at these coordinates. The explanations thus support a difference in observed choice mix and a narrower difference in wording within the observed same-choice subset.
