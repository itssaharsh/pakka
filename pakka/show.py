"""Pakka's answers for one page as HTML. The saved packets on docs/index.html and a visitor's own photo (live/) are shown by the same code."""
import html
from collections import Counter, defaultdict

from pakka.values import Value

STATUS = {"accept": "accept", "review": "send for review", "abstain": "abstain"}


def e(x):
    return html.escape(str(x))


def said(v):
    return str(Value(*v)).replace(" money", "").replace("0 trace", "trace")


def grouped(readings):
    """Every reading Patram gave, equal ones together: "8.02 g x3, 31.63 g x2"."""
    n = Counter(value.replace(" money", "") for _, value, _ in readings)
    return ", ".join(f"<b>{e(v)}</b>{f' ×{k}' if k > 1 else ''}" for v, k in n.most_common())


def label(cell):
    n, _, column = cell.partition("|")
    if n in ("cgst", "sgst", "igst"):
        return n.upper()
    return n.replace("_", " ").replace("kj", "kJ") + {"100g": ", per 100", "serving": ", per serving", "": ""}[column]


def table(rows, last=None):
    """rows: [(cell, readings, printed)]. last: the heading over what is printed, for a page whose right answers are known."""
    def end(p):
        return f"<td>{e(said(p)) if p else 'not printed'}</td>" if last else ""
    body = "".join(f"<tr><th>{e(label(c))}</th><td>{grouped(r) or 'nothing'}</td>{end(p)}</tr>" for c, r, p in rows)
    return f'<table><tr><td></td><td>Patram read</td>{f"<td>{last}</td>" if last else ""}</tr>{body}</table>'


def answers(out, readings, truth=None, silent=()):
    """What a person should look at first, then what Pakka accepts, then the values without a number.
    truth: {cell: what is printed}, where that is known. silent: the cells Pakka got wrong without a warning."""
    last = "on the packet" if truth else None
    wrong, review, ok, absent = defaultdict(list), defaultdict(list), [], []
    for c, a in out.items():
        line = (c, readings[c], truth and truth[c])
        if c in silent:
            wrong[a["status"]].append(line)
        elif a["status"] == "accept":
            ok.append(line if truth else (c, [(None, said(a["value"]), None)], None))
        elif a["reason"] == "not printed":
            absent.append(label(c))
        else:
            review[a["status"], a["reason"]].append(line)
    parts, bare = [f'<div class="wrong"><p><i>{"accept" if s == "accept" else "said “not printed”"}</i> and wrong</p>{table(rows, last)}</div>' for s, rows in wrong.items()], []
    for (status, why), rows in sorted(review.items(), key=lambda x: not any(r for _, r, _ in x[1])):  # reasons with readings to look at come first
        seen = [r for r in rows if any(v != "unclear" for _, v, _ in r[1])]
        blank = [label(c) for c, r, _ in rows if not any(v != "unclear" for _, v, _ in r)]
        if seen:
            parts.append(f'<div class="{status}"><p><i>{STATUS[status]}</i> {e(why)}</p>{table(seen, last)}</div>')
        if blank:
            bare.append((len(blank), f'<p class="none {status}"><i>{STATUS[status]}</i> {e(why)}: {e("; ".join(blank))}</p>'))
    if ok:
        parts.append(f'<details{"" if parts and truth else " open"} class="accept"><summary><i>accept</i> {len(ok)} values</summary>{table(ok, last)}</details>')
    if absent:
        bare.append((len(absent), f'<p class="none abstain"><i>abstain</i> not printed: {e("; ".join(absent))}</p>'))
    if bare:
        parts.append(f'<details><summary>{sum(n for n, _ in bare)} values without a number</summary>{"".join(b for _, b in bare)}</details>')
    return "".join(parts)
