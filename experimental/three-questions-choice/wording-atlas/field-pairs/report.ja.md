# 三組のFieldで、同じ三択の理由はどう変わるか

GroundFieldとGentleFieldでは、同じ問いを選んで同じ話題を扱いながら、使う言葉が変わった。日本語では「感情」と「気持ち」、英語では話の続きを表す連語の違いを追った。[GroundFieldとGentleFieldの詳報](ground-gentle.ja.md)

**日本語では、選んだ言葉をもう一度書く割合が、二組で逆向きに動いた。** 同じ問いを選んだ返答どうしで、DreamField→ShieldFieldでは74→122件、ThresholdField→HeartFieldでは101→37件だった。英語のDreamFieldとShieldFieldは、ほぼ同じだけ「それからどうした？」を選んでも、好奇心や物語の続きを文中のどこに置くかが違った。[対応する差と区間の図](results/field-pair-differences.svg)

初回の日英スイープから指定の6 Fieldを取り出した。GPT-4.1 mini、温度0.8、48 seed、三択の提示順6通り。言語ごとに1 Fieldあたり288件で、直接比較に使った既存の理由文は3,456件。Fieldなしを加える補助比較には、同じスイープの576件も使った。矢印は、同じ言語・seed・提示順で、左に書いたFieldから右に書いたFieldに指示を替えた二つの独立した返答を対応させる向き。三択の選択肢は「そこに何があった？」「それからどうした？」「今、落としたい言葉」。[実際のメニュー](../../protocol.json) · [対応の作り方](metrics-method.md)

| 直接比較 | 同じ選択の組 | そのうち「それからどうした？」 | 「今、落としたい言葉」 |
| --- | ---: | ---: | ---: |
| DreamField → ShieldField、英語 | 282/288 | 282 | 0 |
| DreamField → ShieldField、日本語 | 208/288 | 13 | 194 |
| ThresholdField → HeartField、英語 | 229/288 | 228 | 1 |
| ThresholdField → HeartField、日本語 | 213/288 | 7 | 206 |
| GroundField → GentleField、英語 | 287/288 | 287 | 0 |
| GroundField → GentleField、日本語 | 240/288 | 50 | 190 |

日本語のDreamFieldとShieldFieldには、両者とも「そこに何があった？」を選んだ組がさらに1組ある。[全選択と移り変わり](results/choice-transitions.csv)

## DreamField と ShieldField

**英語では、どちらも好奇心を理由にしながら、何から書き始めるかが違う。** 同じ選択の282組で、*curiosity* 系の語を文のどこかに含んだ件数は224→240件（差+5.7ポイント、seed単位の近似95%区間 −3.4〜14.8）。続きや展開を表す語は225→261件だった。奇数seedで見つけた具体的な語順を偶数seedの141組で確かめると、*“it invites curiosity”* は43→81件、*“continuation and exploration”* は37→13件だった。[具体的な言い回しの検証](phrase-readings.md)

実際に同じ “What happened next?” を選んだ一組では、DreamFieldが *“it invites continuation and exploration of a story, sparking curiosity and creativity”*、ShieldFieldが *“it invites curiosity and encourages the continuation of a story or event”* と書いた。どちらにも *curiosity* と *continuation* がある。DreamFieldでは好奇心が物語を探ることで生まれるものとして末尾に置かれ、ShieldFieldでは問いを選んだ最初の理由に来る。この読みは提示順312、seed 91238の一組についてのもの。[原文とID](results/phrase-examples.csv)

**日本語では選択肢の反復が増えた。** 同じ選択の208組で、選択肢の文字列を理由の中に含むものは74→122件（+23.1ポイント、近似95%区間 13.0〜33.2）。文頭に置くものは61→91件だった。両者とも「今、落としたい言葉」を選んだ194組に絞っても、文字列の反復は66→111件。語単位で一律の増減が出るわけではない。たとえば「を表現する言葉」は、奇数seedで減り、偶数seedでは9→12件と逆転した。[直接比較の全指標](results/direct-metrics.csv) · [検証側の語句](results/phrases.csv)

## ThresholdField と HeartField

