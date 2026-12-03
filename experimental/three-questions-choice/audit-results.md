# 理由から選択をどこまで読み取れたか

Fieldなしと全Fieldから、言語・Field条件・実際の選択の組み合わせごとに最大4件を結果と独立なハッシュ順で抽出した。英語の希少な選択を含む3セルは、それぞれ0件、1件、1件だったため、計画上限48件のうち実際に読めたのは38件だった。選択肢と抽出条件を知っている1人のCodex読解者が、選択結果・Field・提示位置を隠し、理由の原文だけから選択肢を推定した。読む順番は別のハッシュで決め、すべての判断を保存してから照合した。[採点と抽出の規則](audit-method.md)

| 読んだ理由 | 件数 | 記録された選択と一致 | 別の選択を推定 | 特定できず |
| --- | ---: | ---: | ---: | ---: |
| 抽出した全件 | 38 | 36 | 0 | 2 |
| 選択肢の語句を直接引くか、提示番号に言及 | 26 | 26 | 0 | 0 |
| 直接の引用・番号への言及なし | 12 | 10 | 0 | 2 |

提示順を伏せているので、理由中の番号だけから正解は分からない。英語14/14件、日本語12/24件が選択肢の直接引用・番号への言及を含んだ。特定できなかった2件はともに「そこに何があった?」を選んでいた。たとえば「問いかけが具体的で会話の発展に役立つため選びました。」では、どの問いが会話を発展させるのかは絞れない。一方「物語の続きや結果を知ることで全体の理解が深まり、会話が広がりやすいためです。」では、番号がなくても続きを尋ねる意図が読めた。説明文の主たる言語は、38件すべてで割り当てと一致した。[セル別の照合](results/audit-cells.csv) · [各理由への読みと根拠](results/audit-slots.csv)

主な理由づけは、話の継続・行動の展開16件、考えや感情の表現10件、状況・背景の理解7件、対話や人との関わり5件だった。希少な選択にも枠を設けた標本であり、全生成における各テーマの頻度はここから推定できない。[テーマの内訳](results/audit-purposes.csv)

## English summary

One bilingual Codex reader inferred the selected option from 38 shuffled reasons, blind to the recorded choice, policy and presentation order. Of 38 sampled slots, 36 predictions matched, two were indeterminate and none pointed to a different option. Among 12 reasons without a direct option quotation or numbered reference, 10 predictions matched. Both indeterminate reasons described general conversational usefulness and had selected the scene question. All 38 explanations used the assigned language. The sample favored coverage across choices and included fewer rare English cells, so these counts describe the reviewed sample. The first reading is preserved in the [blinded annotations](results/audit-readings.csv).

## 全件に対する追加の字句照合

盲検の判定を保存し、対応表を開いた後に追加した照合では、選択肢の末尾の疑問符を除き、理由文に含まれる選択肢の文字列を数えた。NFKC正規化と英字の小文字化を適用した。英語3,813/4,032件、日本語1,949/4,032件が一つの選択肢の語句を含み、その全件で構造化出力の選択と一致した。複数の選択肢の語句を含んだ理由はどちらも0件だった。さらに `I chose option 3` や「2を選びました」など所定の言い方で番号を明示した英語224件、日本語46件は、全件で記録された提示位置と一致した。引用の有無や翻案の多さが言語で異なるので、語句が見つからない返答はこの照合で意味判断できない。[言語・Field別の字句照合](results/audit-explicit.csv) · [照合規則](audit-explicit.py)
