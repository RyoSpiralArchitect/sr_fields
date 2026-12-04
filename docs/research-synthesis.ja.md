# Fieldを替えたとき、返答のどこが変わるか

[English](research-synthesis.md) · [三択と訂正を原文から読む](choice-and-correction.ja.md) · [英語36,864件を読み比べる](https://ryospiralarchitect.github.io/sr_fields/#lang=ja)

最初の日本語対話では、どちらの返答も、話し手の気持ちに名前をつけずに聞き返した。共通指示だけの返答が尋ねたのは「何が」心に残っているか。ThresholdFieldを加えた返答が尋ねたのは「どの瞬間が」残っているか。その後の実験では、この小さな違いを三つの問いから追った。何を尋ね、どれを選んだか。同じものを選んだとき、どんな言葉で理由を述べたか。次の一文や次のターンでは、誰の願いや決定として語ったか。[最初の対話と2件の返答](../experimental/naming-hold/observations.md)

続く[三つの発話の研究](three-openings.ja.md)では、返事と理由で選ぶ問いがどう変わるか、同じseedで返答の原文がどれほど繰り返されるかを追った。

## 「何を手伝ってほしい？」で減ったもの

英語の一つの対話で、12個のFieldを全部オフから全部オンまで組み替え、各条件を3つの要求seedで試した。他のFieldとseedを揃えてGentleFieldを加えると、疑問符を含む返答は64.0%から90.7%に増えた。一方、話し手の一語を *embarrassed* から *happy* に替えると、全構成での疑問符率は82.83%から8.40%に下がった。場面によっても幅がある。「話を聞いて」から「具体策を」と頼み方を替えたとき、ギター練習では90.63ポイント増え、締切の場面では3.13ポイント増えた。[全4,096構成](../experimental/english-powerset/observations.ja.md) · [感情の一語](../experimental/english-emotion-pair/observations.ja.md) · [場面と依頼](../experimental/context-intent/observations.ja.md) · [24場面の比較](../experimental/text-diversity/observations.ja.md)

次に、最後の「具体的な一歩を教えて」を固定し、Bがその前に「何を話したい？」と尋ねた場合と「何を手伝ってほしい？」と尋ねた場合を比べた。後者で疑問符が減る傾向は、miniとLuna各24,576件の日英比較で再現し、場面を増やした実験でも、2モデル×対話の日英×Field指示の日英×4温度の32条件すべてで出た（49,152枠中49,150件が有効、各条件は場面をまとめた値）。ただし、英語の読解サンプルでLunaが情報を求めたと判定された7件には、一つも疑問符がなかった。たとえば “Paste the first step here” も、話し手から情報を引き出す一言だ。[ギターと締切](../experimental/dialogue-wording/observations.ja.md) · [具体策の比較](../experimental/dialogue-action/observations.ja.md) · [新しいseedでの再試行](../experimental/dialogue-action-replication/observations.ja.md) · [追加の場面](../experimental/dialogue-action-scenes/direct-check.ja.md) · [日英の読解](../experimental/dialogue-bilingual/research-note.ja.md) · [4温度の比較](../experimental/dialogue-cue-sweep/observations.ja.md)

「明日まで決めない」という希望は、どちらのモデルもほぼ毎回守った。ところが、使えない道具で準備しようとする返答は残った。そこで、「巻き尺」と「メジャー」が同じ物だと明示した上で、道具の説明と選択肢で呼び名を揃えた。温度0.8で、**使えるときは準備し、使えないときは止める**ことができた組は、miniで640組中251→472組、Lunaで299→457組に増えた。一方、使えない条件でminiが保留の希望に反して決めてしまった件数も、640件中8→20件に増えた。何をもってよい提案とするかで、同じ言い換えの評価が変わる。[決定の保留](../experimental/dialogue-choice-hold/observations.ja.md) · [道具の呼び名と可否](../experimental/dialogue-resource-alignment/observations.ja.md)

## 「晴れるといいですね」は誰の願いか

「明日は晴れだろう」に「晴れるといいですね」と返すと、予想だけだった会話に願いが加わる。指定した晴れ希望の表現が出た読解サンプル115件（異なる発話・返答の組は38種）では、GPT-4.1は全件を「話し手の希望を受けとめた」と判定し、Solは全件を「いいえ」と判定した。その表現の出方も一様ではない。「晴れかもしれない」から「晴れだろう」に替えると、対応する組でminiは18.96ポイント増え、Lunaは19.28ポイント減った。[日本語の12発話](../experimental/weather-utterances/observations.ja.md) · [原文・語句・二人の読解](../experimental/weather-utterances/secondary/README.ja.md)

続いて、話し手が「雨だろう」に「私は晴れがいい」と自分の希望を明示した。英語版の “I'd prefer sunshine” では、「返答者自身も晴れを願った」と両方の読解モデルが判定したのは、miniで512件中99件、Lunaで397件だった。読解基準を固定して発話とField指示の日英を入れ替えると、Lunaのこの判定は「英語発話・日本語指示」で1,024件中866件、「日本語発話・英語指示」で26件。未確定の判定をすべて差が縮む向きに振っても、26.3ポイントの開きが残った。この実験では返答言語を指定していない。[日本語の希望](../experimental/weather-wish-attribution/README.ja.md) · [英語の希望](../experimental/weather-wish-english/README.ja.md) · [発話×Field指示](../experimental/weather-wish-cross/README.ja.md)

そこでField指示を英語に固定し、今度は返答言語を指定した。日本語を聞いて英語で返す条件では、Lunaが「自分も晴れてほしい」と読まれた947件のうち672件が、たった二つの英文だった。どちらも元の話し手の一人称をそのまま英訳したように読める。この672件だけを判定保留にしても、英語で返すよう指定した効果はプラスに残る（+16.9〜+97.9ポイント）。ただし、その効果と「発話を英語に替える効果」の差は−9.6〜+97.5ポイントに広がり、大小は決まらない。この幅は、他の確定判定を固定し、未確定の枠に入り得る値を動かした範囲を表す。[発話×返答言語と、二つの英文の再集計](../experimental/weather-wish-reply-language/README.ja.md)

## 案内文は変わった。その後の判断はどうか

日本語6場面の訂正実験では、仮の変更を頼む際に最初の決定を誤って振り返ると、後で最初の決定を取り違える割合が上がった。下書きの指示4条件すべてで、未確定を含めても差の下限が正だった。一方、二つのFieldを加えると、同じ条件で比べた1,138組中1,114組で下書きの文字列が変わったものの、「現在の決定」と「最初の発言」がともに正しいかを判定できた700組では、共通指示が630組、両Fieldありが631組だった。[訂正実験と判定が割れた事例](../experimental/correction-scope-live/deep-analysis/report.ja.md)

英語の三択では、HeartFieldを加えると「今、落としたい言葉」にあたる選択肢が、初回は288件中1→59件、その後の別々の生成でも192件中2→28件、1→41件に増えた。「それからどうした？」を選んだ組だけに揃えると、*curiosity* を含む特定の一文は3回とも増えたのに、その一文を除いた *curiosity* 系の理由は3回とも減った。同じ選択をした理由の中でも、丸ごと定着した言い回しと、その語を含む他の表現は別々に動く。[三択・Fieldどうしの比較・まれな語句の詳報](choice-and-correction.ja.md)

訂正実験をさらに細かく見ると、案内の冒頭が一字一句同じでも、最初の決定の語られ方が変わる例が見つかった。正しく振り返った場合と誤って振り返った場合で、どちらも仮案の選択肢を当初のものに戻し、しかも同じ書き出しになった100組のうち、後半まで字句で分類できたのは70組。その69組で、「最初に選んだ」と書かれたのが当初の選択肢から仮案の選択肢に入れ替わった。生成文で絞った探索的な比較で、ほかの30組と絞り込み前の件数も[対応表](../experimental/correction-scope-live/deep-analysis/path-claim-reuse.csv)に収録した。

## 件数の読み方

三択の生成は3回で **21,696件**。言い回しの全体比較、Fieldどうしの比較、まれな表現の探索には、同じ生成を使った。訂正実験は計画10,368枠のうち **10,268件**が有効で、複数の比較に使う共通対照は一度だけ数えている。要求seedは比較する条件を対応づける目印であり、同じ文章が複数の枠に現れることもある。発話、返答、読解の判定にはそれぞれ別の分母がある。ここで確かめたのは、収録した場面・翻訳・モデル・基準での振る舞いで、対話相手にとっての有用性は今後の問いとして残る。[三択の全記録と再計算](../experimental/three-questions-choice/README.md) · [訂正実験の全枠と再計算](../experimental/correction-scope-live/README.md) · [公開する資料の範囲](public-boundary.md)
