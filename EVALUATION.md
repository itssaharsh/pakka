# How we test, written before any result

Written 23 December 2026, before Patram 1.5 had been run once on any page here. Changes after that date are listed at the bottom, with the reason.

## The task

A photo of the nutrition table on a food packet goes in. For ten nutrients (energy in kJ, energy in kcal, fat, saturated fat, carbohydrate, sugars, fibre, protein, salt, sodium) and two columns (per 100 g or 100 ml, and per serving), every cell comes back with one status:

- **accept**: here is the value, no person needs to look.
- **send for review**: here is a value, but look at it, and here is why.
- **abstain**: no value, because it is *not printed* on this page or because it *cannot be read*.

Patram 1.5 does all the reading. The rest is plain code. No other model and no other text reader is used.

## Why this task

Someone with diabetes or kidney disease eats by these numbers. A label that says 23 g of sugar and comes back as 2.3 g looks perfectly normal. Nobody notices.

## The pages

| Set | What it is | Pages | Used for |
|---|---|---|---|
| fit | Open Food Facts nutrient labels, English pages, from the public training half | 240 | learning how much to trust each signal |
| line | same source, other packets | 240 | choosing the line above which we accept |
| held-out | same source, other packets | 161 | final test, run once |
| benchmark test | the dataset's own test half, English pages | 44 | final test, run once |
| Indian packets | phone photos of packets sold in India, Open Food Facts | up to 120, a third for tuning | final test on the rest |
| receipts | CORD v2: validation half for tuning, test half for the final run | 100 + 100 | does the same method carry over to another kind of page |
| stress | our own damaged copies of 44 other packets | 44 x 8 | final test on 32 packets, tuning on 12 |

- **Benchmark:** [openfoodfacts/nutrient-detection-layout](https://huggingface.co/datasets/openfoodfacts/nutrient-detection-layout). Its page says: "The dataset (including the images) are licensed under the Creative Commons Attribution Share Alike license (CC-BY-SA 3.0)."
- **Receipts:** [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2), marked cc-by-4.0 there. [Its makers' page](https://github.com/clovaai/cord) says: "This work is licensed under a Creative Commons Attribution 4.0 International License."
- **Indian packets:** Open Food Facts photos, "available under the Creative Commons Attribution ShareAlike licence"; the database is under the Open Database License.
- **English page** means: at least three words from a fixed list of English label words appear on it (the list is in `scripts/build_sets.py`). Patram's model card lists English and mixed-English pages. We did not look at any Patram output to choose pages.
- **Splits are by packet,** in the order of a hash of the barcode. A packet never sits in two sets.
- Nothing is trained on test pages. Patram's weights are not changed at all.

## The right answers

The benchmark's people marked *where* each value is. The text of each value was machine-read, so it contains slips such as "0.69" for "0.6g". So:

1. We start from the dataset's own field labels.
2. Every value in every final test set is checked against the photo, zoomed in. We record each correction in `data/sets/corrections.csv`. This happens before Patram's answers on those pages are opened.
3. After the final run we look again at every value where Patram and the label differ, **and** at a random 200 where they agree. If the second look changes a label, both numbers, before and after, are published.

A value is right only if the number, the unit and any "<" sign all match what is printed. 500 mg equals 0.5 g. Nothing else is forgiven.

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
| Two ways of asking | the same table asked for in two different forms | slips that change with the question |
| The packet's own sums | kJ against kcal, calories against fat, carbohydrate and protein, part against whole, salt against sodium, and the two columns against each other | lost decimal points, wrong rows, wrong column |
| Token probability | the least certain piece of each number, from the same answer | single doubtful digits |
| A second look | the spot is cut out, enlarged and read again, only where something above disagrees | small or blurred print |

The wrong column is the trap we care about most: per-serving numbers pass every sum. Only the link between the two columns gives them away.

A signal stays only if it helps on the tuning pages. Which ones stayed, and what each is worth, goes in the results.

## Choosing the line

On the **line** set only, we take the loosest cut-off at which the upper 95% limit of *wrong among accepted* is at most 1%. Then it is frozen in `pakka/frozen.json` and committed. The final sets are run after that commit. If the promise fails on the final sets, we say so.

## Running it again

`python evaluate.py` prints every number and draws the chart from the saved Patram answers, with no graphics card. `python evaluate.py --live` asks Patram again, page by page.

## Changes after 23 December

None yet.
