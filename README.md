# Pakka

Pakka reads the nutrition table on a food packet with [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B) and tells you which numbers you can use without checking. Every value comes back with one status:

- **accept**: use it.
- **send for review**: a person should look, and here is why.
- **abstain**: not printed on this packet, or it cannot be read.

Patram does all the reading. Plain code then decides how far to trust each number: do two ways of asking agree, do the packet's own sums add up, and does a second, enlarged look show the same thing.

## What came out

**On 158 packets nobody had tuned on, Patram alone is wrong in 11.1% of its answers. Of the answers Pakka accepts, 2.2% are wrong. We had promised 1%, so we missed our own mark.** Pakka accepts 78.7% of the printed values and sends the rest to a person.

| Final set, run once | Patram alone, wrong | Pakka, wrong among accepted (95% range) | Printed values accepted |
|---|---|---|---|
| Held-out packets, 158 | 11.1% | **2.2%** (0.5 to 4.8) | 78.7% |
| Benchmark test half, 43 | 9.0% | 0 of 392 | 87.1% |
| Indian packets, 106 | 33.0% | **11.7%** (6.3 to 17.8) | 66.2% |
| Blurred, cut, stamped and other damaged copies, 256 | 24.7% | 2.5% (1.4 to 3.8) | 65.0% |
| Shop receipts, 100, nothing learned again | 15.0% | 2.7% (1.1 to 4.7) | 74.1% |

**Do not rely on it for Indian packets yet.** Most errors there come from 7 packets where Patram returned an empty table and Pakka believed it.

![Wrong answers against answers accepted, held-out packets](results/heldout.png)

Our first check, on other pages, failed with 4.2% wrong. What that taught us, where Pakka fails now, and how the right answers were checked is in [EVALUATION.md](EVALUATION.md). Patram's raw answers are in `reads/`.

### Version 2, on 237 other new packets

We then wrote two rules for the two faults we had found: do not believe an empty table when the column headings show numbers, and send a column to a person when nothing says what amount it is for. Rules, accept line and right answers were committed first. Patram then read the new packets once.

| New packets | Patram alone, wrong | Version 1, wrong among accepted | Version 2, wrong among accepted (95% range) | Accepted, version 1 and 2 |
|---|---|---|---|---|
| Indian, 129 | 39.8% | 14.5% | **3.3%** (0.6 to 7.6) | 62.7%, 51.9% |
| Others, 108 | 10.4% | 2.0% | **0.7%** (0.0 to 1.7) | 80.7%, 68.5% |

**Indian packets are still above 1%, and only about half of their printed values are accepted.** `check.py` uses version 2.

## Try it

Python 3.12. Patram needs a graphics card with about 24 GB.

```bash
pip install -r requirements.txt
export PYTHONPATH=.

# 1. fetch the photos (about 1.1 GB) and build the same test pages
python scripts/build_sets.py && python scripts/build_new_line.py && python scripts/build_india.py && python scripts/build_version2.py && python scripts/build_receipts.py && python scripts/make_stress.py

# 2. start Patram as its own page shows (vllm_patch/launch_vllm.sh), then
export PATRAM_URL=http://localhost:8000
python check.py photo.jpg          # one photo of your own
python evaluate.py --live          # ask Patram about every test page again and print the results
```

`python evaluate.py` alone prints the results from Patram's saved answers and needs no graphics card. `python -m pytest` runs the tests.

## Credits and licences

- The code here is under the [Apache License 2.0](LICENSE).
- Reading is done by BharatGen Patram 1.5 7B, Apache 2.0, Copyright 2026 BharatGen Technology Foundation. Its weights are not in this repo and were not changed. BharatGen did not make or check Pakka.
- Label pages: [openfoodfacts/nutrient-detection-layout](https://huggingface.co/datasets/openfoodfacts/nutrient-detection-layout), CC BY-SA 3.0. Our corrected answers in `data/sets` for these pages carry the same licence.
- New line set, Indian packets and the packets for version 2: photos from [Open Food Facts](https://world.openfoodfacts.org), CC BY-SA; its database is under the Open Database License.
- Receipts: [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2), CC BY 4.0.
- No photos are stored in this repo. The scripts fetch them from their sources.