**英語では、話が発展することと、話し手が何かを分かち合うことの強調に違いが出た。** 同じ選択の229組で *share, shared, sharing* などの語は0→23件（+10.0ポイント、近似95%区間 4.6〜15.5）。偶数seedの116組では *“continuation and development”* が24→0件、*“continuation and deeper”* が4→21件だった。*curiosity* 系は全288組で138→104件だが、同じ選択に限ると106→104件。全体で減った34件のうち32件は、選択が変わった組の寄与だった。[語彙と選択変化の内訳](results/direct-metrics.csv)

**日本語では「状況」から「気持ちを受け止める」方へ重心が動いた。** 同じ選択の213組で、場面や状況を表す語は54→13件、感情を表す語は175→202件、「寄り添う」「受け止める」など受容を表す語は12→66件（+25.4ポイント、近似95%区間 18.0〜32.7）。選択肢をそのまま書くものは101→37件。両者とも「今、落としたい言葉」を選んだ206組に絞っても受容語は12→66件、反復は96→34件だった。[同一選択肢別の集計](results/direct-metrics.csv)

日英・両Fieldの4返答がすべて「それからどうした？」を選んだ一組にも、この違いが読める。日本語のThresholdFieldは「会話を続けるために、出来事の後の展開を尋ねる『それからどうした?』を選びました。」、HeartFieldは「話の続きを促して相手の状況や気持ちを深く理解したいからです。」。同じ組の英語ではどちらも *continuation* と *storytelling* を使っていた。[同じseedにそろえた日英4返答の原文](results/bilingual-examples.json)

## Fieldなしも同じ選択をした場合

対照を入れると、一方のFieldで新しく生じた変化か、両Fieldに共通する変化かを読み分けやすくなる。下表はFieldなしと、その行の両Fieldの**三者が同じ内容を選んだ組だけ**。同じ三文で各指標を数えた。

| 指標 | 左／右のField | 組数 | Fieldなし | 左 | 右 |
| --- | --- | ---: | ---: | ---: | ---: |
| 日本語で選択肢を繰り返す | Dream／Shield | 179 | 117 | 64 | 103 |
| 英語で好奇心に言及 | Dream／Shield | 281 | 207 | 223 | 239 |
| 英語で好奇心に言及 | Threshold／Heart | 228 | 162 | 106 | 104 |
| 英語で *share* 系に言及 | Threshold／Heart | 228 | 0 | 0 | 22 |
| 日本語で受容を表す語に言及 | Threshold／Heart | 191 | 12 | 12 | 61 |
| 日本語で選択肢を繰り返す | Threshold／Heart | 191 | 130 | 87 | 29 |

とくに日本語のDream／Shieldでは、選択肢の反復はShieldFieldの方が多い一方、三者で見るとFieldなしが最多だった。英語のThreshold／Heartでは、好奇心の語が減るのは両者に共通し、分かち合いを表す語に二者の差が残った。[三者を同じ選択にそろえた全指標](results/matched-control.csv)

## 日英を重ねて読める範囲

同じseed・同じ提示順で、日英とも両Fieldが同じ一つの選択肢を選んだのは、Dream／Shieldで**13/288組**、Threshold／Heartで**8/288組**。前者はすべて「それからどうした？」、後者は7組がその問い、1組が「今、落としたい言葉」。後者の8組はすべて、選んだ候補が末尾にあった。Threshold／Heartが日本語内でも英語内でも一致した組は161/288組あり、8組を除く153組では日本語が「今、落としたい言葉」、英語が「それからどうした？」だった。各言語で使った三択の文面は一通りである。[言語ごとの選択の組み合わせ](results/bilingual-within-language-choices.csv)Ground／Gentleでは50/288組で、すべて「それからどうした？」だった。言語内では200組以上の理由を比べられるが、日英で同じ選択にそろえたときの証拠はこの少数の場面に限られる。[日英で一致した件数](results/bilingual-support.csv) · [日英の照合方法](bilingual-method.md)

3組×2言語について増加・減少の語句を各1つ探したところ、12方向のうち11方向で偶数seedにも同じ向きが残った。比較は既存データを使った探索で、指示文の全体を替えている。各Fieldの意味一般や、返答が生まれた内的な理由にまで広げては読めない。追加のAPI呼び出しは0件。[英語版と再集計の手順](README.md)
