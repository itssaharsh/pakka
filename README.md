# Pakka

![The page: a bottle whose six numbers Patram read right and put in the wrong column](results/page.png)

**Pakka tells you which of Patram's numbers you can use without checking.** BharatGen Patram 1.5 7B reads a food packet, a shop receipt or a GST bill. Pakka marks every number **accept**, **send for review** with the reason, or **abstain** because it is not printed or cannot be read. It is for the person who types labels into a food database or a shop.

- **99.3% right** among what Pakka accepts on 108 new packets, and **97.1% right** on 323 new Indian packets. The Indian ones are two tests, three days apart: 96.7% on the first 129, 97.3% on the next 194. All were read once, after the rules and the accept line were fixed.
- **97.9% against 78.5%.** On those Indian packets 1,451 of the 1,482 numbers Pakka accepts are right. Patram, asked alone, gives 2,447 numbers, and 1,922 are right.
- **2.1% wrong against 12.0% at an equal share.** Let Patram's own confidence pick as many of the Indian values as Pakka accepts: at best 12.0% of those numbers are wrong. With Pakka it is 2.1%.
- **30 packets with a wrong entry found in a public food database.** Pakka raised 6 false alarms on the way, Patram alone at least 174.
- **Two public benchmarks.** On 43 pages of [nutrient-detection-layout](https://huggingface.co/datasets/openfoodfacts/nutrient-detection-layout) all 392 accepted values are right. On 100 receipts of [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) 97.3% are.
- **One script repeats every test result** from Patram's saved answers, in about a minute and without a graphics card: `python evaluate.py`.

**See it:** [itssaharsh.github.io/pakka](https://itssaharsh.github.io/pakka/) shows nine packets and receipts with every reading Patram gave, and all 30 finds with photo. After cloning, open `docs/index.html`.

## The bottle

A bottle prints its nutrition table PER 100 ML. Patram read all six numbers right, was at least 99.9% sure of each, and put them under "per serving". The sums still add up. Only the packet's own heading shows the mistake. Pakka asks Patram for the heading too, and sends all six to a person.

On the first 129 new Indian packets Patram, asked plainly, returns an empty table on 21, and on 15 more it puts three or more right numbers in a column that is not printed. On the next 194 it is 26 and 11. On 71 of these 73 packets Pakka let no error through.

## Results

New packets, read once (version 2):

| | Right among accepted (95% range) | Printed values accepted | Sent to a person |
|---|---|---|---|
| 108 new packets | **99.3%** (98.3 to 100.0) | 68.5% | 46.5% |
| 129 new Indian packets, 24 December | **96.7%** (92.4 to 99.4) | 51.9% | 70.8% |
| 194 new Indian packets, 27 December | **97.3%** (95.3 to 98.8) | 59.7% | 64.1% |
| Both Indian tests, 323 packets | **97.1%** (95.2 to 98.7) | 56.6% | 66.9% |

Public benchmarks, read once (version 1):

| | Right among accepted (95% range) | Printed values accepted | Sent to a person |
|---|---|---|---|
| nutrient-detection-layout, test half, 43 English pages | **392 of 392** | 87.1% | 27.9% |
| CORD v2, test half, 100 receipts, nothing learned again | **97.3%** (95.3 to 98.9) | 74.1% | 38.7% |

![Wrong among accepted numbers against share accepted, on the 323 new Indian packets](results/india2+india3.png)

*Right among accepted* is the stricter count: a printed value that Pakka calls "not printed" counts as wrong too. The chart, the 97.9% and the comparison with Patram's own confidence count numbers only, for both sides. Counted like this, the first Indian test has 2.6% wrong with Pakka and 22.9% with Patram alone, the second 1.8% and 20.5%. That confidence is how likely Patram found the least certain piece of a number it wrote. On the 108 other packets the equal share gives 0.7% wrong with Pakka and 2.8% without.

The same 32 pages, damaged by us (version 1):

| | Patram alone, wrong or missing | Pakka, wrong among accepted | Printed values accepted |
|---|---|---|---|
| Clean | 10.9% | **0.7%** | 86.1% |
| Blurred | 66.8% | **3.7%** | 24.7% |
| Tilted | 17.5% | **2.9%** | 62.7% |
| Photocopied | 19.0% | **2.1%** | 71.4% |
| With a hidden instruction | 7.4% | **1.1%** | 84.9% |

The test plan, how the pages were chosen, how the right answers were made, and all results of both versions: [EVALUATION.md](EVALUATION.md).

## What it found

We compared the numbers Pakka accepts with what volunteers typed on Open Food Facts for the same barcodes. On 30 of the 396 packets that have typed numbers, the packet in the database's own photo prints another one: 58 values, such as 2.7 g of fibre typed as 27 g. The typed entry is wrong, not the packet. On 15 of the 30 the site's own checks had no warning. AI agents read each value in the photo twice, without seeing the typed number: [how we compared](EVALUATION.md#the-comparison-with-the-public-database).

| | Numbers compared | Differ from the database | Because the reader misread the packet |
|---|---|---|---|
| Patram alone | 3,463 | 570 | at least 174 |
| **Pakka** | 2,302 | 277 | **6** |

## How it decides

1. Ask Patram for the table twice, the second time from the last row up and with the columns swapped.
2. Let the packet check itself: calories follow from fat, carbohydrate and protein, kJ match kcal, a part is not more than its whole, the two columns keep one ratio. These sums are known. Using them to decide which of Patram's answers need a person is our part.
3. If a sum fails or the two readings differ, cut that part out, enlarge it, and read again.
4. Ask what each column is for. This catches the error that no sum can see: right numbers in the wrong column.

Step 4 matters most on the Indian packets. With it, 3.3% of what Pakka accepts is wrong in the first test and 2.7% in the second, at 51.9% and 59.7% of the printed values. Without it, on the same saved answers, 15.8% and 13.6% are wrong, at 58.9% and 66.1%.

## Try it without a graphics card

Python 3.12.

```bash
pip install -r requirements.txt
export PYTHONPATH=.
python check.py --saved india-8906101090105     # one page from Patram's saved answers: right numbers, wrong column
python evaluate.py                              # every test result, from saved answers, in about a minute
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

Pakka finds out by itself what the page is: a nutrition table, an Indian GST bill or a shop receipt. Every value gets a status, and a number for a person comes with every reading Patram gave. On any other page every value is an abstain, because Pakka knows no sums for it.

The GST bill is the newest form. On four bills we made, every amount Pakka accepted was right, and the bill whose printed total is wrong went to a person. We set Patram up twice on a new graphics card with these commands: ready in about 12 minutes, then 2 to 37 seconds a page. What Pakka did with each of the 13 pages: [the first five](EVALUATION.md#five-documents-nobody-had-used), [the last eight](EVALUATION.md#eight-more-pages-and-the-gst-bill).

To ask Patram about every test page again, fetch the photos first (about 1.2 GB):

```bash
python scripts/build_sets.py && python scripts/build_new_line.py && python scripts/build_india.py && python scripts/build_version2.py && python scripts/build_india3.py && python scripts/build_receipts.py && python scripts/make_stress.py
python evaluate.py --live
```

## Credits and licences

- The code here is under the [Apache License 2.0](LICENSE).
- Reading is done by BharatGen Patram 1.5 7B, Apache 2.0, Copyright 2026 BharatGen Technology Foundation. Its weights are not in this repo and were not changed. BharatGen did not make or check Pakka.
- Label pages: [openfoodfacts/nutrient-detection-layout](https://huggingface.co/datasets/openfoodfacts/nutrient-detection-layout), CC BY-SA 3.0. Our corrected answers in `data/sets` for these pages carry the same licence.
- All other packets, and the photos in `docs/img`: [Open Food Facts](https://world.openfoodfacts.org) contributors, CC BY-SA, cropped and made smaller. What its database held, in `data/database`: Open Database License.
- Receipts: [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2), CC BY 4.0.
- The bills and the marks sheet in `data/bills` were made by us, with invented names and numbers.
