# Pakka

Pakka reads the nutrition table on a food packet with [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B) and tells you which numbers you can use without checking. Every value comes back with one status:

- **accept**: use it.
- **send for review**: a person should look, and here is why.
- **abstain**: not printed on this packet, or it cannot be read.

Patram does all the reading. Plain code then decides how far to trust each number: do two ways of asking agree, do the packet's own sums add up, and does a second, enlarged look show the same thing.

**State on 24 December 2026: the second check passed, and the final test is running.** Our first check failed: on 238 tuning pages Pakka accepted 82.8% of the values with 4.2% wrong, and our promise is at most 1%. Patram had filled columns without knowing what they are for. We now ask it for the printed headings as well. On 350 new packets Pakka accepts 81.2% with 0.66% wrong (upper limit just under 1%), where Patram alone is wrong in 11.5% of its answers. The whole story is in [EVALUATION.md](EVALUATION.md) under "Changes". Patram's raw answers are in `reads/`.

## Try it

Python 3.12. Patram needs a graphics card with about 24 GB.

```bash
pip install -r requirements.txt
export PYTHONPATH=.

# 1. fetch the photos (about 1.1 GB) and build the same test pages
python scripts/build_sets.py && python scripts/build_new_line.py && python scripts/build_india.py && python scripts/build_receipts.py && python scripts/make_stress.py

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
- New line set and Indian packets: photos from [Open Food Facts](https://world.openfoodfacts.org), CC BY-SA; its database is under the Open Database License.
- Receipts: [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2), CC BY 4.0.
- No photos are stored in this repo. The scripts fetch them from their sources.
