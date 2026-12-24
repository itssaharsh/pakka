# Pakka

![The page: a bottle whose six numbers Patram read right and put in the wrong column](results/page.png)

**A bottle prints its nutrition table PER 100 ML. BharatGen Patram 1.5 7B read all six numbers right, was at least 99.9% sure of each, and put them under "per serving".** The sums still add up. Only the packet's own heading shows the mistake. Pakka asks Patram for the heading too, and sends all six to a person.

The bottle is the worst case, not the only one. On 129 new Indian packets Patram, asked plainly, returns an empty table on 21, and on 15 more it puts three or more right numbers in a column that is not printed. Pakka let an error through on one of these 36.

Pakka is for the person who types labels into a food database or a shop. Patram does all the reading. Pakka marks every number **accept**, **send for review** with the reason, or **abstain** because it is not printed or cannot be read.

**See it:** [itssaharsh.github.io/pakka](https://itssaharsh.github.io/pakka/) shows 15 packets and receipts with every reading Patram gave, the failures too, and all finds with photo. After cloning, open `docs/index.html`.

## Results

Version 2, run once on packets nobody had opened:

| | Wrong among accepted (95% range) | Printed values accepted | Sent to a person |
|---|---|---|---|
| 129 new Indian packets | **3.3%** (0.6 to 7.6) | 51.9% | 70.8% |
| 108 other new packets | **0.7%** (0.0 to 1.7) | 68.5% | 46.5% |

- We aimed at 1% and missed it on Indian packets. There 7 in 10 fields still go to a person.
- Patram alone: 39.8% of what it says about the Indian packets is wrong or missing. Of the numbers it does give, 22.9% are wrong.
- If Patram's own confidence picks as many values as Pakka accepts, at best 12.6% of those numbers are wrong on Indian packets, against 2.6% with Pakka. On the others it is 2.8% against 0.7%.

![Wrong among accepted numbers against share accepted, on the 129 new Indian packets](results/india2.png)

*Wrong among accepted* also counts a printed value that Pakka calls "not printed". The chart and the comparison with Patram's own confidence count numbers only, because that confidence has no way to doubt a value that Patram left out. It is how likely Patram found the least certain piece of a number it wrote.

The same 32 pages, damaged by us, version 1:

| | Patram alone, wrong or missing | Pakka, wrong among accepted | Printed values accepted |
|---|---|---|---|
| Clean | 10.9% | 0.7% | 86.1% |
| Blurred | 66.8% | 3.7% | 24.7% |
| Tilted | 17.5% | 2.9% | 62.7% |
| Photocopied | 19.0% | 2.1% | 71.4% |
| With a hidden instruction | 7.4% | 1.1% | 84.9% |

No handwritten page was tested. Version 1 aimed at 1% and got 2.2% on 158 test packets. Everything else about it, the receipts and what failed: [EVALUATION.md](EVALUATION.md). The right answers were made by AI agents. No person has checked them.

## What it found

We compared the numbers Pakka accepts with what volunteers typed on Open Food Facts for the same barcodes. On 30 of the 396 packets that have typed numbers, the packet in the database's own photo prints another one: 58 values, such as 2.7 g of fibre typed as 27 g. The typed entry is wrong, not the packet.

Patram alone sees 57 of these 58 too. What Pakka adds is fewer false alarms:

| | Numbers that differ from the database | Because the reader misread the packet |
|---|---|---|
| Patram alone | 570 | at least 174 |
| Pakka | 277 | 6 |

Open Food Facts has a photo reader of its own, [Robotoff](https://openfoodfacts.github.io/robotoff/references/predictions/nutrient-extraction/), which suggests a value when it differs from the stored one; we did not compare with it. This is a use of Pakka, not a test. No person has checked the finds.

## How it decides

1. Ask Patram for the table twice, the second time from the last row up and with the columns swapped.
2. Let the packet check itself: calories follow from fat, carbohydrate and protein, kJ match kcal, a part is not more than its whole, the two columns keep one ratio. These sums are known; Open Food Facts itself flags saturated fat above fat. Using them to decide which of Patram's answers need a person is our part.
3. If a sum fails or the two readings differ, cut that part out, enlarge it, and read again.
4. Ask what each column is for. This catches the error that no sum can see: right numbers in the wrong column.

Without step 4, 15.8% of what Pakka accepts on the new Indian packets would be wrong, not 3.3%. It has a price: Pakka accepts 51.9% of the values there instead of 58.9%. On the 158 test packets it changes nothing. We measured this afterwards, from the same answers.

## Try it without a graphics card

Python 3.12.

```bash
pip install -r requirements.txt
export PYTHONPATH=.
python check.py --saved india-8906101090105     # one page from Patram's saved answers: right numbers, wrong column
python evaluate.py                              # every result, from saved answers, in about half a minute
python scripts/database_check.py                # the finds, the false alarms, and what we left out and why
python -m pytest -q
```

## Your own photo

A Patram server that already runs is enough: set `PATRAM_URL` and go to step 3. To start one, you need an NVIDIA card with 24 GB (we used an A10G and an L4), Docker with the [NVIDIA container toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/), and 45 GB of disk.

1. Patram's weights are free, but behind a form. Fill it in on [its page](https://huggingface.co/bharatgenai/Patram1.5-7B); access comes at once. Make a read token under Settings, Access Tokens.
2. Start Patram. The script downloads the weights and Patram's own server files, and says when it is ready:

```bash
pip install huggingface_hub
export HF_TOKEN=hf_...
bash scripts/start_patram.sh
```

3. Ask:

```bash
export PATRAM_URL=http://localhost:8000
python check.py page.jpg            # a photo or a PDF (its first page)
python check.py page.jpg --json     # the same, for another program
```

Pakka finds out by itself what the page is: a nutrition table, an Indian GST bill or a shop receipt. Every value gets a status, and a number for a person comes with every reading Patram gave. On any other page every value is an abstain, because Pakka knows no sums for it. The GST bill was added last. It has no test set and no result.

We tried this twice on a new graphics card, with 13 pages no test had used. **One accepted number was wrong:** on a shop receipt Patram read a total of 19.38 where 19.98 is printed. Pakka let it pass, because it allowed a rounding gap of 100 on every receipt, which suits rupiah and not euros. We fixed that afterwards; no result above changed. All other accepted numbers were right. A bill whose printed total is wrong went to a person, and a marks sheet and a railway timetable got nothing but abstains. What happened with each: [the first five](EVALUATION.md#five-documents-nobody-had-used), [the last eight](EVALUATION.md#eight-more-pages-and-the-gst-bill). Ready in about 12 minutes, then 2 to 37 seconds a page.

To ask Patram about every test page again, fetch the photos first (about 1.1 GB):

```bash
python scripts/build_sets.py && python scripts/build_new_line.py && python scripts/build_india.py && python scripts/build_version2.py && python scripts/build_receipts.py && python scripts/make_stress.py
python evaluate.py --live
```

## Credits and licences

- The code here is under the [Apache License 2.0](LICENSE).
- Reading is done by BharatGen Patram 1.5 7B, Apache 2.0, Copyright 2026 BharatGen Technology Foundation. Its weights are not in this repo and were not changed. BharatGen did not make or check Pakka.
- Label pages: [openfoodfacts/nutrient-detection-layout](https://huggingface.co/datasets/openfoodfacts/nutrient-detection-layout), CC BY-SA 3.0. Our corrected answers in `data/sets` for these pages carry the same licence.
- All other packets, and the photos in `docs/img`: [Open Food Facts](https://world.openfoodfacts.org) contributors, CC BY-SA, cropped and made smaller. What its database held, in `data/database`: Open Database License.
- Receipts: [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2), CC BY 4.0.
- The bills and the marks sheet in `data/bills` were made by us, with invented names and numbers.
