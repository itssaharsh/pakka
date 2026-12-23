"""Learn the trust weights on the tuning pages ('fit' and 'line'), then set the accept line on the new 'line2' pages. Never touches a final page.

  python -m pakka.fit      from the answers in reads/, write pakka/frozen.json and say what each signal is worth
  python -m pakka.fit 2    version 2: the same weights, and the line set again on every opened page that did not teach them, into pakka/frozen2.json
"""
import json, math, random, sys

from pakka.data import load_pages, load_reads
from pakka.decide import FEATURES, FROZEN, FROZEN2, by_token_probability, decide, signals, trust
from pakka.score import ACCEPT, count, judge
from pakka.values import same

PROMISE = 0.01  # wrong among accepted, upper 95% limit
MARGIN = 0.008  # version 2: its rules were made from the pages that set its line, so the limit there is stricter than the promise
LIMITS = (PROMISE, 0.02, 0.03, 0.05)  # if 1% cannot be kept: the smallest that can, as EVALUATION.md says
SIGNALS = {"token probability": ["token_probability"], "two ways of asking": ["second_reading_agrees", "page_agreement"],
           "the packet's own sums": ["backed_once", "backed_twice", "breaks_a_rule"], "the second look": ["look_agrees", "look_differs"]}


def fit_weights(pages, reads, without=()):
    from sklearn.linear_model import LogisticRegression
    x, y = [], []
    for p in pages:
        r = reads[p["page"]]
        for c, f in signals(r)[0].items():
            if c in p["cells"]:
                x.append([0.0 if name in without else v for name, v in zip(FEATURES, f)])
                y.append(same(r["first"][c]["value"], p["truth"][c]))
    if len(set(y)) < 2:
        raise SystemExit("cannot learn trust: every reading is right, or every reading is wrong")
    model = LogisticRegression(fit_intercept=False, max_iter=1000).fit(x, y)
    return [round(float(w), 4) for w in model.coef_[0]]


def binomial_upper(wrong, n, level=0.95):
    """Clopper-Pearson: the largest true rate that would still show this few wrong 5% of the time."""
    from scipy.stats import beta
    return 1.0 if wrong >= n else float(beta.ppf(level, wrong + 1, n - wrong))


def redraws(pages, rounds=1000):
    rng = random.Random(0)
    return [rng.choices(range(len(pages)), k=len(pages)) for _ in range(rounds)]


def upper_limit(per_page, draws):
    """Upper 95% limit of wrong among accepted, from (wrong, answers) of each page: the larger of the plain binomial one and one that redraws whole pages."""
    redrawn = sorted(sum(per_page[i][0] for i in d) / max(1, sum(per_page[i][1] for i in d)) for d in draws)
    return max(binomial_upper(sum(p[0] for p in per_page), sum(p[1] for p in per_page)), redrawn[int(0.95 * len(draws))])


def choose_line(pages, reads, weights, method=decide, promise=PROMISE, **how):
    """The loosest cut-off whose upper limit still keeps the promise."""
    trusts = sorted({math.floor(1000 * trust(f, weights)) / 1000 for p in pages for f in signals(reads[p["page"]])[0].values()}, reverse=True)
    steps = trusts[:: max(1, len(trusts) // 150)]
    draws = redraws(pages)
    judged, printed, best = [], sum(p["truth"][c] is not None for p in pages for c in p["cells"]), None
    for p in pages:  # with the line at 0 every value that could ever be accepted is; None marks answers the line does not touch
        a = method(reads[p["page"]], {"weights": weights, "line": 0.0, **how})
        judged.append([(a[c]["trust"] if a[c]["status"] == ACCEPT else None, judge(a[c], p["truth"][c])) for c in p["cells"]])
    for line in steps:
        per_page = []
        for page in judged:
            r = count([j for t, j in page if t is None or t >= line])
            per_page.append((r["silent"], r["alone"] - r["empty_ok"], r["printed_accepted"]))
        wrong, shown, accepted = map(sum, zip(*per_page))
        if accepted < 100 or binomial_upper(wrong, shown) > promise:
            continue
        upper = upper_limit(per_page, draws)
        if upper > promise:
            continue
        best = {"line": line, "upper_limit": round(upper, 5), "wrong": wrong, "answers": shown, "accepted_share": round(accepted / printed, 4)}
    return best or {"line": 1.01, "upper_limit": None, "wrong": 0, "answers": 0, "accepted_share": 0.0}  # the promise cannot be kept: accept nothing


def freeze(fit_pages, fit_reads, line_pages, line_reads):
    """Everything together, and the same again with one signal switched off, so nothing is left to choose once the final pages are open."""
    def one(without=(), method=decide, **how):
        weights = fit_weights(fit_pages, fit_reads, without)
        return {"weights": weights, **how, **choose_line(line_pages, line_reads, weights, method, promise, **how)}
    for promise in LIMITS:
        ours = one()
        if ours["answers"]:
            break
    else:
        raise SystemExit("not even the loosest limit can be kept on the line pages: nothing is frozen")
    return {"features": FEATURES, "promise": promise, **ours, "without": {name: one(features, **({"rules": False} if "breaks_a_rule" in features else {})) for name, features in SIGNALS.items()},
            "probability_only": one([f for f in FEATURES if f not in ("bias", "token_probability")], by_token_probability)}


def second():
    if FROZEN2.exists():
        raise SystemExit(f"{FROZEN2} is already there. The line is set once.")
    pages, reads = [], {}
    for name in ("line2", "heldout", "bench_test", "india"):
        some = load_pages(name)
        pages += some
        reads |= load_reads(name, some)
    weights = json.loads(FROZEN.read_text())["weights"]
    frozen = {"version": 2, "features": FEATURES, "promise": PROMISE, "limit_here": MARGIN, "weights": weights, **choose_line(pages, reads, weights, promise=MARGIN, version=2)}
    if not frozen["answers"]:
        raise SystemExit("the limit cannot be kept on the opened pages: nothing is frozen")
    FROZEN2.write_text(json.dumps(frozen, indent=1) + "\n")
    print(f"Accept line {frozen['line']}: {frozen['wrong']} wrong in {frozen['answers']} answers, {frozen['accepted_share']:.1%} accepted. Opened pages, so not a result.")


def main():
    if FROZEN.exists():
        raise SystemExit(f"{FROZEN} is already there. The line is set once.")
    sets = {name: load_pages(name) for name in ("fit", "line", "line2")}
    reads = {name: load_reads(name, pages) for name, pages in sets.items()}
    frozen = freeze(sets["fit"] + sets["line"], {**reads["fit"], **reads["line"]}, sets["line2"], reads["line2"])
    FROZEN.write_text(json.dumps(frozen, indent=1) + "\n")
    print(f"Limit kept: {frozen['promise']:.0%}" + ("" if frozen["promise"] == PROMISE else f". THE PROMISE OF {PROMISE:.0%} WAS NOT REACHED."))
    print(f"Accept line {frozen['line']}: {frozen['wrong']} wrong in {frozen['answers']} answers, {frozen['accepted_share']:.1%} of printed values accepted.")
    for name, f in frozen["without"].items():
        print(f"  without {name:22s} {f['accepted_share']:.1%} accepted under the same promise")


if __name__ == "__main__":
    second() if sys.argv[1:] == ["2"] else main()
