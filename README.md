# Pakka

![The page: a packet that prints 2.7 g of fibre, typed as 27 g in the database](results/page.png)

**31 food packets have a wrong number in Open Food Facts, a public database that volunteers fill in. Pakka found them:** it accepted a number from the photo, the database held another one, and the packet in the database's own photo prints ours. 61 values in all, such as 2.7 g of fibre typed as 27 g. The typed entry is wrong, not the packet. This is a use of Pakka, not a test result.

Pakka is for the person who types labels into a food database or a shop. BharatGen Patram 1.5 7B reads the nutrition table. Pakka marks every number **accept**, **send for review** with the reason, or **abstain** because it is not printed or cannot be read.

- On 158 test packets, 2.2% of what Pakka (version 1) accepts is wrong. If Patram's own confidence picks as many values, 9.6% is wrong.
- On 129 new Indian packets Patram alone is wrong in 39.8% of its answers, Pakka (version 2) in 3.3% of what it accepts. It accepts about half of the printed values there. Version 2 adds two rules, so its numbers come only from packets nobody had opened.
- We aimed at 1% and missed it.

**See it:** [itssaharsh.github.io/pakka](https://itssaharsh.github.io/pakka/) shows 15 packets and receipts with every reading Patram gave, the failures too, and all 31 finds with photo. After cloning, open `docs/index.html`. The right answers were made by AI agents. No person has checked them.

## How it decides

1. Ask Patram for the table twice, the second time from the last row up and with the columns swapped.
2. Let the packet check itself: calories follow from fat, carbohydrate and protein, kJ match kcal, a part is not more than its whole, the two columns keep one ratio. These sums are known; Open Food Facts itself flags saturated fat above fat. Using them to decide which of Patram's answers need a person is our part.
3. If a sum fails or the two readings differ, cut that part out, enlarge it, and read again.
4. Ask what each column is for. This catches the error that no sum can see: right numbers in the wrong column.

Without step 4, 15.8% of what Pakka accepts on the new Indian packets would be wrong, not 3.3%. We measured this afterwards, from the same answers.

![Wrong answers against answers accepted, on the 158 test packets, version 1](results/heldout.png)

The chart shows version 1. *Test packets* are packets we never used to build or tune anything. *Patram's own confidence* is how likely Patram found the least certain piece of a number it wrote. All results, both versions, and what failed: [EVALUATION.md](EVALUATION.md).

## Try it without a graphics card

Python 3.12.

```bash
pip install -r requirements.txt
export PYTHONPATH=.
python check.py --saved india-8906101090105     # one page from Patram's saved answers: right numbers, wrong column
python evaluate.py                              # every result, from saved answers, in about half a minute
python scripts/database_check.py                # the finds, and what we left out and why
python -m pytest -q
```

## Your own photo

You need an NVIDIA card with 24 GB (we used an A10G and an L4), Docker with the [NVIDIA container toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/), and 45 GB of disk.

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
python check.py photo.jpg                       # a nutrition table
python check.py --receipt photo.jpg             # a shop receipt
```

A number for a person comes with every reading Patram gave. On any other kind of page nothing is accepted, because Pakka knows no sums for it.

We tried this on a new graphics card with five documents nobody had used. Ready in 11 minutes, about half a minute for a nutrition table. Pakka accepted 8 numbers, all right; on one clear Spanish label it accepted none, and on a railway timetable it said that it knows no sums for this page. [What happened with each](EVALUATION.md#five-documents-nobody-had-used).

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
