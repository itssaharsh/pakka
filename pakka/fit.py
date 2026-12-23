"""Learn the trust weights on the 'fit' pages, then set the accept line on the 'line' pages. Never touches a final page."""
import random

from pakka.decide import FEATURES, decide, signals, trust
from pakka.score import ACCEPT, judge, rates
from pakka.values import same

PROMISE = 0.01  # wrong among accepted, upper 95% limit


def fit_weights(pages, reads):
    from sklearn.linear_model import LogisticRegression
    x, y = [], []
    for p in pages:
        first, second = reads[p["page"]]["first"], reads[p["page"]]["second"]
        for c, f in signals(first, second)[0].items():
            if c in p["cells"]:
                x.append(f)
                y.append(same(first[c]["value"], p["truth"][c]))
    if len(set(y)) < 2:
        raise SystemExit("cannot learn trust: every reading is right, or every reading is wrong")
    model = LogisticRegression(fit_intercept=False, max_iter=1000).fit(x, y)
    return [round(float(w), 4) for w in model.coef_[0]]


def binomial_upper(wrong, n, level=0.95):
    """Clopper-Pearson: the largest true rate that would still show this few wrong 5% of the time."""
    from scipy.stats import beta
    return 1.0 if wrong >= n else float(beta.ppf(level, wrong + 1, n - wrong))


def choose_line(pages, reads, weights, rounds=1000):
    """Walk from strict to loose and stop at the first cut-off whose upper limit breaks the promise.
    The limit is the larger of the plain binomial one and one that redraws whole pages."""
    trusts = sorted({round(trust(f, weights), 3) for p in pages for f in signals(reads[p["page"]]["first"], reads[p["page"]]["second"])[0].values()}, reverse=True)
    steps = trusts[:: max(1, len(trusts) // 150)]
    rng = random.Random(0)
    draws = [rng.choices(range(len(pages)), k=len(pages)) for _ in range(rounds)]
    best = None
    for line in steps:
        per_page = []
        for p in pages:
            a = decide(reads[p["page"]]["first"], reads[p["page"]]["second"], {"weights": weights, "line": line})
            r = rates([judge(a[c], p["truth"][c]) for c in p["cells"]])
            per_page.append((r["silent"], r["alone"] - r["empty_ok"], r["accepted"]))
        wrong, shown = sum(s for s, _, _ in per_page), sum(n for _, n, _ in per_page)
        if sum(n for *_, n in per_page) < 100:
            continue  # too few answers to say anything yet
        redrawn = sorted(sum(per_page[i][0] for i in d) / max(1, sum(per_page[i][1] for i in d)) for d in draws)
        upper = max(binomial_upper(wrong, shown), redrawn[int(0.95 * rounds)])
        if upper > PROMISE:
            break
        best = {"line": line, "upper_limit": round(upper, 5), "wrong": wrong, "answers": shown}
    return best or {"line": 1.01, "upper_limit": None, "wrong": 0, "answers": 0}  # the promise cannot be kept: accept nothing


def freeze(fit_pages, fit_reads, line_pages, line_reads):
    weights = fit_weights(fit_pages, fit_reads)
    return {"features": FEATURES, "weights": weights, "promise": PROMISE, **choose_line(line_pages, line_reads, weights)}
