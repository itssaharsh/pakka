# Pakka: which of Patram's numbers can you use without checking?

BharatGen Patram 1.5 hackathon, Track 3, "Zero silent errors". Code, saved answers and the full test plan: [README.md](README.md), [EVALUATION.md](EVALUATION.md).

## Problem

Someone with diabetes or kidney disease eats by the numbers on the back of a packet. If a reader turns 31 g into 8 g, nothing looks wrong, so nobody checks.

This happens. An Indian packet in our test prints 31.63 g of fat and 10.64 g of saturated fat per 100 g. Patram 1.5 alone answers 8.02 g of fat and 31.63 g of saturated fat, and gives the second number a probability of 99.9%. The rows slipped by one. A high probability does not protect you from that.

Pakka gives every number one of three answers: **accept** it, **send it to a person** and say why, or **abstain**, because it is not printed or cannot be read. On this packet it sends both numbers to a person: "saturated fat is more than all fat".

## Approach

Patram does all the reading. Plain code does the deciding. Nothing in Patram was changed.

1. **Ask twice, differently.** The second question asks for the same table from the last row to the first, with the columns swapped.
2. **Let the packet check itself.** Energy must follow from fat, carbohydrate and protein. kJ must match kcal. A part cannot be more than its whole. The two columns must keep one ratio.
3. **Look again, closer.** If the sums fail or the two readings differ, that part of the photo is cut out, enlarged and read again.
4. **Ask what each column is for.** Patram copies the column headings. Numbers under "per 100 g" may not land under "per serving".
5. **One accept line.** These signs and Patram's token probability give one trust score. Its weights were learned on 475 packets. The line was set on 350 others, so that at most 1% of accepted answers would be wrong, and committed before any final page was read.

## Results of version 1, final pages read once

| Final set | Patram alone, wrong | Pakka, wrong among accepted (95% range) | Printed values accepted | Sent to a person |
|---|---|---|---|---|
| Held-out packets, 158 | 11.1% | **2.2%** (0.5 to 4.8) | 78.7% | 33.7% |
| Public benchmark, test half, 43 | 9.0% | 0 of 392 | 87.1% | 27.9% |
| Indian packets, 106 | 33.0% | **11.7%** (6.3 to 17.8) | 66.2% | 45.7% |
| Our damaged copies, 256 | 24.7% | 2.5% (1.4 to 3.8) | 65.0% | 54.0% |
| Shop receipts, 100, nothing learned again | 15.0% | 2.7% (1.1 to 4.7) | 74.1% | 38.7% |

"Sent to a person" is the share of all answers, correct blanks not counted. If token probability alone accepts as many held-out values as Pakka, 9.6% of its answers are wrong, against 2.2%.

![Wrong answers against answers accepted, held-out packets](results/heldout.png)

## Where it fails

- **We promised 1% and missed it.** 2.2% of the accepted answers on held-out packets are wrong. 14 of the 29 errors are on one bag of rice whose table never says what amount the numbers are for. Pakka accepted them as "per serving". It should have asked.
- **Our first test failed.** On 238 pages the first design accepted 82.8% with 4.2% wrong (Patram alone: 12.0%). Patram had put a column of daily amounts, or the per 100 g column, under "per serving". Those numbers still pass every sum. We learned that sums cannot tell you which column you are in, added the question about headings, and tested again on 350 new packets. The final pages stayed closed until that test passed.
- **Do not trust version 1 on Indian packets.** 11.7% of what it accepts there is wrong. 43 of the 74 errors are on 7 packets where Patram returned an empty table and Pakka said "not printed".
- **Some misreadings fool every check.** "6,9 g" came back as 6.99 in every way of asking. When both readings make the same slip and no sum covers the row, Pakka accepts it.
- **Damage costs accepted answers.** On blurred pages only 24.7% of the values are accepted. On pages cut off at the edge, 9.0% of the accepted answers are wrong. Instructions hidden in the page did little: 1.1% wrong, against 0.7% on the clean copies.
- **It is slower.** Three to six questions a page instead of one: about 6 to 8 seconds on one NVIDIA A10G.

## Version 2: two rules for the two faults

An empty table is no longer believed when the headings question found numbers. A column goes to a person when no heading says what amount it is for. Plan, code, accept line and right answers were committed before Patram read the new packets, once.

| New packets | Patram alone, wrong | Version 1, wrong among accepted | Version 2, wrong among accepted (95% range) | Printed values accepted, 1 and 2 | Sent to a person, 1 and 2 |
|---|---|---|---|---|---|
| Indian, 129 | 39.8% | 14.5% | **3.3%** (0.6 to 7.6) | 62.7%, 51.9% | 55.7%, 70.8% |
| Others, 108 | 10.4% | 2.0% | **0.7%** (0.0 to 1.7) | 80.7%, 68.5% | 33.0%, 46.5% |

Indian packets still miss the 1%, and on 47 of the 129 nothing is accepted at all. The rules do more than make Pakka stricter: version 1, held to the same 51.9%, would still be wrong in 13.4%. On the other packets most of the gain is strictness (1.1% against 0.7%). 9 of the 18 Indian errors are zeros on one drink, which Patram also wrote into a column that is not printed. The version 1 results above stay as they are.

## How the right answers were made

AI agents (Claude) read the photos, blind to Patram's answers, and settled doubtful values on enlarged photos. After the final run, other AI agents looked again at all 1,129 values where the label and a reading differed and at 200 where they agreed. They gave the label's answer on 1,099 and 199 of these. After those changes, held-out errors are 1.2% (0.3 to 2.2); we quote the number from before. On the version 2 packets they agreed on 762 of 765, and no result changed. **No person has checked these labels.** Photos come from Open Food Facts and its public benchmark, receipts from CORD. All are public. No final page was used to learn or choose anything before version 1 was tested on it.

## Next steps

Have a person check a sample of the labels. Teach the code Indian layouts, where "per serve" and "% RDA" stand side by side. Read Hindi and other Indian scripts on the packet. Try the same four checks on other documents that carry their own sums, such as bills and statements.
