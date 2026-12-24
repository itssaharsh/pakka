# Pakka: which of Patram's numbers can you use without checking?

BharatGen Patram 1.5 hackathon, Track 3, "Zero silent errors". Code, saved answers, test plan and all tables: [README](README.md), [EVALUATION](EVALUATION.md).

**On packets nobody had opened, 99.3% of what Pakka accepts is right, and 96.7% on new Indian packets.** Of the numbers alone, 97.4% of those it accepts on the Indian packets are right, against 77.1% of those Patram gives when asked alone. One script, `python evaluate.py`, repeats every test result from Patram's saved answers.

## Every number right, every one in the wrong column

A bottle in our test prints its nutrition table PER 100 ML. Patram 1.5 read all six numbers right, was at least 99.9% sure of each, and put them under "per serving". The calories still follow from fat, carbohydrate and protein. So neither its confidence nor any sum shows the mistake, only the heading.

The bottle is not alone. On 129 new Indian packets Patram, asked plainly, returns an empty table on 21, and on 15 more it puts three or more right numbers in a column that is not printed. On 35 of these 36 Pakka let no error through.

Someone types such labels into a food database or a shop. With Patram a wrong number looks as good as a right one, so a person checks everything or errors slip in. Pakka gives each number one status: **accept**, **send for review** with the reason, or **abstain**, because it is not printed or cannot be read. The bottle goes to a person: "the packet's own heading reads 'per 100 ml'".

## How it decides

Patram 1.5 7B does all the reading, unchanged. Plain code decides.

1. **Ask twice.** The second question goes from the last row to the first, with the columns swapped.
2. **Use the packet's own sums.** Calories against fat, carbohydrate and protein, kJ against kcal, a part against its whole, one column against the other. These sums are known; using them to decide which answers need a person is our part.
3. **Look closer.** Where a sum fails or the readings differ, that part is cut out, enlarged and read again.
4. **Ask what each column is for.** With this question 3.3% of what Pakka accepts on the new Indian packets is wrong, at 51.9% of the printed values. Without it, on the same saved answers, 15.8% is wrong, at 58.9%.
5. **One accept line.** These signs and Patram's confidence give one score. The line was set on tuning pages and committed before the test pages were read.

## Results

| Pages read once | **Right among accepted** (95% range) | Printed values accepted | Sent to a person |
|---|---|---|---|
| 108 new packets | **99.3%** (98.3 to 100.0) | 68.5% | 46.5% |
| 129 new Indian packets | **96.7%** (92.4 to 99.4) | 51.9% | 70.8% |
| [nutrient-detection-layout](https://huggingface.co/datasets/openfoodfacts/nutrient-detection-layout), 43 pages | **392 of 392** | 87.1% | 27.9% |
| [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2), 100 receipts | **97.3%** (95.3 to 98.9) | 74.1% | 38.7% |

The new packets were read by version 2, the two public benchmarks by version 1 (their test halves, of the first one the English pages). A printed value that Pakka calls "not printed" counts as wrong here.

**At an equal share,** numbers only: if Patram's own confidence picks as many values as Pakka accepts, at best 12.6% of them are wrong on the Indian packets, against 2.6% with Pakka. On the 108 others it is 2.8% against 0.7%, on the label benchmark 6.1% against none of 392.

**The right answers** were made by AI agents (Claude) that did not see Patram's answers. Others looked again wherever label and reading differed. All photos are public.

| | |
|---|---|
| ![The bottle](docs/img/india-8906101090105.jpg) | ![Wrong among accepted numbers against share accepted](results/india2.png) |

| 32 pages damaged by us, version 1 | Clean | Blurred | Tilted | Photocopied | Hidden instruction |
|---|---|---|---|---|---|
| Patram alone, wrong or missing | 10.9% | 66.8% | 17.5% | 19.0% | 7.4% |
| **Pakka, wrong among accepted** | **0.7%** | **3.7%** | **2.9%** | **2.1%** | **1.1%** |
| Printed values accepted | 86.1% | 24.7% | 62.7% | 71.4% | 84.9% |

## What it found

We compared the numbers Pakka accepts with what volunteers typed on Open Food Facts for the same barcodes. On 30 of 396 packets the typed entry is wrong: the packet in the database's own photo prints another number, such as 2.7 g of fibre typed as 27 g. Of the 2,302 numbers Pakka compared, 277 differ, and 6 of these are its own misreadings. Patram alone compares 3,463, of which 570 differ, and at least 174 of these are its own misreadings. The author of this entry read one value on each of the 30 packets from its photo, not told which number was ours: 23 times it was ours. An AI agent opened the other seven again, and they print our number too ([EVALUATION](EVALUATION.md)).

## Three failures, and what we do about them

- **Indian packets.** We aimed at 1% wrong among accepted and got 3.3%, with 7 in 10 fields sent to a person. More Indian packets to tune on come next.
- **Slips that every reading repeats.** "6,9 g" came back as 6.99 in every way of asking, and no sum covers that row. Next: a number with more decimals than the rest of its column goes to a person.
- **Shop receipts.** Pakka is no better than Patram's own confidence there: 2.3% wrong against 2.0% at an equal share. In a live try it accepted a total of 19.38 where 19.98 is printed. The rounding rule is tighter now and sends that total to a person.

## Next steps

Each on new test pages, because we have seen the answers on these.

- **Indian packets:** fewer fields to a person, with no more wrong ones among the accepted.
- **GST bills:** a labelled test set. On four bills we made, every accepted amount was right.
- **Handwriting:** a first test set.
