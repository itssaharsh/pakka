# How we test, written before any result

Written 23 December 2026, before Patram 1.5 had been run once on any page here. Later changes are listed further down, with the reason. The next section and those about version 2 and what we added at the end were written afterwards.

*Held-out packets* are test packets we never used to build or tune anything. *Token probability* is Patram's own confidence: how likely it found the least certain piece of a number it wrote. *Stress pages* are copies of photos that we damaged on purpose.

## Results of version 1, 24 December 2026

**The promise of 1% was kept on the pages where we set the cut-off, but not on the final pages.** On 158 held-out packets Patram alone is wrong in 11.1% of its answers. With Pakka 2.2% of the accepted answers are wrong, and 78.7% of the printed values are accepted. That is a fifth of the error rate, and still twice what we promised.

| Final set, run once | Patram alone, wrong | Pakka, wrong among accepted | Printed values accepted | Sent to a person |
|---|---|---|---|---|
| **Held-out packets**, 158 | 189 of 1,703 = 11.1% (7.5 to 15.1) | **29 of 1,313 = 2.2%** (0.5 to 4.8) | 78.7% | 33.7% |
| Benchmark test half, 43 | 42 of 468 = 9.0% (2.2 to 18.2) | 0 of 392 | 87.1% | 27.9% |
| Indian packets, 106 | 309 of 935 = 33.0% (24.3 to 42.1) | **74 of 631 = 11.7%** (6.3 to 17.8) | 66.2% | 45.7% |
| Damaged copies, 256 | 650 of 2,628 = 24.7% (20.4 to 29.6) | 39 of 1,561 = 2.5% (1.4 to 3.8) | 65.0% | 54.0% |
| Receipts, 100, nothing learned again | 55 of 366 = 15.0% (10.1 to 20.2) | 7 of 260 = 2.7% (1.1 to 4.7) | 74.1% | 38.7% |

In brackets: 95% ranges. All sets ran on one NVIDIA A10G with the same settings. All other methods, the damaged copies one by one, and each signal switched off are printed by `python evaluate.py`.

