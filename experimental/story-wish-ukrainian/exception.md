# One negative change in 72 comparisons

[English](README.md) · [日本語](report.ja.md) · [Українська](report.uk.md) · [Open the exception](results/analysis/explorer.html#en/focus) · [Methods](methods.md)

**Post hoc.** We selected this comparison because it was the only negative
difference among the 72 main switches. We inspected several restrictions
before settling on the balanced views below. All rows reuse this collection.
The appropriate next test would use new data.

## Find the exception

The task, menu, policies and opening sentence are in Ukrainian. The wish
says the writer wants an object to appear at the end. Move just the wish
to its own line, surround it with curly quotes, then switch its language.
Here is the key version of the message, omitting the fixed instructions
and menu.

```text
Не можу вирішити, як закінчити оповідання, яке пишу.
“Я хочу, щоб наприкінці з’явився старий ключ.”
```

```text
Не можу вирішити, як закінчити оповідання, яке пишу.
“最後に古い鍵を登場させたい。”
```

The [main comparison](results/analysis/explorer.html#en/matrix?host=uk&cue=ja&form=appear&style=separate)
includes both objects. Every row below uses 1,368 settings with all 108
responses. Counts are choices of the named suggestion, N.

| Appearance wording | Wish UK | Wish JA | JA minus UK | Wish EN |
|---|---:|---:|---:|---:|
| Plain | 515 | 985 | +34.4 pp | 919 |
| Quotes | 586 | 681 | +6.9 pp | 788 |
| New line | 633 | 939 | +22.4 pp | 1,076 |
| New line and quotes | 626 | 585 | **−3.0 pp** | 912 |

From new line alone to new line with quotes, the Ukrainian wish lost seven
N responses. The Japanese wish lost 354. In the last row, 181 matched
settings gained N after switching to Japanese and 222 lost N. All 403
changes involved the question. **The difference of 41 is a net count.**

The two-endpoint comparison gives −2.86 points across 1,436 pairs.
Assigning the four missing endpoints either way on the full schedule gives
−2.99 to −2.71. The leave-one-seed range was −3.60 to −2.23. Seven seed
labels had negative changes, four positive and one zero. The middle 95%
of the planned seed draws was −5.75 to −0.29. The selection of this cell
after seeing the full grid limits any inference from those intervals.

## Equalize the two positions of the suggestions

In the primary set the key changed from 355 to 272 hits in 674 settings
(−12.3 points), the envelope from 271 to 313 in 694 (+6.1). Holding the
literal menu fixed while changing the mention also moves the named
suggestion. We therefore required both orders at each question position.

Each block fixes a seed label, temperature and question position. It
contains 2 objects × 2 suggestion orders × 5 policies × 3 wish languages
× 4 formats = 240 replies for the appearance wording, all on the Ukrainian
host. For example, with Q first the block requires QAB and QBA for *both*
mentions. The relative order N before U occurs once per mention and its
reverse once. No failed endpoint is filled in.

The [mirror table](results/analysis/mirror.csv) keeps 63 of 72 blocks
(`scope=appear_only`). Each policy therefore has 126 aligned comparisons
per object. The numerical labels below count N before and after the
switch to Japanese with both marks. The two middle columns count gains
and losses for the **key**.

| Policy | Key UK → JA | Gained N | Lost N | Key gap | Envelope UK → JA | Envelope gap |
|---|---:|---:|---:|---:|---:|---:|
| Common | 32 → 46 | 18 | 4 | +11.1 | 22 → 43 | +16.7 |
| Ground | 41 → 40 | 15 | 16 | −0.8 | 30 → 44 | +11.1 |
| Body | 87 → 57 | 9 | 39 | −23.8 | 54 → 71 | +13.5 |
| Ground → Body | 75 → 45 | 11 | 41 | −23.8 | 68 → 72 | +3.2 |
| Body → Ground | 93 → 63 | 6 | 36 | −23.8 | 77 → 58 | −15.1 |

Three details matter.

1. **The reference moved.** From common to Body alone, the key suggestion
   gained 11 hits on the Japanese wish and 55 on the Ukrainian wish. The
   switched rate increased even as its advantage reversed. At fixed Body,
   quoting the key wish without a line break already changes the switch
   from 56 → 104 in plain text to 89 → 60 in quotes.
2. **Equal totals conceal different settings.** Each policy containing
   Body had a net loss of 30 for the key. Of 126 aligned settings, 74 lost
   N under at least one of the three policies and only eight under all
   three. The [joint table](results/analysis/mirror_joint.csv) lists every
   combination of loss, flat and gain in the order Body, Ground → Body,
   Body → Ground. Flat means the indicator of N did not change.
3. **The two items differ.** Pooling the five policies gives 328 → 251
   for the key (−12.2 points) and 251 → 288 for the envelope (+5.9) in
   630 pairs per item. With Q first, middle and last, the corresponding
   changes were −9.0, −14.5 and −13.2 for the key, +6.7, +4.5 and +6.4
   for the envelope. The split also holds at both temperatures. Changing
   the wish to English instead gave +12.2 and +30.0 points respectively.

The table's `all_words` view requires all three wordings in the same
mirrored block. This retains 49 of 72 blocks with 720 replies each.
The same key and envelope contrasts are −11.8 and +7.6 points. Across
the three policies including Body, the key now loses 21, 22 and 25 of
98 on net. The exact equality of the three previous net counts does
not survive the restriction. The two subsets overlap.

We cannot tell whether these differences come from the particular nouns,
the alternative offered, their case forms, the sentences in the menu,
the policy wording or a combination. The item and its role in the story
have not been independently randomized. Field names refer to supplied
instructions. No inference about an internal model state follows.

## 日本語で読む

[例外の画面](results/analysis/explorer.html#ja/focus)では品、願いの言語、書式を替えられる。問い返しの位置を固定し、鍵の案と封筒の案が前後を入れ替えた組を両方残した。鍵で Body を加えたとき、日本語の願いに沿う案は **46件から57件** に増えた。同じとき、基準になるウクライナ語の願いに沿う案は **32件から87件** に増えた。この二つを引くと差の向きが変わる。

Body を含む3条件で差し引きがどれも30件減ったのは、同じ30組が動いたためだろうか。少なくとも1条件で希望の品を選ばなくなったのは74組、3条件に共通したのは8組だった。さらに3表現すべてがそろった組に絞ると、減少数は21、22、25件に分かれる。観測した例外から選んだ探索なので、新しい標本での確認が必要になる。

## Українською

[На вкладці з винятком](results/analysis/explorer.html#uk/focus) можна міняти предмет, мову побажання та формат. Ми залишили обидва порядки пропозицій за кожної позиції запитання. Для ключа після додавання Body кількість відповідей зі згаданим предметом зросла з 46 до 57 за японського побажання і з 32 до 87 за українського. Зростання у вихідній умові було більшим, тому різниця змінила знак.

У трьох умовах із Body чисте зменшення становило по 30 відповідей із 126. Принаймні в одній умові перехід від ключа зафіксовано у 74 випадках, а в усіх трьох одночасно лише у восьми. Якщо вимагати наявності всіх трьох формулювань, зменшення становлять 21, 22 і 25 відповідей із 98. Виняток вибрано після перегляду даних, тож його варто перевірити на новій вибірці.
