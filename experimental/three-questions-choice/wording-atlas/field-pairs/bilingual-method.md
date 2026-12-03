# Which choices occur in all four replies?

For each requested Field pair, link its four original observations at the same requested seed and numbered-menu order: both Fields in Japanese and both in English. The initial bilingual sweep contains 288 complete four-response blocks per comparison. The four replies were generated separately for their assigned task language. A shared seed identifies coordinates for comparison. It does not make the outputs translations of one another. The English menu is one fixed rendering of the Japanese alternatives.

The support table gives the number of coordinates where the two Fields selected the same canonical option within each language, and where all four answers agreed. A four-way match requires identical selected menu position as well. Rows for the individual options and for the pooled set overlap by design. The full choice table includes all 81 possible Japanese-left, Japanese-right, English-left, English-right choice patterns, including empty cells. [Shared choices](results/bilingual-support.csv) · [All choice patterns](results/bilingual-choices.csv)

The word-family table counts marker hits in this strictly matched subset. Its nine direction columns partition each cell by the paired gain, loss or equality of the indicator in each language. An equal marker can be present on both sides or absent on both sides. The exploratory language-specific dictionaries, seed/order conditioning and limited common support all affect interpretation. Read each language's left-to-right counts on their own scale. Where a canonical option has zero common observations, all its counts are zero and its rate is undefined. [Family counts on exactly matched choices](results/bilingual-families.csv) · [Inherited dictionaries](../family-method.md)

We retain one complete example per nonempty Field-pair and shared-choice cell, selected by the smallest SHA-256 of `four-way|left_field|right_field|choice|seed|order`. The four reasons, assigned language, policy and raw IDs are saved together. A sample from a rare cell illustrates possible wording only. [Four-way examples](results/bilingual-examples.json)

Replay locally with `python3 -I -S bilingual.py`.