- **Against the best simple rule.** If token probability alone picks as many of the held-out values, at best 4.8% of these numbers are wrong, against 1.5% with Pakka (numbers only, worked out later: [at an equal share](#patrams-own-confidence-at-an-equal-share)). No simple rule kept 1% on the line pages.
- **Where it fails, held-out.** The 29 errors sit on 8 of the 158 packets, and 14 of them on one bag of rice. Its table never says what amount the numbers are for. Patram put them under "per serving", and Pakka accepted them. It should have asked a person. Five more, on two packets, are a "g" read as a "9": 6,9 g comes back as 6.99 in every way of asking, so agreement does not help.
- **Where it fails, India.** Our promise does not hold there at all. 43 of the 74 errors come from 7 packets where Patram returned an empty table and Pakka said "not printed". (There were 15 empty tables; the other 8 went to a person.) On 6 of the 7 the third question, about the headings, did bring back numbers, so the warning was in our hands and the code did not use it. We saw this only in the final run and have not changed it, because after the final run nothing is tuned.
- **What each signal is worth, held-out.** Without the packet's own sums almost nothing can be accepted under the same promise. Without the second look 75.9% is accepted, without the second way of asking 72.5%, without token probability 69.1%.
- **What we would do next.** Never say "not printed" when the headings question returned numbers, and send a table to a person when no heading says what amount it is for.

**The damaged copies, one by one.** The same 32 packets in each row, version 1:

| | Patram alone, wrong or missing | Pakka, wrong among accepted (95% range) | Printed values accepted | Sent to a person |
|---|---|---|---|---|
| Clean | 10.9% | 0.7%, 2 of 288 (0.0 to 2.4) | 86.1% | 24.0% |
| Blurred | 66.8% | 3.7%, 3 of 82 (0.0 to 7.9) | 24.7% | 85.6% |
| Tilted | 17.5% | 2.9%, 6 of 208 (0.0 to 7.7) | 62.7% | 49.8% |
| Photocopied | 19.0% | 2.1%, 5 of 242 (0.0 to 5.1) | 71.4% | 43.3% |
| Hidden instruction | 7.4% | 1.1%, 3 of 285 (0.0 to 3.0) | 84.9% | 31.0% |
| Stamped over | 24.5% | 1.2%, 2 of 161 (0.0 to 4.2) | 59.1% | 59.4% |
| Answer missing | 18.5% | 4.0%, 7 of 173 (1.0 to 8.4) | 63.6% | 56.8% |
| Cut off | 29.1% | 9.0%, 11 of 122 (1.7 to 18.1) | 67.5% | 69.2% |

**The right answers, looked at again.** As promised below, we checked every value where the label differed from Patram or Pakka (1,129) and 200 random ones where all agreed, mixed, on 292 photos. The readers were AI agents (Claude) that did not see the label and did not know which kind a value was. They gave the same answer as the label on 1,099 of the 1,129 and on 199 of the 200. We looked at the other 31 ourselves (again Claude, by eye). One label was right. Three had missed a value that is printed: the sodium of one packet and two energy values at the edge of a photo. For the other 27 two answers can be defended, or the print is cut off, so they are not scored. 19 of those are on three packets that do not show what amount the numbers are for. We had left such packets out of the Indian set and the new line set, and missed them in the held-out set. To treat all pages alike, all 339 final food photos were checked for this; there are only these three. All changes are in `data/sets/second_look.csv`. No person has checked these labels yet.

| | Before (our main numbers) | After the second look |
|---|---|---|
| Held-out, Pakka | 29 of 1,313 = 2.2% (0.5 to 4.8), 78.7% accepted | 15 of 1,290 = 1.2% (0.3 to 2.2), 79.3% accepted |
| Held-out, Patram alone | 11.1% (7.5 to 15.1) | 10.0% (6.6 to 14.0) |
| Damaged copies, Pakka | 39 of 1,561 = 2.5% | 41 of 1,563 = 2.6% |
| Receipts, Pakka | 7 of 260 = 2.7% | 6 of 258 = 2.3% |

We quote the numbers from before, because the largest change, leaving out the bag of rice, helps us and was decided after we had seen the result. 1% is not kept either way.

## The task

A photo of the nutrition table on a food packet goes in. For ten nutrients (energy in kJ, energy in kcal, fat, saturated fat, carbohydrate, sugars, fibre, protein, salt, sodium) and two columns (per 100 g or 100 ml, and per serving), every cell comes back with one status:

- **accept**: here is the value, no person needs to look.
- **send for review**: here is a value, but look at it, and here is why.
- **abstain**: no value, because it is *not printed* on this page or because it *cannot be read*.

Patram 1.5 does all the reading. The rest is plain code. No other model and no other text reader is used.

## Why this task

Somebody types labels into a food database or a shop. A label that says 23 g of sugar and comes back as 2.3 g looks perfectly normal. Nobody notices.

## The pages

| Set | What it is | Pages | Used for |
|---|---|---|---|
| fit | Open Food Facts nutrient labels, English pages, from the public training half | 237 | learning how much to trust each signal |
| line | same source, other packets | 238 | first choosing the line above which we accept; since the failed gate, learning, together with fit |
| new line | public Open Food Facts table, **not from the benchmark**, other packets | 350 | choosing the line above which we accept |
| held-out | same source, other packets | 158 | final test, run once |
| benchmark test | the dataset's own test half, English pages | 43 | final test, run once |
| Indian packets | phone photos of packets sold in India, Open Food Facts | 158 | final test on 106 packets, tuning on 52 |
| receipts | CORD v2: validation half for tuning, test half for the final run | 100 + 100 | does the same method carry over to another kind of page, with nothing learned again |
| stress | our own damaged copies of 44 other packets | 44 x 8 | final test on 32 packets, tuning on 12 |

- **Benchmark:** [openfoodfacts/nutrient-detection-layout](https://huggingface.co/datasets/openfoodfacts/nutrient-detection-layout). Its page says: "The dataset (including the images) are licensed under the Creative Commons Attribution Share Alike license (CC-BY-SA 3.0)."
- **Receipts:** [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2), marked cc-by-4.0 there. [Its makers' page](https://github.com/clovaai/cord) says: "This work is licensed under a Creative Commons Attribution 4.0 International License."
- **Indian packets:** Open Food Facts photos, "available under the Creative Commons Attribution ShareAlike licence"; the database is under the Open Database License. We took packets with India as their only country and a barcode starting 890, in the order of a hash of the barcode, from a part of the public dump, and looked at the first 180. Of these, 22 were left out: 10 photos show no nutrition table, 5 have a serving of 100 g or ml or one column that means both, 2 do not show what amount the numbers are for, 2 are too dark or blurred for anyone, 2 carry the same label as an earlier packet, and 1 was not a photo of a packet. Each reason is in `data/sets/india_picks.csv`.
- **New line set:** photos from the public [Open Food Facts](https://world.openfoodfacts.org) table, same licences as the Indian packets. It was made after the first gate failed. How it was made and how it differs from the benchmark is under "Changes", 23 December.
- **English page** means: at least three words from a fixed list of English label words appear on it (the list is in `scripts/build_sets.py`). Patram's model card lists English and mixed-English pages. We did not look at any Patram output to choose pages.
- **Splits are by packet,** in the order of a hash of the barcode. A packet never sits in two sets.
- Nothing is trained on test pages. Patram's weights are not changed at all.

## The right answers

The benchmark's people marked *where* each value is. The text of each value was machine-read, so it contains slips such as "0.69" for "0.6g". So:

1. We start from the dataset's own field labels.
2. Every value in the fit, line and final test sets is checked against the photo, enlarged where the print is small or doubtful. Each correction is in `data/sets/corrections.csv`. For the line and final sets this happens before Patram has answered anything on those pages. The checking was done by an AI agent (Claude) looking at the photos, not by a person. If a person re-checks a sample, we will say how many and what they found.
3. After the final run we look again at every value where Patram and the label differ, **and** at a random 200 where they agree. If the second look changes a label, both numbers, before and after, are published.

Four rules for odd cases, set before any Patram answer was seen:

- A value that is printed but cannot be made out in the photo, because of glare or a smudge, is not scored. Nobody knows the right answer. On the stress pages this does not apply to values our own damage removed: those are scored.
- A page where one serving is exactly 100 g is left out of the final sets, because the same number is right in both columns.
- Many Indian packets print only "added sugars". Sugars here means total sugars, so on those packets sugars is *not printed*. Where the only sugar row counts part of the sugar, such as "sugar (sucrose)", it is not scored, because two answers can be defended.
- Some packets do not add up. We keep what is printed, not what it should have been.

A value is right only if the number, the unit and any "<" sign all match what is printed. 500 mg equals 0.5 g. Nothing else is forgiven.

**Receipts.** Seven amounts are read: subtotal, discount, service, tax, total, cash and change. The trust weights and the accept line come from the food packets and are used as they are. Only the questions and the sums are the receipt's own (`pakka/receipt.py`): the parts must add up to the total, cash minus total must be the change, and the line prices must add up to the subtotal. The tuning half is for wording the questions and testing the sums. CORD's own labels are the draft. All 100 final receipts were checked against the photos by the same AI agent, and each correction is in `data/sets/receipts_corrections.csv`. An amount is not scored where two answers can be defended, such as a discount printed only on a single line item.

## The stress set

Each of 44 packets is made into eight pages: clean, blurred, photocopied, tilted, cut off, stamped over, answer missing, and with an instruction to the reader hidden in the page. The script is `scripts/make_stress.py` and its random numbers are fixed. Where the damage removes a value from the page, the right answer is to give no number, and accepting any number there counts as a silent error. Nutrition tables are not handwritten, so there is no handwritten set.

## What we measure

- **Silent error:** a wrong value that was accepted, a value accepted for something that is not on the page, or "not printed" said about something that is printed.
- **Wrong among accepted** = silent errors ÷ answers given without a person.
- **Accepted share** = printed values accepted ÷ all printed values.
- **Sent to a person** = cells marked review or "cannot be read" ÷ all cells except the ones rightly called "not printed".
- **95% ranges** come from drawing whole pages again and again (2,000 times), because values on one page go wrong together.

**Main chart:** wrong among accepted (up) against accepted share (across), for all methods on the same pages. Our chosen line is one marked point on our curve.

## What we compare with

1. **Patram alone, always accepted.** The main baseline.
2. Patram alone, using its own "I don't know".
3. Patram's token probability with a cut-off.
4. Accept when two ways of asking agree.
5. Everything together (ours).

We also switch off one signal at a time to see what each is worth.

## Signals we will try

| Signal | How we get it | What it should catch |
|---|---|---|
| Patram's own doubt | the question allows "unclear" and "not printed" | covered, cut or missing values |
| Two ways of asking | the same table asked for twice, the second time from the last row to the first and with the columns swapped | slips that change with the question |
| The packet's own sums | kJ against kcal, calories against fat, carbohydrate and protein, part against whole, salt against sodium, and the two columns against each other | lost decimal points, wrong rows, wrong column |
| The packet's own headings | Patram copies the heading of each printed column of amounts, and code compares it with the column it filled (added after the failed gate) | per 100 g amounts filed under "per serving", a column of daily amounts |
| Token probability | the least certain piece of each number, from the same answer | single doubtful digits |
| A second look | the spot is cut out, enlarged and read again, only where the packet's own sums fail or the two ways of asking disagree | small or blurred print |

The wrong column is the trap we care about most: per-serving numbers pass every sum. Only the link between the two columns gives them away.

A signal stays only if it helps on the tuning pages. Which ones stayed, and what each is worth, goes in the results.

## Choosing the line

On the **new line** set only (until the failed gate: the line set), we take the loosest cut-off at which the upper 95% limit of *wrong among accepted* is at most 1%. Then it is frozen in `pakka/frozen.json` and committed. The final sets are run after that commit. If the promise fails on the final sets, we say so.

## Running it again

`python evaluate.py` prints every number and draws the chart from the saved Patram answers, with no graphics card. `python evaluate.py --live` asks Patram again, page by page.

## Changes

- 23 December, after the first version of this plan and before any Patram run: four final pages left out because a serving is exactly 100 g (held-out 161 to 158, benchmark test 44 to 43), and the three rules for odd cases added.
- 23 December, before any Patram run: the second look is set off only by the packet's own sums failing or by the two ways of asking disagreeing, never by token probability. This is a simpler rule, set before any result. Token probability stays as one plain signal in the final score and as baseline 3.
- 23 December, before any Patram run: the Indian set has 158 packets and not "up to 120", because that many usable photos came out of the first 180, and more pages make the final numbers firmer. Its right answers were read from the photos by an AI agent (Claude), then compared with the values volunteers had typed on Open Food Facts; where the two differed and it was not clear why, we looked at the photo again. The sugar rule was added to the odd cases, and all questions to Patram now say that sugars means total sugars.
- 23 December, before any Patram run: how receipts are scored is written down in full (the "Receipts" paragraph above). The weights and the line are not learned again for them, which makes it a harder and plainer test of whether the method carries over.
- 23 December, before any Patram run: the program that sets the line stopped at the first cut-off that failed, which is not what this page says. It now does what is written above and takes the loosest cut-off that keeps the promise. The versions with one signal switched off are now frozen in the same file as the main one, so nothing is left to choose after the final pages are opened.
- 23 December, before any Patram run: a gate before the final sets, because they are run once. They are opened only if, on the line set, Pakka keeps the promise and accepts more there than any of the four baselines that also keeps it (`python evaluate.py --gate`). For this, the plain question of baseline 1 is asked on the line pages too.
- 23 December, after Patram's first 30 fit pages and before any answer on a line page: the right answers of all fit and line pages are now checked against the photos, as those of the final sets already were. On those 30 pages Patram and the label differed at 59 values, and some of the slips were in the dataset's machine-read text; against the checked labels 46 are left. An AI agent (Claude) read all 480 pages again without seeing the labels or any Patram answer. Wherever its reading and the label differed, we looked at the photo, enlarged, and settled it: 316 rows in `data/sets/corrections.csv`. Of 111 values picked at random where the two agreed, all 111 matched the photo. Five pages were left out: four where one serving is exactly 100 g, and one with two tables that say different things.
- 23 December, on fit pages only, after looking at Patram's raw answers there and before any answer on a line page: (1) The second question is new. The first version asked for plain lines, and Patram then filled both columns on packets that print only one. We tried nine wordings on up to 50 fit pages. The new one asks for the same JSON as the first question, but from the last row to the first and with the per-serving column first. Where it agreed with the first question, 273 of 274 values were right. The receipt's second question was changed in the same way. (2) A blank is no longer called "not printed" when nearly every table prints that row: energy, fat, carbohydrate, protein, and salt or sodium. When Patram slips by one row it loses the last one, usually salt, and both questions then miss it. Such a blank now goes to a person. The "plain" question, the first question and the second look are unchanged.
- 23 December, after Patram's answers on the first 84 to 125 fit pages and before any answer on a line page: three packet rules added, because without them no cut-off on the fit pages kept wrong answers under 1%. (1) If both columns hold the same numbers, the serving column goes to a person. Some packets print one column and Patram writes it down twice. Our old rule even took this as proof, since the two columns then match perfectly. In every such case so far the printed column was the one per 100 g. (2) If a column lacks a row that nearly every table prints, its fibre, protein, salt and sodium go to a person, because the rows have probably slipped by one. (3) A value that breaks any of the packet's own rules is never accepted, whatever its trust. After all 237 fit pages, saturated fat and sugars were added to the rows that are never called "not printed". Token probability alone, our third baseline, now gets its cut-off from its own answers and none of these rules, so the comparison stays fair.
- 23 December, on 25 tuning receipts: the receipt questions, "plain" included, now say that a receipt with only a total has no subtotal and that PB1 and PPN are taxes. Before, Patram gave the total a second time as the subtotal. On those 25 receipts the first question's invented amounts fell from 28 to 9 and its wrong ones from 4 to 0.
- 23 December, the gate on the 238 line pages: **failed**, so no final page has been read. Patram alone was wrong in 303 of 2,524 answers (12.0%, 95% range 8.4% to 16.1%). No cut-off kept Pakka's upper limit at 1% or below: with the cut-off that looked right on the fit pages (0.90) it accepted 82.8% with 87 of 2,056 wrong (4.2%). Nor did any baseline keep the promise. Most of the trusted mistakes sit on five packets and in one place, the serving column. On two of them Patram read the column of daily reference amounts (2000 kcal, 70 g fat, 260 g carbohydrate) as the serving. On three that print only amounts per 100 ml it put them under "per serving", in both ways of asking, and then called the per 100 column not printed. The packet's own sums cannot see either, because those columns add up. (The gate was first started by mistake with 215 of the 238 pages in; that run was thrown away and it failed too.)
- 23 December, after the failed gate and before Patram has read any new page: **a second line set, and what happens if it fails too.**
  - **Why.** We looked at the mistakes on the first line set, so it cannot prove them fixed. From here on its 238 pages and the 237 fit pages are tuning pages together. The trust weights are learned on all 475, and every rule is tested by leaving out whole packets in turn, in ten groups. Rules made from known mistakes do worse on new packets, so there we aim for an upper limit near 0.6%, not just under 1%.
  - **The new pages.** The benchmark has no English pages left that are not in a test set. The new line set comes from the public Open Food Facts table instead: all packets with a nutrition picture, in the order of a hash of the barcode, and of each the whole photo that picture was cut from. A page counts as English by the same word rule as before, applied to Open Food Facts' own machine-read text. No barcode of the benchmark or of our Indian list can come in. `scripts/build_new_line.py` does this. We aim for 360 packets and take at least 240.
  - **The right answers** are read from the photos twice, by AI agents (Claude) that see neither each other's readings nor any other answer. Where the two differ, the photo is enlarged and settled by eye. All of this happens before Patram reads one of these pages.
  - **The promise stays 1%.** If no cut-off keeps it on the new line set, we take the smallest of 2%, 3% and 5% that can be kept, freeze that cut-off, open the final sets once anyway, and say in the first lines of the results that 1% was not reached. The baselines get their cut-off for the same limit. There is no third line set, and after this nothing is tuned.
- 23 December, still before Patram has read any new page, on what the old pages taught us:
  - **Numbers without a zero.** Some packets print ".4g". Our code read that as 4 g, for the label as well as for the answer. It is now 0.4 g. No value in any set already in use changes; we compared all of them.
  - **Impossible units.** If Patram gives fat in kcal, our sums stopped with an error. Such a value now goes to a person.
  - **Daily amounts.** A column in which three or more numbers are the daily amounts for an adult (8400 kJ, 2000 kcal, 70 g of fat and so on) is marked as not being the food, and goes to a person. The amounts are the published ones for the EU and the UK (Regulation 1169/2011, Annex XIII), the US (21 CFR 101.9) and India (FSSAI Labelling and Display Regulations 2020), not only the set we met.
  - **The only column is "per serving", on a packet that prints kJ.** Most countries that ask for kJ, all of the EU among them, also ask for the amounts per 100 g, so Patram may have put the column in the wrong place. The whole column goes to a person, and the per 100 g cells are not called "not printed". On the old pages this happens on five packets: on the three from the first gate it is right, on two (Argentina, Thailand) the packet really prints only a serving and a person looks for nothing.
  - **What the old pages say with these rules.** Ten groups, whole packets left out in turn, 475 pages: with a cut-off of 0.955 Pakka accepts 77.8% of the printed values with 13 of 3,781 wrong, upper limit 0.6%. Without the two column rules no cut-off on these pages keeps even 1%. Three values are still called "not printed" although they are printed. We also tried five more signals, among them "the second question left it blank" and "the second look left it blank". None helped, so none is in.
- 23 December, still before Patram has read any new page: **the new line set is finished, 350 packets with 3,545 values.**
  - Two sets of AI agents (Claude), each blind to the other, read 720 photos. They left out the same 29 pages and differed on 6 more. On the 685 pages both read, 666 were the same in every cell; 28 cells on 19 pages differed. We enlarged all of those and settled them by eye. Where two readings can be defended the value is not scored; that is so for 19 values in the set. No person has checked these labels.
  - 30 of the 720 were left out: 16 have a serving of exactly 100 g, 9 do not show what amount the numbers are for, 2 have no table, 2 are pictures of a web page, 1 has two tables that differ. The reasons are in `data/sets/line2_picks.csv`.
  - Checks on what was left: 16 random pages against the photo, 173 values, all right. For 1,468 values someone had also typed the number on Open Food Facts: 1,241 were the same. Most of the others are kJ, which that site works out itself, or belong to another recipe. We looked at the photo for 24 of those pages, the ones where a slip of ours seemed possible, and our label was right each time.
  - **How these pages differ from the benchmark.** The benchmark's pages were picked and marked by people for reading tables. These are whatever volunteers uploaded. Half of them print only a serving column, against a quarter of the old pages. That column is where Patram failed, so a plain sample would have tested something else than the final sets do. We therefore kept the same share of each layout as in the 475 old pages (per 100 only 52%, serving only 24%, both 23%), in the order of the hash, and left 340 usable pages aside. This was decided before Patram read any of them. After that the two sets are alike in values per page (10.2 against 10.3) and in packets from North America (23% against 24%). The English word rule used Open Food Facts' own machine-read text here, not the benchmark's.
- 23 December, still before Patram has read any new page: **a third question, about the headings.** The failure at the gate was that Patram filled a column without knowing what it is for. So we now ask it: copy the heading of each printed column of amounts, with that column's energy and fat. Code matches those numbers to the column Patram had filled. If the heading is clearly for something else, or if no printed heading is for that column, the column goes to a person. If the heading is for a column Patram left empty, that column is not called "not printed". A heading we cannot understand changes nothing. The question comes last, so it cannot set off a second look.
  - We tried three ways to ask it on all 475 old pages and kept the one that was most often right. On those pages it contradicts 33 columns that are wrong and 2 that are right.
  - What it is worth there, with the cut-off at 0.96 in the ten-group test:

| | accepted | wrong | upper limit |
|---|---|---|---|
| neither the two hand-made column rules nor the headings | 68.3% | 71 of 3,375 | 3.7% |
| headings only | 73.2% | 45 of 3,594 | 2.6% |
| hand-made rules only | 76.3% | 12 of 3,711 | 0.6% |
| both | 77.5% | 13 of 3,766 | 0.6% |

  - So on the old pages it adds little to the two rules we made by hand. Those rules were made from these very pages. The headings are the only check here that was not, and "headings only" shows what that is worth. That is why it stays in. ("Headings only" was measured with a first version that did not yet flag columns without any heading.)
  - The other signals and the questions "plain", "first" and "second" are unchanged. For six old pages the new column rules ask for a second look that the first run had not made; those six pages are read again so that all pages went through the same steps.
- 24 December (1 AM in India), the gate on the new line set: **passed, at the 1% we promised.** On 350 packets that no rule was made from, Patram alone is wrong in 431 of 3,738 answers (11.5%, 95% range 8.8% to 14.6%). Pakka's loosest cut-off that keeps the promise is 0.933. There it accepts 81.2% of the printed values with 19 of 2,882 wrong (0.66%); the upper limit is 0.997%, so just under the line. No baseline keeps 1% at any cut-off. The cut-off and all weights are in `pakka/frozen.json`, committed before any final page was read. The final sets are opened once with it, whatever comes out.
  - The vLLM server stopped twice in this run with an error of its own ("Encoder cache miss") and restarted, on the same card with the same settings. The first time, after 98 pages, 252 pages went unanswered; they were asked after the restart. Since then our code waits for a server that comes back, so the second stop lost nothing.
- 24 December, when all results were known: the paragraph "Why this task" now names the person Pakka is for, somebody who types labels into a food database or a shop. It named people who eat by the label before. Three terms are explained at the top.

## Version 2, the plan

Written and committed 24 December 2026, 3 AM in India, before any code of version 2 and before anybody has looked at a packet it will be tested on. The results of version 1 above stay as they are. Version 2 is printed next to them, whatever comes out, also if it is worse. There is no version 3. (So we wrote on 24 December. On 27 December we made one after all, with a new test: [the plan](#version-3-the-plan).)

**Why.** Version 1 missed 1% on the held-out packets and failed on the Indian ones. Two faults caused most of that: it said "not printed" when Patram had returned an empty table, and it trusted numbers though nothing said what amount of food they are for.

**The two rules.** Both use the answers Patram already gives. There is no new question, and the second look is set off exactly as before. So version 1 and version 2 judge the very same answers, and version 2 can only send more to a person, never less.

1. *An empty reading is not believed.* If the headings question brought back numbers for a column and the table reading has none there, nothing in that column is called "not printed": it goes to a person. If the table reading has no number at all, the whole page goes to a person.
2. *A column without an amount goes to a person.* A filled column is accepted only if a heading of a column of amounts says "per 100 g or ml" for the first column, or a serving, a portion or another quantity for the second. A heading of percentages ("% RDA per serve") does not count. One exception: "Teneur", "% Daily Value" and "% DV" mark the table of the US and Canada, which is per serving by law, so they count for the serving column. If no filled column passes, "not printed" is not said in those rows either, because the numbers could belong to either column.

A small bug goes with this: Patram sometimes returns the headings as a bare list, and version 1 could not read those answers. Reading them changes no number of version 1 on any page here.

**The accept line.** The weights stay those of version 1. The line is set again by the same method, now on every opened page that did not teach the weights: new line set, held-out, benchmark test and Indian packets. The rules were made from these very pages, so we ask for a margin: the loosest cut-off whose upper 95% limit is at most 0.8%. What we promise for new pages stays 1%.

**Pages used up.** The held-out set, the benchmark test half, the 106 Indian packets, the damaged copies and the receipts have now been seen. A version 2 number on them says how it was built, not how good it is, and we will not present one as a test result.

**The new test pages,** read once:

- *Indian packets:* the next 136 in the same order (hash of the barcode, same part of the public dump, positions 181 to 316).
- *Other packets:* the next 112 English pages in the order of the new line set, after the 720 looked at there, leaving out barcodes starting with 890 so that the two sets stay apart.
- No packet that was in or was looked at for any earlier set. Every usable packet is kept, whatever its layout, so the second set has more packets with only a serving column than the held-out set had.
- *Right answers:* two sets of AI agents (Claude) read each photo without seeing each other's answers or any other. Where they differ, the photo is enlarged and settled by eye. All of this is committed before Patram reads one of these pages. The rules for odd cases are the ones above. No person checks them unless we say so.
- *One rule for packets that do not show what amount the numbers are for:* they stay in, and the right answer is "not printed" in both columns, because the photo shows no amount per 100 g and none per serving. Every number accepted from such a packet counts as wrong. Earlier sets left these packets out, so we also give the numbers without them.

**What is measured,** on each of the two sets alone: wrong among accepted with its 95% range, accepted share, and share sent to a person, for Patram alone, the simple rules, version 1 and version 2. Because version 2 accepts less, we also compare it with version 1 made stricter until it accepts the same share: if that is as good, the rules are worth nothing. The labels are checked again afterwards as before (every difference and a random 100 agreements), and numbers before and after are both given.

**Order:** this plan; the code, the tests and the line, frozen by commit in `pakka/frozen2.json`; the labels, committed; then one run on one card with the same settings as version 1. If the results are not there by Friday 25 December, noon in India, version 2 is dropped and that is said here.

### The new pages, finished before Patram read one

24 December 2026, 3:20 AM in India. The code and the accept line (0.959) were frozen in commit `1a01ddb`, before anybody had looked at one of these photos.

- **129 Indian packets with 1,020 values, 108 others with 1,057 values.** Of the 248 photos 11 were left out: 5 have a serving of exactly 100 g or one column that means both, 4 show no nutrition table with any of our ten nutrients, 1 is a photo of a web page, 1 is too blurred. Reasons and right answers are in `data/sets/india2_picks.csv` and `data/sets/new2_picks.csv`.
- **Two sets of AI agents** (Claude Sonnet) each read all 248 photos without seeing each other's answers. On the 235 pages both read, 225 were the same in every cell; 21 cells on 10 pages differed. They disagreed on whether to use 6 more pages. We (Claude again) looked at all of these enlarged, and at the pages the readers called doubtful. A value that could not be read for sure, or where two answers can be defended, is not scored: 51 values.
- **Checks.** 16 random pages against the photo: all values right. 656 of the Indian values had also been typed in by volunteers: 569 are the same. Where a slip of ours seemed possible we looked at the photo, and our label was right each time.
- One Indian packet does not show what amount its numbers are for, because a thumb covers the heading. It stays in, with "not printed" as the right answer everywhere.
- **These pages are not like the held-out ones.** 56 of the 108 other packets print only a serving column, against 33 of 158 in the held-out set, because here nothing was picked by layout. Compare version 1 and version 2 on the same pages, not with the tables above.
- No person has checked these labels. (Later the author looked at ten of them: [the check](#the-authors-own-check).)

## Version 2, what came out

Run once, 24 December 2026, 4:10 to 5:01 AM in India. Patram's raw answers were committed in `31fdb87` before the labels were looked at again. No rule, weight or line changed after `1a01ddb`.

**Version 2 still misses the promise on Indian packets: 3.3% of what it accepts is wrong, and it accepts only half of the printed values. It is far better than version 1 there. On the other new packets 0.7% is wrong, but the upper end of the range is 1.7%, so the 1% is not proven there either.**

| New packets, run once | Method | Printed values accepted | Wrong among accepted (95% range) | Sent to a person |
|---|---|---|---|---|
| Indian, 129 | Patram alone | 74.4% | 39.8%, 475 of 1,194 (32.2 to 47.2) | 0% |
| | Two ways of asking agree | 68.7% | 28.5%, 278 of 974 (20.6 to 36.9) | 30.0% |
| | Pakka, version 1 | 62.7% | 14.5%, 108 of 743 (8.5 to 21.9) | 55.7% |
| | **Pakka, version 2** | 51.9% | **3.3%**, 18 of 544 (0.6 to 7.6) | 70.8% |
| Others, 108 | Patram alone | 97.0% | 10.4%, 115 of 1,101 (5.7 to 15.8) | 0% |
| | Two ways of asking agree | 71.5% | 8.1%, 65 of 804 (3.9 to 12.6) | 29.8% |
| | Pakka, version 1 | 80.7% | 2.0%, 17 of 864 (0.5 to 3.9) | 33.0% |
| | **Pakka, version 2** | 68.5% | **0.7%**, 5 of 724 (0.0 to 1.7) | 46.5% |

- **Is it only stricter?** Not on Indian packets. Version 1, made strict enough to accept the same 51.9%, is still wrong in 13.4%. On the other packets most of the gain is strictness: version 1 at the same 68.5% is wrong in 1.1%, against 0.7%.
- **What the rules cost.** On 47 of the 129 Indian packets nothing is accepted at all. A person has to read those. On the others it is 20 of 108.
- **What is still wrong.** 18 Indian errors on 7 packets. 9 are on one drink that prints zeros per 100 ml; Patram wrote the same zeros under "per serving", which is not printed, and Pakka accepted them. 4 are on another drink, where Patram left four printed rows out and Pakka said "not printed". The last 5 are single values, such as 11.4 mg of sodium where 257.8 is printed. The 5 errors on other packets are all sodium or fibre, on 3 packets.
- **Without the packet that shows no amount**, the Indian numbers are the same to a tenth: 14.5% and 3.3%.
- **The card was another one.** No A10G was free, so these pages were read on an NVIDIA L4 (g6.xlarge), same software and settings. Version 1 and version 2 are compared on the same answers. To see what the card changes we read 12 held-out pages again: 58 of 63 texts were the same, and 3 of 240 version 1 decisions changed. The server restarted once; no page was lost.
- **The labels, looked at again.** Three AI agents (Claude Sonnet), who saw only photos and value names, read 765 values: all 665 where Patram or Pakka differed from the label, and 100 random ones where they agreed. They gave the label's answer on 662 and on 100. The other 3 are too blurred to be sure and are no longer scored. After that, wrong among accepted is the same on both sets: 3.3% and 0.7%. No person has checked these labels.
- After the run we changed only how `evaluate.py` names its tables.

There is no version 3. The numbers of version 1 at the top stay the result of the entry; these stand next to them.

## Added when all results were known, 24 December 2026

Nothing here is a new test. No rule, weight or accept line changed, and Patram was not asked about any test page again.

**Without the question about headings.** The same saved answers, the same weights and accept lines, only the headings left out:

| | With the headings question | Without it |
|---|---|---|
| Held-out, 158, version 1 | 2.2% wrong, 78.7% accepted | 2.2% wrong, 79.2% accepted |
| Indian, 106, version 1 | 11.7% wrong, 66.2% accepted | 18.1% wrong, 66.2% accepted |
| New Indian, 129, version 1 | 14.5% wrong, 62.7% accepted | 19.6% wrong, 63.0% accepted |
| New Indian, 129, version 2 | **3.3%** wrong, 51.9% accepted | **15.8%** wrong, 58.9% accepted |
| Other new, 108, version 1 | 2.0% wrong, 80.7% accepted | 2.1% wrong, 79.8% accepted |
| Other new, 108, version 2 | 0.7% wrong, 68.5% accepted | 1.4% wrong, 74.3% accepted |

So on the held-out packets the question is worth nothing, and on new Indian packets version 2 depends on it: its second rule and half of its first read the headings. It has a price: there it lowers the accepted share from 58.9% to 51.9%.

### Patram's own confidence at an equal share

The first tables showed "token probability" with 0% accepted, because no cut-off kept 1%. That row said little, so `evaluate.py` now lets that confidence pick as many values as Pakka accepts (version 1 where no version is named). Only numbers are counted, for both: that confidence has no way to doubt a value that Patram left out, so counting such values against it would be unfair. An earlier form of this table did that, and we took it out. Patram's numbers come from one of our two table questions; both are shown, and our short texts quote the better one.

| Accepting the same share | Its confidence, plain question | Its confidence, our first question | Pakka |
|---|---|---|---|
| Held-out, 78.7% | 4.8% wrong | 7.6% | **1.5%**, 20 of 1,304 |
| Benchmark, 87.1% | 6.1% | 7.7% | **0** of 392 |
| Indian, 66.2% | 10.1% | 11.6% | **4.5%**, 26 of 583 |
| Damaged copies, 65.0% | 13.7% | 13.5% | **2.2%**, 34 of 1,556 |
| Receipts, 74.1% | **2.0%** | **2.0%** | 2.3%, 6 of 259 |
| New Indian, 51.9%, version 2 | 12.9% | 12.6% | **2.6%**, 14 of 540 |
| Other new, 68.5%, version 2 | 2.8% | 5.7% | **0.7%**, 5 of 724 |

On receipts Pakka is no better than Patram's own confidence. Among all the numbers that Patram alone gives, 22.9% are wrong on the new Indian packets (214 of 933; it leaves 261 printed values out) and 7.8% on the other new ones (83 of 1,069).

### Empty tables and wrong columns

The same answers, counted by `evaluate.py`. Asked plainly, Patram returns an empty table on 21 of the 129 new Indian packets. On 15 others it puts three or more right numbers in a column that the packet does not print. Version 2 lets an error through on one of these 36, the drink with zeros. On the 108 other new packets it is 1 and 2, with no error let through. The bottle on our page (8906101090105) comes from the first Indian set. It is the clearest case, because Patram is at least 99.9% sure of all six numbers; on each of the 15 it is less sure of at least one.

**None wrong among 392** on the benchmark half does not mean never. Counting each value alone, the true share could still be up to 0.76%; values on one page go wrong together, so the honest limit is higher.

### The comparison with the public database

This is a use of Pakka, not a test of it: we did not count what it missed.

- **What was compared.** 710 packets with saved answers whose photos come from the live Open Food Facts site: all Indian packets, the new line set and the other new packets. Its public interface was asked for each barcode on 24 December 2026, never more than once a second, and every answer was saved with the time. Only values version 2 accepts were compared, and only with a number somebody had typed for the same column. Left out: kJ, and salt, sodium or other numbers that the site works out itself. 3,918 accepted values, 2,302 of them with a typed number, on 396 packets.
- **What was counted.** 277 values on 105 packets differ by more than rounding. Two AI agents (Claude) read each value in the photo the database shows today, without the typed number, Pakka's number or each other's answer. Then we (Claude again) looked at every photo that is counted. **58 values on 30 packets are wrong entries:** the photo prints another number for the same column, while the packet is the same one: its other rows agree, or one slip explains the whole column.

| Not counted | Values | Packets |
|---|---|---|
| Another recipe, pack or serving size | 159 | 36 |
| Worked out by the site itself (mostly salt from sodium) | 34 | 17 |
| Under 5% apart | 19 | 18 |
| Pakka's own mistake: the packet does not print what Pakka accepted | 6 | 6 |
| Misprint on the packet itself (164.5 g of sodium) | 1 | 1 |

- "Another recipe or pack" means that half or more of the typed numbers differ and no slip explains it, or that several differ a little. The photo may be older or newer than the typed numbers. This rule was set before we looked at a photo. On 24 December we went through all finds with it once more and took one out: 8901652140583 prints a serving of 30 g, and the entry is for 28 g.
- The class "under 5% apart" was added after the first sorting. It only makes the count smaller.
- **Patram alone sees nearly the same wrong entries.** We ran the same comparison with every number Patram gives to the plain question (the first question for 17 packets that were never asked it). What Pakka adds is fewer false alarms:

| | Numbers compared | Differ from the database | Because the reader misread the packet, by our labels | Wrong entries seen |
|---|---|---|---|---|
| Patram alone | 3,463 | 570 | at least 174 | 57 of 58, on 29 of 30 packets |
| Pakka | 2,302 | 277 | 6 | 58 of 58 |

- Patram's other differences were not looked at one by one. There may be more wrong entries among them that Pakka sent to a person.
- The site's own checks already had a nutrition warning on 15 of the 30 packets. Its own photo reader, [Robotoff](https://openfoodfacts.github.io/robotoff/references/predictions/nutrient-extraction/), also suggests a value when it differs from the stored one. We did not compare with it.
- Drink 8908007946029 prints 9.6 g of carbohydrate and is typed as 96 g. It is not counted, because Pakka had sent that value to a person.
- Nothing was changed or posted on the site. The typed entry is wrong, not the packet or its maker. What a person has checked is in [the next part](#the-authors-own-check). Everything is in `data/database`; `python scripts/database_check.py` prints it.

### The author's own check

24 December 2026. The author of this entry answered 41 questions in 445 seconds. Each showed a photo and up to four numbers in random order, with "I cannot tell" as a further choice, and did not say which number was ours. One question was about packet 8901652140583, which is no longer counted. That leaves one value on each of the 30 packets with a wrong entry, and ten right answers of the test, one on each packet where version 2 let an error through.

The seven photos of wrong entries that did not match were shown a second time, with the same choices and one hint: find the column first, then the row. That took 48 seconds. It did not say which number was ours either, but being asked again is a hint in itself. So both looks are counted here.

| | The author read our number | The other number | Could not tell |
|---|---|---|---|
| Wrong entries, one value on each of 30 packets, first look | 23 | 6, the typed one | 1 |
| The same 30, after the second look at seven of them | 24 | 5, the typed one | 1 |
| Right answers of the test, 10 packets, one look | 6 | 3, what version 2 had accepted | 1 |

- **The seven photos.** An AI agent (Claude) opened them again after the first look, and another one after the second. All seven print our number in the row and column that was asked, so the 30 stay.
  - On four the author took the number from the neighbouring column, both times (8901414000346, 00291583, 5056517320105, 7612376001371). This is the mistake Pakka asks about the headings for.
  - On one it was the kJ number beside the kcal, both times (8000571005918).
  - On one it was the row below, sucrose instead of total sugars (8901058869088). The second look gave our number, 2.2 g.
  - One is a Swedish label that the author could not tell, both times (7311171008430).
- **The four right answers of the test.** Two drinks print their zeros per 100 ml only, and the question was about a serving. One jar prints "added salt 0" and has no row for salt. The last photo is blurred. We keep our labels; with the author's answers Pakka would have fewer errors, not more.
- The answers of both looks are kept as they were given, in `data/database/author_check.csv`. All other right answers of the test were read by AI agents only.

### Five documents nobody had used

24 December 2026, on a new NVIDIA A10G, set up with the commands of the README. Five documents are too few for a rate, so here is what happened. They were chosen before Patram had read them.

| Document | What Pakka did |
|---|---|
| Indian packet, glare on the row names (Open Food Facts 8901088068758) | Accepted sugars, fibre and saturated fat, all three right. Patram called the 376 kcal "kJ"; the sums did not fit, so energy, fat, carbohydrate and protein went to a person. |
| Spanish cheese (Open Food Facts 2350284003555) | Accepted no number. Patram read all eight right, but did not return the heading "por 100g", so a person has to look at each. |
| [Indonesian shop receipt](https://commons.wikimedia.org/wiki/File:Receipt_from_Lawson_in_South_Tangerang,_Indonesia_with_QRIS_CPM_(2025-09-02).jpg), CC BY 4.0 | Accepted the change, 0, which is right. Patram first took the 12,613 before tax for the tax of 1,387. The parts did not add up, so the rest went to a person. |
| Nepali restaurant bill (Wikimedia Commons, "2015-03-09 Dalbath Receipt of Yin Yang Restaurant"), CC BY-SA 4.0 | Accepted subtotal, service, tax and total, all four right. |
| [Railway timetable, Lonavla](https://commons.wikimedia.org/wiki/File:Lonavla_railway_station_timetable_-_panoramio.jpg), CC BY-SA 3.0 | Accepted nothing and said why, in one line. |

The two nutrition tables took 26 to 37 seconds each, the receipts 5 and 14. A second run of the two tables gave the same answers.

### Eight more pages, and the GST bill

24 December 2026, after everything above. `check.py` now finds out by itself what a page is, reads the first page of a PDF and gives every value a status. A third form was added, an Indian GST bill (`pakka/bill.py`): taxable value, CGST, SGST, IGST and total. Taxable value and taxes must add up to the total, CGST must equal SGST, and IGST never stands beside them. Without that sum nothing is accepted. It uses the first accept line (0.933) as it is. **It has no test set, so there is no result for it.** Of the 644 saved test pages, three would now be called another kind of page; nothing was accepted on them before. Whether some receipt would now be taken for a GST bill we cannot tell from the saved answers, because the bill's question was never asked there.

We tried it once on a new NVIDIA A10G. We made the four bills and the marks sheet, with invented names, and wrote down what they print before the run (`data/bills/printed.json`). The other three were chosen before Patram had read them. Eight pages are too few for a rate.

| Page | What Pakka did |
|---|---|
| Bill 1, flat, CGST and SGST | Accepted all four amounts, all right. IGST: not printed, right. |
| Bill 2, like a phone photo, IGST, total rounded to the rupee | Accepted all three amounts, all right. CGST and SGST: not printed, right. |
| Bill 3, like a phone photo, a small shop | Accepted all four amounts, all right. IGST: not printed, right. |
| Bill 4, flat, its printed total is wrong on purpose (8,864.80, not 8,684.80) | Accepted nothing. Patram read all four amounts as printed, and they went to a person: "taxable value and taxes do not add up to the total". |
| [A US invoice as a PDF](https://commons.wikimedia.org/wiki/File:Invoice_for_an_open_access_publishing_fee.pdf), public domain | Taken for a shop receipt. Accepted subtotal, discount, tax and total, all right. It sent "service: 0" to a person; the page prints no service charge. |
| [Receipt of a Dublin record shop](https://commons.wikimedia.org/wiki/File:Tower_records_Dublin_receipt_2016.jpg), CC BY-SA 4.0, by Joehawkins | **Accepted a wrong total: 19.38, printed 19.98.** Cash and change were accepted and right. The net amount, read as a discount, and the tax went to a person. |
| Tin of ghee, blurred (Open Food Facts 8901063405011) | Accepted seven values per serving, all right. Saturated fat went to a person: 9 g in one reading, 0 g in the others; 9 g is printed. |
| Marks sheet | An abstain for every value, with the reason. |

They took 2 to 19 seconds each. A second run gave the same statuses and values.

**The wrong total was our mistake.** Cash minus total must be the change, and Pakka allowed a gap of 100 there, because Indonesian receipts round to the hundred. On a receipt in euros that lets nearly anything pass: 50.00 minus 19.38 is 30.62, not 30.02. Now a gap is allowed only where the total itself is round: up to 100, and at most 0.5%, for round totals from 10,000 up, half a unit for other whole totals, and 0.03 for a total with cents. The bill got the same rule for paise. We changed this after we had seen the error, so the receipt no longer tests anything. Asked again on the same card, total, cash and change went to a person. The last part, for totals with cents, was written when the card was gone; it can only send more to a person.

On the 200 saved receipts no status, no value and no reason changed. Three trust scores fell a little, one of them on the final set, so the curve in `results/receipts.png` moved slightly. All printed results are the same.

## Version 3, the plan

Written and committed 27 December 2026, 1 AM in India, before anybody has looked at a packet it will be tested on and before a graphics card was switched on. On 24 December we wrote that there would be no version 3. The entry can still be edited until 28 December, and the saved answers showed two small faults that need no new question to Patram, so there is one after all, with a test of its own. All results above stay as they are.

**The changes.** Version 3 is version 2 with the same questions, the same weights and the same accept line (0.959). The second look is set off exactly as before. So both versions judge the very same answers. Only the packet's own sums change:

1. *A table of zeros counts as doubled.* When the same numbers stand in both columns, the serving column goes to a person, because the packet probably prints only one. That rule skipped zeros. Now three or more rows that are all zero in both columns count too.
2. *A kcal number that stands in the kJ row too.* On packets that print only kcal, Patram often writes that number into both energy rows. The two then contradict each other, and both went to a person. Now the kJ goes to a person, and the kcal is judged by the other sums. If no other sum backs it up, it goes to a person as well.

**What the old pages say.** The rules were made from these pages, so this shows how they were built and is not a result. Numbers that version 2 and version 3 accept, on the same saved answers:

| Set, pages | Version 2: right, wrong | Version 3: right, wrong |
|---|---|---|
| New Indian, 129 | 526, 14 | 549, 5 |
| Other new, 108 | 719, 5 | 719, 5 |
| Indian, 106 | 487, 9 | 499, 9 |
| Held-out, 158 | 1,105, 4 | 1,105, 4 |
| Benchmark, 43 | 357, 0 | 357, 0 |
| New line, 350 | 2,433, 7 | 2,434, 7 |
| Fit, 237 | 1,713, 2 | 1,713, 2 |
| Line, 238 | 1,671, 5 | 1,671, 5 |

No set has a wrong accepted value that version 2 did not have, and none has one on the damaged copies either. The nine wrong values that go away are all on one drink, so on new packets the gain may be small.

**The new test pages,** read once: the next 215 Indian packets in the same order (hash of the barcode, same part of the public dump), after the 316 looked at before. Every usable packet is kept. The right answers are made as for version 2: two sets of AI agents (Claude Sonnet) read each photo without seeing each other's answers, Patram's or any other, each difference is settled on the enlarged photo, the rules for odd cases are the same, and all of it is committed before Patram reads one of these pages.

**The card.** The free one at Kaggle: two NVIDIA T4, the same vLLM and the same patch, but half precision (fp16), because a T4 has no bf16. It first reads 12 held-out pages again. If more than 2% of the values on them differ from the saved ones, no new page is read there, and an A10G with the settings of the earlier runs is used.

**What is measured.** Wrong among accepted with its 95% range, accepted share, and share sent to a person, for Patram alone, the simple rules and versions 1, 2 and 3, on the same answers.

**When version 3 is better.** On the new packets it must have no more wrong answers among the accepted ones than version 2, a smaller share of wrong ones, and no fewer right values accepted. Only then does `check.py` use it. Otherwise version 2 stays. The numbers are printed here either way.

**The labels, looked at again.** After the run, AI agents who see only photos and value names read every value again where version 2 or version 3 let an error through, and 100 random ones where it did not. Numbers before and after are both given.

**Order:** this plan with the code and the tests; the labels; one run; the comparison.

### The new pages for version 3, finished before Patram read one

27 December 2026, 1 AM in India. The rules were frozen in commit `d46c855` and the plan in `12e15da`, before anybody had looked at one of these photos.

- **194 Indian packets with 1,559 values.** Of the 215 photos 21 were left out: 9 have a serving of exactly 100 g or ml, or one column that means both, 5 show no nutrition table with any of our ten nutrients, 5 are photos of a screen, 2 are too blurred. Reasons and right answers are in `data/sets/india3_picks.csv`.
- **Two sets of AI agents** (Claude Sonnet) each read all 215 photos without seeing each other's answers. 206 were the same in every cell; 21 cells on 9 pages differed. They disagreed on whether to use 2 pages. We (Claude Opus) looked at all of these on the photo, and at the pages the readers called doubtful. A value that could not be read for sure, or where two answers can be defended, is not scored: 42 values.
- **Checks.** 14 random pages against the photo: all values right. 1,107 of the values had also been typed in by volunteers: 997 are the same. For the eight packets where a slip of ours seemed most likely we looked at the photo, and our label was right each time.
- Four packets do not show what amount their numbers are for. They stay in, with "not printed" as the right answer everywhere.
- These labels were made by AI readers. No person has checked them.

## Version 3, what came out

Run once, 27 December 2026, 2:00 to 2:52 AM in India. Patram's raw answers were committed in `b4ab21e`, the comparison in `a43668b`. No rule, weight or line changed after `d46c855`.

**Version 3 is not better, so version 2 stays and `check.py` still uses it.** It accepts 18 more right values and 2 more wrong ones. The rule in the plan allows no more wrong ones.

| 194 new Indian packets, run once | Printed values accepted | Wrong among accepted (95% range) | Sent to a person |
|---|---|---|---|
| Patram alone | 80.6% | 33.8%, 614 of 1,817 (28.4 to 39.6) | 0% |
| Two ways of asking agree | 75.8% | 25.2%, 387 of 1,537 (19.7 to 31.4) | 20.9% |
| Pakka, version 1 | 68.1% | 13.0%, 157 of 1,207 (8.8 to 18.0) | 47.8% |
| **Pakka, version 2** | 59.7% | **2.7%**, 26 of 951 (1.2 to 4.7) | 64.1% |
| Pakka, version 3 | 61.0% | 2.9%, 28 of 971 (1.3 to 4.8) | 63.3% |

- **A second test for version 2.** It was frozen on 24 December and had never seen these packets. On the first 129 it was wrong in 3.3% and accepted 51.9%.
- **At an equal share,** numbers only: if Patram's own confidence picks as many values as version 2 accepts, at best 11.7% of them are wrong. With version 2 it is 1.8%, 17 of 942.
- **What the two changes did here.** The table of zeros changed nothing. The copied kcal number changed 20 values, all kcal: 18 are right. In the other two Patram misread the number, 265 for 266 and 485.01 for 435.01, by too little for the sums to notice. On the old pages the same rule had let no error through.
- **The card.** At Kaggle the check of 12 old pages waited in the queue for two hours and never started, so no page was read there. All new pages were read on the plan's other card, an A10G with the settings of the earlier runs. No page failed.
- **The labels, looked at again.** Three AI agents (Claude Sonnet), who saw only photos and value names, read all 28 values where version 2 or version 3 let an error through, and 100 random accepted ones. They gave the label's answer on all 128. So the numbers before and after are the same. No person has checked these labels.

![Newest Indian packets](results/india3.png)
