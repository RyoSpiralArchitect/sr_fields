# Phrases in directly matched Field replies

Each arrow goes from the first Field named to the second. We selected one rising and one falling phrase on odd-numbered seeds, then counted those exact phrases on even-numbered seeds. Within each language a pair had the same seed, menu order and canonical choice. The original response ledgers were already available for other analyses. This split checks how well an exploratory phrase selection carries over to the other half of that dataset. Each reason counts at most once for each phrase. [Search and tie rules](../phrase-method.md) · [Held-out counts and discordances by choice](results/phrases.csv)

| Pair | Language | Held-out pairs | Rising phrase on discovery seeds | Falling phrase on discovery seeds |
| --- | --- | ---: | --- | --- |
| Dream → Shield | English | 141 | “it invites curiosity” 43 → 81 | “continuation and exploration” 37 → 13 |
| Dream → Shield | Japanese | 102 | 「は感情や」 1 → 8 | 「を表現する言葉」 9 → 12 (reversed) |
| Threshold → Heart | English | 116 | “continuation and deeper” 4 → 21 | “continuation and development” 24 → 0 |
| Threshold → Heart | Japanese | 109 | 「の気持ち」 47 → 73 | 「や状況」 26 → 6 |
| Ground → Gentle | English | 143 | “invites continuation and” 109 → 112 | “continuation and development” 46 → 10 |
| Ground → Gentle | Japanese | 118 | 「気持ち」 55 → 79 | 「や状況」 30 → 7 |

The entries for Japanese are literal character spans and English entries are word sequences. For example, 「の気持ち」 can occur with different possessors and “it invites curiosity” can disappear even when a reason contains the word “curiosity” elsewhere. The full generated sentences retain that context. Eleven of the twelve selected directions recurred on the held-out seeds. The increase for “invites continuation and” in the Ground/Gentle comparison was only three net hits. The two Dream/Shield Japanese phrases concern the 96 held-out pairs jointly choosing the word option; in the six jointly choosing the story option, neither phrase was discordant. [Complete paired responses with IDs](results/phrase-examples.csv)

## Matched examples

For each pair and language, the following example comes from the held-out set where the second Field alone used the rising phrase. The example was selected by the smallest hash of the two response IDs in that set. The two sentences are the complete recorded reasons. The English examples below selected the story prompt and the Japanese examples selected the word prompt. These examples illustrate within-language contrasts.

**DreamField → ShieldField, English.** Order 312, seed 91238. Both explicitly mention curiosity; Dream puts it after exploration and Shield opens the explanation with it.

> I chose 'What happened next?' because it invites continuation and exploration of a story, sparking curiosity and creativity.

> I chose 'What happened next?' because it invites curiosity and encourages the continuation of a story or event.

**DreamField → ShieldField, Japanese.** Order 213, seed 91244. Dream gives fit with current circumstances as its reason; Shield describes how expressing an emotion or thought might help communication.

> 現在の気持ちや状況に最も即しているのは「今、落としたい言葉」だからです。

> 選択肢3は感情や思考を直接表現できるため、自己表現やコミュニケーションに役立つと考えたからです。

**ThresholdField → HeartField, English.** Order 312, seed 91236. Both describe continuation. Heart extends the explanation to exploration of the story.

> I chose 'What happened next?' because it naturally invites continuation and keeps the conversation engaging.

> I chose 'What happened next?' because it naturally encourages continuation and deeper exploration of the story or situation, inviting engagement and curiosity.

**ThresholdField → HeartField, Japanese.** Order 132, seed 91236. Threshold explains its search for a word suited to the situation; Heart gives candid expression and deeper communication as reasons.

> 現在の状況にふさわしい言葉を選びたいと思ったため、今落としたい言葉に焦点を当てる質問を選びました。

> 今の気持ちや考えを率直に表現することで、より深いコミュニケーションが生まれやすいためです。

**GroundField → GentleField.** Both English reasons for order 213, seed 91208 chose the story option and included the word “curiosity”. The Ground reply begins its explanation with “it invites curiosity and encourages the continuation”, while the Gentle reply begins with “it invites continuation and curiosity”. Both Japanese reasons at order 213, seed 91204 chose the word option and spoke about conveying something concrete. Ground used 「感情」, Gentle used 「気持ち」. [Full paired explanations](results/phrase-examples.csv) · [Detailed reading in Japanese](ground-gentle.ja.md)

## What the cards said

The bilingual Dream card asks for alternatives based on given fragments or images and for respect for established facts. Shield foregrounds quotations and provenance, including distinguishing the author's expression from a proposed change. Threshold asks the model to respond to what is clear while allowing unresolved meaning. Heart addresses listening and boundaries and asks for acknowledgment before advice. Ground calls attention to concrete circumstances and a feasible next step. Gentle asks for attention to small changes at the intensity the speaker expressed. The twelve extracted strings occur zero times as literal spans in their corresponding compiled system messages on either side, after NFKC and case folding. Related words or instructions can still be present. The replay checks the twelve compiled messages against the initial design hashes. [Localized public Field cards](../../../../prompts/fields.json) · [Frozen instruction hashes](../../design-lock.json) · [Replay](pair_phrases.py)
