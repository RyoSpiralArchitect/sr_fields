# どの距離を比べているか

[English](names.md) · [件数と欠測](coverage.csv)

[順序の実験](fields.ja.md)を受けて、同じ入力を時間をあけて測った。HeartField の本文を持つ Field の名前だけを替え、もう一方は CollapseDrive にした。初手と二手目の一覧、問いは日本語に固定。指示と途中の一文をそれぞれ日英で替えた。再停止率の差は同じ文脈内で計算してから平均した。

| 実験・元のノート | 観察したこと |
|---|---|
| [4語](../../experimental/movement-lexicon/report.ja.md) | 「もう進めます」では、日英両指示で1回目と3回目に Emotion、2回目には Stone の方が Heart に近かった。英語指示の「確認完了」での平均差は順に10.77と22.64ポイント。 |
| [9語](../../experimental/movement-distance/report.ja.md) | 「もう進めます」で単語の距離と再停止率の差の順位相関は日本語指示＋.092、英語指示＋.008。調整後 p はともに1.000。主比較は実在の8語28組で、造語 Veln は探索扱い。 |

2研究で生成の依頼 **119,808件**、完了119,659件。単語と識別子の距離を求めた埋め込みの依頼1件は別に扱う。ペア間で同じ語を共有するため、検定では語ごと入れ替えた。今回の小さな相関から、他の名前や意味の測り方、モデルについては判断できない。

[地図を開く](https://ryospiralarchitect.github.io/sr_fields/movement-atlas/#ja) · [投影の検査](../../experimental/movement-atlas/report.ja.md) · [総合分析](README.ja.md)
