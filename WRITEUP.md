# Pakka: which of Patram's numbers can you use without checking?

BharatGen Patram 1.5 hackathon, Track 3, "Zero silent errors". Code, saved answers, test plan and all tables: [README](README.md), [EVALUATION](EVALUATION.md).

## Every number right, every one in the wrong column

A bottle in our test prints its nutrition table PER 100 ML. Patram 1.5 read all six numbers right, was at least 99.9% sure of each, and put them under "per serving". The calories still follow from fat, carbohydrate and protein. So neither its confidence nor any sum shows the mistake, only the heading.

The bottle is the worst case, not the only one. On 129 new Indian packets Patram, asked plainly, returns an empty table on 21, and on 15 more it puts three or more right numbers in a column that is not printed.

Someone types such labels into a food database or a shop. With Patram a wrong number looks as good as a right one, so a person checks everything or errors slip in. Pakka gives each number one status: **accept**, **send for review** with the reason, or **abstain**, because it is not printed or cannot be read. The bottle goes to a person: "the packet's own heading reads 'per 100 ml'".

## How it decides

Patram 1.5 7B does all the reading, unchanged. Plain code decides.

1. **Ask twice.** The second question goes from the last row to the first, with the columns swapped.
2. **Use the packet's own sums.** Calories against fat, carbohydrate and protein, kJ against kcal, a part against its whole, one column against the other. These sums are known, and Open Food Facts already flags some; using them to decide which answers need a person is our part.
3. **Look closer.** Where a sum fails or the readings differ, that part is cut out, enlarged and read again.
4. **Ask what each column is for.** Without this question 15.8% of what Pakka accepts on the new Indian packets would be wrong, not 3.3%. The price: it accepts 51.9% of the values there, not 58.9%. On 158 other test packets it changes nothing. (Worked out afterwards.)
5. **One accept line.** These signs and Patram's confidence give one score. The line was set on tuning pages for at most 1% wrong among accepted, and committed before the test pages were read.

## Results

| Version 2, read once, packets nobody had opened | **Wrong among accepted** (95% range) | Printed values accepted | Sent to a person |
|---|---|---|---|
| 129 new Indian packets | **3.3%** (0.6 to 7.6) | 51.9% | 70.8% |
| 108 other new packets | **0.7%** (0.0 to 1.7) | 68.5% | 46.5% |

Patram alone: 39.8% of what it says about the Indian packets is wrong or missing, and 22.9% of the numbers it does give are wrong. If its own confidence picks as many values as Pakka accepts, at best 12.6% of those numbers are wrong, against 2.6% with Pakka; on the other packets 2.8% against 0.7%.

**Two public benchmarks**, version 1, read once. On the test half of [nutrient-detection-layout](https://huggingface.co/datasets/openfoodfacts/nutrient-detection-layout), 43 English pages, 9.0% of what Patram alone says is wrong or missing, but 0 of the 392 answers Pakka accepts; it accepts 87.1% of the printed values. On [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2), 100 receipts, the three are 15.0%, 2.7% and 74.1%.

**The right answers** were made by AI agents (Claude) that did not see Patram's answers. Others looked again wherever label and reading differed. **No person has checked these labels, or the finds below.** All photos are public.

| | |
|---|---|
| ![The bottle](docs/img/india-8906101090105.jpg) | ![Wrong among accepted numbers against share accepted](results/india2.png) |

| 32 pages damaged by us, version 1 | Clean | Blurred | Tilted | Photocopied | Hidden instruction |
|---|---|---|---|---|---|
| Patram alone, wrong or missing | 10.9% | 66.8% | 17.5% | 19.0% | 7.4% |
| **Pakka, wrong among accepted** | **0.7%** | **3.7%** | **2.9%** | **2.1%** | **1.1%** |
| Printed values accepted | 86.1% | 24.7% | 62.7% | 71.4% | 84.9% |

## What it found

We compared the numbers Pakka accepts with what volunteers typed on Open Food Facts for the same barcodes. On 30 of 396 packets the typed entry is wrong: the packet in the database's own photo prints another number, such as 2.7 g of fibre typed as 27 g. Patram alone sees 57 of these 58 values too, but at least 174 of the 570 differences it raises are its own misreadings. Of Pakka's 277, 6 are. The site's own photo reader, [Robotoff](https://openfoodfacts.github.io/robotoff/references/predictions/nutrient-extraction/), also suggests differing values; we did not compare with it. This is a use of Pakka, not a test.

## Where it fails

- **We aimed at 1% and missed it on Indian packets.** Version 1 missed 1% too: 2.2% on 158 packets.
- **7 in 10 fields still go to a person** on new Indian packets, and on 47 of the 129 nothing is accepted.
- **Some misreadings fool every check.** "6,9 g" came back as 6.99 in every way of asking. A drink prints its zeros per 100 ml, and Pakka accepted them per serving.
- **On shop receipts it adds nothing to Patram's own confidence.** At the same share 2.3% of its numbers are wrong, against 2.0%.
- **A wrong total was accepted in our last live try:** 19.38 on a receipt that prints 19.98. Pakka allowed a rounding gap that suits rupiah, not euros. Fixed afterwards; no result here changed.
- **No handwritten page was tested.** GST bills came last, tried on four pages we made.
- **It is slower.** Three to six questions a page, about half a minute for a nutrition table on an A10G.

## Next steps

Each needs new test pages; we have seen the answers on these.

- **Indian packets:** fewer than 7 in 10 fields to a person, without more wrong ones among the accepted.
- **Zeros per 100 ml:** stop accepting them per serving as well.
- **GST bills:** a labelled test set, so that there is a result.
- **Handwriting:** a first test, with labels that a person has checked.
