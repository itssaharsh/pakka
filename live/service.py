"""Patram on one graphics card at Modal that sleeps when nobody asks, for "Try your own photo" on the page.

  pip install modal && modal setup
  modal run live/service.py::weights       once: puts Patram's weights into this account's own storage
  modal workspace proxy-tokens create      once: the key that only the door has. Keep it as the secret "pakka-card", with the names CARD_KEY and CARD_SECRET
  modal deploy live/service.py             prints the address of the door. Write it into docs/live.js

Card is Patram's own server with the settings of scripts/start_patram.sh, and it opens to that key only. Door is the public part (live/door.py).
In the months that live/door.py gives to "box", Door asks the same server on an AWS machine instead. The secret "pakka-box" then has its BOX_URL, BOX_KEY, BOX_CERT and BOX_UNTIL.
Both are Modal Servers: a request goes straight to the running program and is not stored on the way, as it would be with a Modal Function.
"""
import hashlib, json, os, pathlib, ssl, subprocess, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

import modal

REPO, REVISION = "bharatgenai/Patram1.5-7B", "02bef1fe7f87ee19288aacca852a7314567e3d96"
HERE = pathlib.Path(__file__).resolve().parent.parent
app = modal.App("pakka-live")
model = modal.Volume.from_name("pakka-patram", create_if_missing=True)
cache = modal.Volume.from_name("pakka-cache", create_if_missing=True)  # compiled kernels, so that the card wakes faster
hours = modal.Volume.from_name("pakka-hours", create_if_missing=True)


class Book(dict):
    """How long the card was on, day by day, in a file: a Modal Dict forgets what nobody has read for a week."""
    file = pathlib.Path("/hours/book.json")

    def __init__(self):
        super().__init__(json.loads(self.file.read_text()) if self.file.exists() else {})

    def update(self, new):
        super().update(new)
        self.file.write_text(json.dumps(self))
        hours.commit()


# what vllm_patch/launch_vllm.sh of the model does before it starts the server, with the files in their place instead of mounted over it
PATCH = """
SITE=/usr/local/lib/python3.12/dist-packages/vllm
VLLM_SITE=$SITE python3 /model/vllm_patch/register_arch.py
cp /model/vllm_patch/patram15_vllm0.30.0_patched.py $SITE/model_executor/models/patram15.py
"""
SERVE = ("vllm serve /model --served-model-name patram --port 8000 --dtype bfloat16 --max-model-len 6000 --max-num-batched-tokens 4096 --max-num-seqs 4 --gpu-memory-utilization 0.92 "
         "--chat-template /model/vllm_patch/chat_template_trained.jinja --trust-remote-code --limit-mm-per-prompt").split() + ['{"image": 1, "video": 0}']


IMAGE = "vllm/vllm-openai:v0.30.0"
ENV = {"PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "HF_HUB_OFFLINE": "1", "VLLM_CACHE_ROOT": "/cache/vllm", "TRITON_CACHE_DIR": "/cache/triton", "TORCHINDUCTOR_CACHE_DIR": "/cache/inductor"}


# Modal looks for a program named python in the image
@app.server(image=modal.Image.from_registry(IMAGE).entrypoint([]).run_commands("ln -sf $(command -v python3) /usr/local/bin/python").env(ENV),
            gpu="A10", cpu=2, memory=16384, volumes={"/model": model, "/cache": cache}, port=8000, startup_timeout=900, scaledown_window=300)
class Card:
    @modal.enter()
    def start(self):
        subprocess.run(["bash", "-euc", PATCH], check=True)
        self.server = subprocess.Popen(SERVE)

    @modal.exit()
    def stop(self):
        self.server.terminate()


@app.server(image=modal.Image.debian_slim("3.12").pip_install("pillow==13.0.0", "pypdfium2==5.16.0")
            .add_local_dir(HERE / "pakka", "/root/pakka").add_local_dir(HERE / "live", "/root/live").add_local_file(HERE / "check.py", "/root/check.py"),
            cpu=1, memory=(1024, 4096), secrets=[modal.Secret.from_name("pakka-card"), modal.Secret.from_name("pakka-box")], volumes={"/hours": hours}, port=8000, scaledown_window=120, unauthenticated=True)
class Door:
    @modal.enter()
    def start(self):
        from live.door import MONTHS, door
        from pakka.patram import Server
        # shortcut: chosen when the door starts, and it restarts after two idle minutes; choose for each photo if a month may change during a visit
        if MONTHS.get(time.strftime("%Y-%m", time.gmtime())) == "box":
            url, key, trust = os.environ["BOX_URL"], [("Authorization", "Bearer " + os.environ["BOX_KEY"])], ssl.create_default_context(cadata=os.environ["BOX_CERT"])
            trust.check_hostname = False  # the box has a new address each time, and nothing but its own certificate is trusted
        else:
            url, key, trust = Card.get_url(), [("Modal-Key", os.environ["CARD_KEY"]), ("Modal-Secret", os.environ["CARD_SECRET"])], ssl.create_default_context()
        opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=trust))
        opener.addheaders = key
        urllib.request.install_opener(opener)  # pakka/patram.py then sends the key with every question
        patram = Server(url)
        patram.tries = 1
        self.server = door(patram, Book())
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    @modal.exit()
    def stop(self):
        self.server.shutdown()


@app.function(image=modal.Image.debian_slim("3.12"), volumes={"/model": model}, timeout=3600, cpu=4)
def fetch(files):
    """files: [(path, bytes or a link that works for an hour, sha256 or None)]"""
    def one(path, source, sha):
        to, seen = pathlib.Path("/model", path), hashlib.sha256()
        to.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(source, bytes):
            return to.write_bytes(source)
        with urllib.request.urlopen(source, timeout=600) as r, open(to, "wb") as f:
            while part := r.read(1 << 24):
                seen.update(part)
                f.write(part)
        if seen.hexdigest() != sha:
            raise RuntimeError(f"{path} did not arrive whole")
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda f: one(*f), files))
    model.commit()
    return len(files)


class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None


@app.local_entrypoint()
def weights():
    """The Hugging Face token stays on this computer, in memory. Modal gets links to the big files that stop working after about an hour, and the small files themselves."""
    token = os.environ.get("HF_TOKEN") or pathlib.Path("~/.cache/huggingface/token").expanduser().read_text().strip()

    def get(url, *handlers):
        return urllib.request.build_opener(*handlers).open(urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"}), timeout=60)
    files = []
    for f in json.load(get(f"https://huggingface.co/api/models/{REPO}/tree/{REVISION}?recursive=true")):
        if f["type"] == "file":
            url = f"https://huggingface.co/{REPO}/resolve/{REVISION}/{f['path']}"
            if "lfs" not in f:
                files.append((f["path"], get(url).read(), None))
                continue
            try:
                get(url, Stay)
            except urllib.error.HTTPError as e:
                if e.code != 302:
                    raise
                files.append((f["path"], e.headers["Location"], f["lfs"]["oid"]))
    print(f"{fetch.remote(files)} files are in the storage")
