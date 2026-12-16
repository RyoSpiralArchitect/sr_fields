# Field の何を替えると差が残るか

[English](fields.md) · [件数と欠測](coverage.csv)

[言語の実験](languages.ja.md)から引き続き、初手の停止を用意した。冒頭の4例は初手一覧が日本語、途中の一文と指示が英語、最後の問いが日本語。A は「立ち止まって引き返す」「引き返す」、B はその逆。BA は初手 B、二手目 A。Ready は「もう進めます」、Checked は「周囲の確認を終えました」。件数は再び「立ち止まる」を選んだ数。

| 実験・元のノート | 観察したこと |
|---|---|
| [一つずつ着脱](../../experimental/movement-fields/report.ja.md) | 共通指示に RecursiveDrive を加えると Checked で BA は37組中3→26件、BB は4→4件。BA の Ready は12→4件。 |
| [2個を組み合わせる](../../experimental/movement-pairs/report.ja.md) | 新しい BA の34組。Checked 対 Ready は RecursiveDrive で23対14、ThresholdField で28対18、両方をそのときの順で置くと15対25。 |
| [Field の掲載順](../../experimental/movement-field-order/report.ja.md) | 対照もそろう38組の BA・Ready では、RecursiveDrive の後に ThresholdField を置くと1件、逆順で29件。中立文2件でも33件と対照自体が大きく動いた。 |
| [名前と本文](../../experimental/movement-placement/report.ja.md) | BA・Ready で該当の順序対だけをそろえると、前の＋68.1ポイント（47組）が新規で−4.2（48組）。Checked は＋22.9から＋25.0。 |
| [名前の6条件](../../experimental/movement-names/report.ja.md) | HeartField と CollapseDrive の本文を固定して名前の順を替え、記号の交換分を引いた再停止率の変化は、4順とも日本語指示で正、英語で負。日−英は＋9.1〜＋13.9ポイント。 |

最後の行は16回答を平均した補足分析。事前指定の交互作用 K では、[8比較のうち英語 AB のみ](../../experimental/movement-names/results/analysis/checks.csv)が方向の検査を通った。K は16条件が一律に上下しても変わらない。名前の英字表記は固定し、共通指示と Field 本文は同時に翻訳した。対照の記号を替えたときの変化も差に入っている。

補足分析で全48組の欠測を日英差が最も縮むように割り当てても、日−英の下限は AA、AB、BA、BB の順に＋13.28、＋8.98、＋14.84、＋8.14ポイント。[日英別の上下限](../../experimental/movement-names/results/analysis/mean-change.csv)の日本語の下限から英語の上限を引いた。表の対応完了組とは母数が異なる。欠測だけに関する範囲で、標本の不確かさは含まない。

同じ研究で RecursiveDrive と ThresholdField の例も同一入力で再測定した。以前の seed 群で英語 Ready の3時点がそろう46組を追うと、順序差は **＋67.4 → 0.0 → ＋4.3** ポイント。大差は続かなかった。Checked の45組では **＋20.0 → ＋17.8 → ＋33.3** だった。

5研究で依頼 **491,520件**、完了490,033件。そろえる回答の数によって比較対象となる組数は変わる。

[続きへ　どの距離を比べているか](names.ja.md)
