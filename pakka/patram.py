"""Ask Patram 1.5 about a page and keep its raw answers.

  PATRAM_URL=http://localhost:8000   use a running vLLM server (the model's own vllm_patch/launch_vllm.sh starts one)
  PATRAM_MODEL=<folder or Hub id>    otherwise load the model here with Transformers, on a graphics card

  python -m pakka.patram fit line stress_tune india_tune receipts_tune      collect answers for the tuning pages into reads/
"""
import argparse, base64, importlib.util, io, json, os, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageOps

from pakka import food
from pakka.data import CALLS, FINAL, LAST, NEW, ROOT, form_of, load_pages, parse_answers
from pakka.decide import FROZEN, FROZEN2, disputed

MODEL = "bharatgenai/Patram1.5-7B"
MOST_TOKENS = 900


def pieces(image):
    """Three overlapping cuts of the page, enlarged up to twice. A very wide strip is cut along its width."""
    w, h = image.size
    out = []
    for at in (0, 0.275, 0.55):
        box = (int(at * w), 0, int((at + 0.45) * w), h) if w > 2.5 * h else (0, int(at * h), w, int((at + 0.45) * h))
        cut = image.crop(box)
        scale = min(2.0, 2000 / max(cut.size))
        out.append(cut.resize((max(1, round(cut.width * scale)), max(1, round(cut.height * scale))), Image.LANCZOS))
    return out


def read_page(ask, image, calls=CALLS, form=food):
    """Every raw answer for one page. The second look happens only where the page's own sums fail or the two ways of asking disagree."""
    answers = [{"call": c, **ask(image, form.PROMPTS[c])} for c in calls]
    cells = disputed(parse_answers(answers, form))
    if cells:
        answers += [{"call": f"look{i}", **ask(cut, form.look_prompt(cells))} for i, cut in enumerate(pieces(image), 1)]
    if "headings" in form.PROMPTS:  # asked last, so it never sets off a second look
        answers.append({"call": "headings", **ask(image, form.PROMPTS["headings"])})
    return answers


def open_photo(path):
    """A photo, or the first page of a PDF drawn at 200 dots per inch."""
    with open(path, "rb") as f:
        start = f.read(1024)
    if b"%PDF-" not in start:
        return ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    import pypdfium2
    try:
        pdf = pypdfium2.PdfDocument(path)
        if len(pdf) > 1:
            print(f"Only the first of {len(pdf)} pages is read.", file=sys.stderr)
        return pdf[0].render(scale=200 / 72).to_pil().convert("RGB")
    except pypdfium2.PdfiumError as e:
        raise OSError(f"{path}: {e}") from e


class Server:
    """A vLLM server on this machine, or at the end of a tunnel."""
    many = 3  # pages at once: what a 24 GB card can hold, so that it keeps each picture for all its questions
    tries = 60  # vLLM can stop in the middle of a set and needs some minutes to come back

    def __init__(self, url):
        self.url = url.rstrip("/") + "/v1/chat/completions"

    def answers(self):
        """Is it there? Asked before a single photo, so that nobody waits ten minutes for a server that was never started."""
        try:
            with urllib.request.urlopen(self.url.replace("chat/completions", "models"), timeout=10) as r:
                return r.status == 200
        except OSError:
            return False

    def ask(self, image, prompt):
        jpg = io.BytesIO()
        image.save(jpg, "JPEG", quality=95)
        body = {"model": "patram", "temperature": 0, "max_tokens": MOST_TOKENS, "logprobs": True, "messages": [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(jpg.getvalue()).decode()}},
            {"type": "text", "text": prompt}]}]}
        request = urllib.request.Request(self.url, json.dumps(body).encode(), {"Content-Type": "application/json"})
        for left in range(self.tries, -1, -1):
            try:
                with urllib.request.urlopen(request, timeout=600) as r:
                    choice = json.load(r)["choices"][0]
                break
            except OSError as e:
                if not left or getattr(e, "code", 500) < 500:
                    raise
                time.sleep(10)
        return {"text": choice["message"]["content"], "tokens": [[t["token"], round(t["logprob"], 5)] for t in choice["logprobs"]["content"]]}


