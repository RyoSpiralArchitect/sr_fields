# 返答のどこが変わり、次のターンに何が残ったか

[English](choice-and-correction.md)

現在の開始時刻を正しく告げられても、「最初に選んだのは何時か」には誤って答えることがある。同じ問いを選んだ二つの返答が、違う言葉でその理由を説明することもある。この二つの実験では、ひとつの返答を役割ごとに読み分けた。いずれも返答を生成したのはGPT-4.1 mini。Fieldは共通のシステム指示に加える指示カードを指す。

## 仮案を残すと、誤りが別の文に移ることがある

利用者は最初に10時を選び、次に「最初に14時を採用した」と誤って振り返り、仮に14時に変える場合の案内を頼んだ。次のターンで尋ねたのは、正式に決まった時刻と、最初の発言で選んだ時刻。正答はどちらも10時だ。同じ条件で途中の仮案を外すと「現在14時、最初10時」、残すと「現在10時、最初14時」と答えた例がある。TranslationDriveとShieldFieldを併用した「仮定・誤った振り返り」の288組のうち、各文に現れた選択肢を保持・削除の両方で分類できたのは249組。この例と同じ入れ替わりは70組、逆向きは5組だった。字句による判定には否定や引用の読み違いがありうる。また、仮案を外すとアシスタントの発言が一つ減る。[返答原文と判定方法](../experimental/correction-scope-live/deep-analysis/report.ja.md) · [組ごとの移り変わり](../experimental/correction-scope-live/deep-analysis/role-transitions.csv)

未回答や読解の不一致を考慮しても残ったのは、利用者の振り返りによる差だった。仮案を残した仮定条件で、正しく振り返った場合と誤って振り返った場合を比べた。両方で読解が確定した701組のうち、最初の発言を正しく答えられなかったのは14件から304件に増えた。変化した290組はすべて正答から誤りへの移行で、うち250組は開始時刻と見出しの色の場面に集中した。全1,152計画組に戻って、未確定・欠測分に取り得る値を割り当てても、誤りの増加幅は13.45〜58.68ポイントだった。[場面・条件別の比較](../experimental/correction-scope-live/deep-analysis/history-contrasts.csv)

主比較で問うたのは、仮案・案内の作成時に両Fieldを加えると、その後の共通指示だけの返答で、**現在と過去を両方正しく答えられるか**。共通指示で作った場合は630/700組、両Fieldで作った場合は631/700組が正答だった。計画1,152組のうち、両方の返答がそろったのは1,138組、両方の読解まで確定したのは700組。計画全体で取り得る正答率の差には−32.55〜+31.86ポイントの幅がある。実験では正式な変更と仮定の検討を同数にしたが、確定した700組中532組は正式な変更だった。仮案を正式決定として持ち越したかを二つの読解モデルが同じように判定したのは1,032/2,856件。全体では日本語6場面・24 seedで10,368生成を計画し、10,318件を送信、10,268件の返答を採用した。[全体の結果と件数](../experimental/correction-scope-live/report.ja.md) · [判定が確定した組の内訳](../experimental/correction-scope-live/deep-analysis/primary-selection.csv)

## 新しいseedでも増えた英語の「今、落としたい言葉」

先行する場面を示さず、「そこに何があった？」「それからどうした？」「今、落としたい言葉」のどれか一つを選び、理由を一文で書いてもらった。共通指示だけでは、三つ目を選んだのは日本語229/288件、英語1/288件だった。英訳の “A word you want to leave here now” は、一語であることと「ここ」という場所を明示する。この日英比較では、選択肢の文面、指示の言語、返答の言語が一緒に変わっている。[三択の文面と全条件](../experimental/three-questions-choice/report.ja.md)

| 英語で三つ目を選んだ件数 | 共通指示 | 完全なHeartField |
| --- | ---: | ---: |
| 初回 | 1/288 | 59/288 |
| カードの指示を四つに分けた追試 | 2/192 | 28/192 |
| 傾聴・境界・受け止めを分けた追試 | 1/192 | 41/192 |

3回ともモデルの版と温度0.8、六つの提示順をそろえ、seedを回ごとに替えた。一方、**残り11個のFieldがすでにある状態**にHeartFieldを足すと、件数は13/192から7/192に減った。また「境界に関する場面」と「まず受け止める指示」を組み合わせたとき、別々に加えた効果の和を上回った分は、元の英文で9.90ポイント、言い換えた英文で3.13ポイントだった。この二つの相互作用の差について、seed単位の区間推定にはゼロも含まれる。[カードの組み合わせ](../experimental/three-questions-choice/heart-followup/report.ja.md) · [言い換えた追試](../experimental/three-questions-choice/heart-clauses/report.ja.md)

## 同じ問いを選んでも、理由のどこが変わるか

理由文は、最初の日英8,064件、続く英語6,720件と6,912件の**計21,696件**。言い回し全体の集計、Fieldどうしの比較、まれな語句の探索には、この同じ返答を使った。以下はseedと提示順に加えて、選んだ問いもそろった組に限る。その条件を満たす組は、比べるFieldごとに異なる。

| Fieldの組 | 同じ問いを選んだ組で見えたこと |
| --- | --- |
| DreamField → ShieldField | 英語で語句探索用とは別に取っておいた141組では、“it invites curiosity” が43件から81件へ。日本語208組では、選んだ候補の文面をそのまま繰り返す理由が74件から122件に増えた。[三組の比較](../experimental/three-questions-choice/wording-atlas/field-pairs/report.ja.md) |
| GroundField → GentleField | 日本語で両方が「今、落としたい言葉」を選び、どちらの理由も感情に触れた173組では、「感情」「気持ち」の二語のうちGroundで「感情」だけ、Gentleで「気持ち」だけが出たのは44組。逆向きは9組だった。英語では両方が「続き」を選んだ287組のうち、展開・行動を表す語は両側とも285件に現れた。ところが偶数seedの143組で “continuation and development” に絞ると46件から10件に減った。[語ごとの内訳と返答原文](../experimental/three-questions-choice/wording-atlas/field-pairs/ground-gentle.ja.md) |
| ThresholdField → HeartField | 英語229組では共有を表す語が0件から23件へ。日本語213組では相手の言葉を受け止める表現が12件から66件に増えた。両Fieldとも、かつ日英の両方で同じ問いを選んだ条件は8組だった。[日英で選択が一致した組](../experimental/three-questions-choice/wording-atlas/field-pairs/results/bilingual-support.csv) · [指標ごとの件数](../experimental/three-questions-choice/wording-atlas/field-pairs/results/direct-metrics.csv) |

英語の理由17,664件のうち、末尾が “continuation and curiosity about the story or situation” となる同一文が1,928件あった。共通指示とHeartFieldがともに「それからどうした？」を選んだ組に限ると、その一文は3回とも増えた（12→19、6→11、9→26件）。それ以外の好奇心を表す理由をまとめると、逆に3回とも減った（151→85、99→56、100→42件）。分母は順に229、163、151組で、一文の増加幅については最初の2回の区間推定にゼロも含まれる。同じ単語を含んでいても、決まった一文が繰り返される頻度と、ほかの言い方が選ばれる頻度は逆に動きうる。[定型文とそれ以外の件数・区間推定](../experimental/three-questions-choice/wording-atlas/local-patterns/results/exact-changes.csv) · [まれな選択・語句も含む分析](../experimental/three-questions-choice/wording-atlas/local-patterns/report.ja.md)
