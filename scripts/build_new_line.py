"""The second line set: packets from the public Open Food Facts table, not from the benchmark. Writes data/sets/line2.jsonl.

  python scripts/build_new_line.py                 fetch the photos named in data/sets/line2_picks.csv and write the set
  python scripts/build_new_line.py candidates <n>  how the candidates were picked, before any Patram run: the first n English pages

Packets are taken in the order of a hash of the barcode, from the whole public table, if they have a nutrition picture. We keep the photo that picture
was cut from, because the benchmark also uses whole photos. An English page is one with
at least three of the benchmark's English label words in Open Food Facts' own machine-read text, the same rule as in build_sets.py.
No packet from the benchmark or from our Indian list can come in, whatever set it is in there and whether we used it or not.
"""
import csv, hashlib, json, pathlib, re, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

import duckdb

from build_india import HEAD, ROOT, write_set
from build_sets import CACHE, ENGLISH

TABLE = "https://huggingface.co/datasets/openfoodfacts/product-database/resolve/main/food.parquet"


def get(url, tries=3):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=HEAD), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return None
        except OSError:
            pass
        time.sleep(2 ** i)
    return None


def taken():
    """Barcodes that may not come in, without leading zeros."""
    used = {r[0] for r in duckdb.sql(f"select distinct meta.barcode from read_parquet('{CACHE}/nutr_*.parquet')").fetchall()}
    with open(ROOT / "data/sets/india_picks.csv", newline="") as f:
        used |= {r["barcode"] for r in csv.DictReader(f)}
    return {c.lstrip("0") for c in used}


SITE, MIRROR = "https://images.openfoodfacts.org/images/products/", "https://openfoodfacts-images.s3.eu-west-3.amazonaws.com/data/"  # the mirror is meant for bulk downloads


def photo_url(code, number, host=MIRROR):
    code = code.zfill(13)
    return f"{host}{code[:3]}/{code[3:6]}/{code[6:9]}/{code[9:]}/{number}"


def packets():
    """(barcode, language, photo number) of every packet with a nutrition picture, lowest hash first."""
    local = CACHE / "off_pictures.parquet"
    if not local.exists():
        with urllib.request.urlopen(urllib.request.Request(TABLE, method="HEAD", headers=HEAD)) as r:
            table = r.url  # the file server behind the link: asking the link again for every block is refused after a while
        con = duckdb.connect()
        con.execute("set allow_asterisks_in_http_paths = true")
        con.execute(f"""copy (select code, [{{'key': x.key, 'imgid': x.imgid}} for x in images if starts_with(x.key, 'nutrition_') and x.imgid is not null] pictures
                             from read_parquet('{table}')) to '{local}.part' (format parquet)""").fetchall()  # waits until the file is whole
        con.close()
        pathlib.Path(f"{local}.part").rename(local)
    used, out = taken(), []
    for code, pictures in duckdb.sql(f"select code, pictures from '{local}' where len(pictures) > 0").fetchall():
        if re.fullmatch(r"\d{8,13}", code) and code.lstrip("0") not in used:
            picture = min(pictures, key=lambda x: (x["key"] != "nutrition_en", x["key"]))
            out.append((code, picture["key"][-2:], picture["imgid"]))
    return sorted(out, key=lambda p: hashlib.sha1(p[0].encode()).hexdigest())


def english(found):
    code, _, number = found
    raw = get(photo_url(code, number, SITE) + ".json")
    if raw is None:
        return "no text"
    try:
        text = json.loads(raw)["responses"][0].get("fullTextAnnotation", {}).get("text", "")
    except (ValueError, KeyError, IndexError):
        return "no text"
    return "yes" if len(set(re.findall(r"[a-z]+", text.lower())) & ENGLISH) >= 3 else "no"


def candidates(how_many):
    kept, everyone = 0, packets()
    print(len(everyone), "packets with a nutrition picture")
    with ThreadPoolExecutor(6) as pool, open(CACHE / "line2_candidates.csv", "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["barcode", "language", "photo", "english"])
        for at in range(0, len(everyone), 60):
            for found, verdict in zip(everyone[at:at + 60], pool.map(english, everyone[at:at + 60])):
                out.writerow([*found, verdict])
                kept += verdict == "yes"
            f.flush()
            print(at + 60, "looked up,", kept, "English pages", flush=True)
            if kept >= how_many:
                return


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "candidates":
        candidates(int(sys.argv[2]))
    else:
        write_set("line2", "new")