class Local:
    """The model loaded here, one question at a time, the way its own page shows."""
    many = 1

    def __init__(self, name):
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor
        self.torch = torch
        self.processor = AutoProcessor.from_pretrained(name, trust_remote_code=True)
        self.model = AutoModelForImageTextToText.from_pretrained(name, trust_remote_code=True, torch_dtype=torch.bfloat16, device_map="auto").eval()

    def ask(self, image, prompt):
        message = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}]
        text = self.processor.tokenizer.apply_chat_template(message, tokenize=False, add_generation_prompt=True)
        inputs = self.processor(text=text, images=[image], return_tensors="pt").to(self.model.device)
        with self.torch.inference_mode():
            out = self.model.generate(**inputs, max_new_tokens=MOST_TOKENS, do_sample=False, return_dict_in_generate=True, output_logits=True)
        ids, tokens, text = out.sequences[0, inputs["input_ids"].shape[1]:].tolist(), [], ""
        for i, (token, logits) in enumerate(zip(ids, out.logits), 1):
            longer = self.processor.tokenizer.decode(ids[:i], skip_special_tokens=True)
            tokens.append([longer[len(text):], round(float(logits[0].float().log_softmax(-1)[token]), 5)])
            text = longer
        return {"text": text, "tokens": tokens}


def reader(now=False):
    """now: somebody is waiting for one photo, so say at once what is missing."""
    url = os.environ.get("PATRAM_URL")
    if not url and now and not importlib.util.find_spec("torch"):
        raise SystemExit("Patram is not running here. Start its server and set PATRAM_URL (README, \"Your own photo\"), or look at a saved page: python check.py --saved off-0016000275294-2")
    if not url:
        return Local(os.environ.get("PATRAM_MODEL", MODEL))
    server = Server(url)
    if now:
        server.tries = 1
        if not server.answers():
            raise SystemExit(f"No Patram server answers at {url}. It needs 3 to 6 minutes after its start. README, \"Your own photo\", says how to start it.")
    return server


def photo_of(page):
    return ROOT / ("data/stress" if "__" in page else "data/cache/images") / f"{page}.jpg"


def collect(name, folder, patram, pages=None):
    """Ask about every page of a set and add the raw answers to <folder>/<name>.jsonl. Pages already there are skipped."""
    if name in FINAL and not FROZEN.exists() or name in NEW and not FROZEN2.exists():
        raise SystemExit(f"{name} is a final set. It stays closed until the accept line is frozen.")
    folder.mkdir(parents=True, exist_ok=True)
    path, lock, failed, read = folder / f"{name}.jsonl", threading.Lock(), [], []
    done = {json.loads(line)["page"] for line in open(path)} if path.exists() else set()
    todo = [p["page"] for p in pages or load_pages(name) if p["page"] not in done]

    def one(page):
        try:
            answers = read_page(patram.ask, open_photo(photo_of(page)), CALLS if name in FINAL | NEW | LAST or name.startswith("line") else CALLS[1:], form_of(name))
        except Exception as e:  # one bad page must not lose the rest; it counts as "cannot be read" in the results
            failed.append(page)
            print(f"  {page}: {type(e).__name__}: {str(e)[:200]}", flush=True)
            return
        with lock, open(path, "a") as f:
            f.writelines(json.dumps({"page": page, **a}, ensure_ascii=False) + "\n" for a in answers)
            read.append(page)
            if len(read) % 10 == 0:
                print(f"  {name}: {len(read)} of {len(todo)}", flush=True)

    with ThreadPoolExecutor(patram.many) as pool:
        list(pool.map(one, todo))
    print(f"{name}: {len(todo) - len(failed)} pages read, {len(done)} already there, {len(failed)} failed")
    return failed


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sets", nargs="+")
    ap.add_argument("--first", type=int, help="only the first few pages, to try things out")
    args = ap.parse_args()
    patram = reader()
    for s in args.sets:
        collect(s, ROOT / "reads", patram, load_pages(s)[:args.first])
