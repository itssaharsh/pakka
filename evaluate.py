"""Prints every number in the write-up and draws the main chart.

  python evaluate.py          use Patram's saved answers in reads/ (no graphics card needed)
  python evaluate.py --live   ask Patram about every final page again first (see pakka/patram.py for where it runs)
  python evaluate.py --stub   test the plumbing with a make-believe reader; the numbers mean nothing
  python evaluate.py --gate   the same table on the 'line2' pages, where the accept line was set
"""
import argparse, json, pathlib

from pakka.data import FINAL, LAST, NEW, ROOT, after_second_look, load_pages, load_reads
from pakka.decide import FROZEN, FROZEN2, by_token_probability, decide, simple
from pakka.fit import PROMISE, freeze, redraws, upper_limit
from pakka.score import count, curve, judge, with_ranges
from pakka.values import NUTRIENTS, same

TITLES = FINAL | NEW | LAST
CONFIDENCE = "Patram's own confidence"  # how likely it found the least certain piece of the number it wrote
QUESTIONS = ("plain", "first")  # the two ways of asking whose numbers that confidence could pick from


def methods(r, frozen):
    return {
        "Patram alone, always accepted": simple(r["plain"], lambda c: True),
        "Patram with its own 'unclear'": simple(r["first"], lambda c: True),
        "Two ways of asking agree": simple(r["first"], lambda c: same(r["first"][c]["value"], r["second"][c]["value"])),
        "Pakka (ours)": decide(r, frozen),
    }


def one_signal_off(r, frozen):
    return {f"without {name}": decide(r, f) for name, f in frozen["without"].items()}


def report(name, pages, reads, frozen, methods=methods):
    judged = {}
    for p in pages:
        for m, answers in methods(reads[p["page"]], frozen).items():
            judged.setdefault(m, {})[p["page"]] = [judge(answers[c], p["truth"][c]) for c in p["cells"]]
    print(f"\n{TITLES.get(name, name)}: {len(pages)} pages, {sum(v is not None for p in pages for v in p['truth'].values())} printed values")
    print(f"  {'method':34s} {'accepted':>9s} {'wrong among accepted':>28s} {'sent to a person':>17s} {'numbers alone':>25s}")
    out = {}
    for m, by_page in judged.items():
        r = out[m] = with_ranges(by_page)
        r["wrong_numbers"] = r["wrong_accept"] / r["accepted"] if r["accepted"] else 0.0  # without the printed values it called "not printed"
        lo, hi = r["wrong_among_accepted_range"]
        print(f"  {m:34s} {r['accepted_share']:9.1%} {r['silent']:5d} of {r['alone'] - r['empty_ok']:5d} = {r['wrong_among_accepted']:6.2%} ({lo:.2%} to {hi:.2%}) {r['sent_to_person']:9.1%} {r['wrong_accept']:9d} of {r['accepted']:5d} = {r['wrong_numbers']:6.2%}")
    for m, by_page in judged.items():
        n = out[m]["alone"] - out[m]["empty_ok"]
        if n and not out[m]["silent"]:
            print(f"    {m}: none wrong among {n} does not mean never. With 95% confidence the true share is below {1 - 0.05 ** (1 / n):.2%}.")
        if m.startswith("Pakka") and out[m]["silent"]:
            wrong = {p: sum(j["silent"] for j in js) for p, js in by_page.items() if any(j["silent"] for j in js)}
            blank = {p: n for p, n in wrong.items() if not any(a["value"] for a in reads[p]["first"].values())}
            print(f"    {m}: the wrong ones are on {len(wrong)} pages, {max(wrong.values())} on one of them" + (f", and {sum(blank.values())} on {len(blank)} pages where Patram's table came back empty" if blank else "") +
                  f". Nothing is accepted on {sum(not any(j['accepted'] for j in js) for js in by_page.values())} pages.")
    return out


def equal_share(points, share):
    """The point of a curve that accepts as much as we do."""
    return min(points, key=lambda q: abs(q[0] - share))


def against_confidence(lines, results, ours):
    """What is wrong if Patram's own confidence alone picks as many values as we accept. Numbers only: it has no way to doubt a value that Patram left out.
    Returns the lines for the chart, with the question that suits the confidence better."""
    share = results[ours]["accepted_share"]
    own = {q: equal_share(lines[q], share)[1] for q in QUESTIONS}
    results[f"{CONFIDENCE}, accepting as much as {ours}"] = {"accepted_share": share, "wrong_numbers": own}
    print(f"  Numbers alone, the same {share:.1%} accepted: {ours} {results[ours]['wrong_numbers']:.1%} wrong. {CONFIDENCE} {own['plain']:.1%} with the plain question, {own['first']:.1%} with our first one.")
    return {CONFIDENCE: lines[min(own, key=own.get)]}


def whole_table_wrong(pages, reads):
    """Pages where Patram's answer to the plain question is empty, or where three or more right numbers stand in a column that the packet does not print."""
    empty, moved = [], []
    for p in pages:
        said, truth = {c: a["value"] for c, a in reads[p["page"]]["plain"].items() if a["value"]}, {c: v for c, v in p["truth"].items() if v}
        if truth and not said:
            empty.append(p["page"])
        for here, there in (("100g", "serving"), ("serving", "100g")):
            absent = all(f"{n}|{here}" in p["cells"] and f"{n}|{here}" not in truth for n in NUTRIENTS)
            if absent and sum(f"{n}|{here}" in said and same(said[f"{n}|{here}"], truth.get(f"{n}|{there}")) for n in NUTRIENTS) >= 3:
                moved.append(p["page"])
    return empty, moved


def gate(pages, reads, frozen):
    """Does Pakka keep the limit it was frozen for on these pages, and accept more there than any baseline that keeps it too?"""
    def rivals(r, frozen):  # the cut-off for the confidence was set on the same tuning pages, with the same promise
        return {f"{CONFIDENCE}, with a cut-off": by_token_probability(r, frozen["probability_only"]), **methods(r, frozen)}
    results, draws, kept = report("New line pages (tuning, not a result)", pages, reads, frozen, rivals), redraws(pages), {}
    for m in results:
        rates = [count([judge(rivals(reads[p["page"]], frozen)[m][c], p["truth"][c]) for c in p["cells"]]) for p in pages]
        upper = upper_limit([(r["silent"], r["alone"] - r["empty_ok"]) for r in rates], draws)
        kept[m] = results[m]["accepted_share"] if upper <= frozen.get("promise", PROMISE) else 0.0
        print(f"  {m:34s} upper 95% limit {upper:.2%}, accepted while keeping the limit {kept[m]:.1%}")
    ours = kept.pop("Pakka (ours)")
    return ours > max(kept.values())


def by_probability(question):
    return lambda r, frozen: (simple(r[question], lambda c: True), {c: a["probability"] for c, a in r[question].items()})


def by_everything(r, frozen):
    answers = decide(r, {**frozen, "line": 0.0})
    return answers, {c: a["trust"] for c, a in answers.items()}


def curves(pages, reads, frozen, numbers_only=True):
    """Wrong against accepted for the two methods that have a dial: Patram's own confidence alone, and everything together."""
    out = {}
    for label, dial in (*((q, by_probability(q)) for q in QUESTIONS), ("Pakka", by_everything)):
        cells, printed, missed = [], 0, 0
        for p in pages:
            answers, sure = dial(reads[p["page"]], frozen)
            for c in p["cells"]:
                j = judge(answers[c], p["truth"][c])
                printed += j["printed"]
                if j["accepted"]:
                    cells.append((sure[c], j["silent"], j["printed"]))
                else:
                    missed += j["silent"]
        out[label] = curve(cells, printed, 0 if numbers_only else missed)
    return out


def second_version(pages, reads, first, second, name, out, when=""):
    """Version 2 next to version 1 on the same answers, and version 1 with a stricter cut-off that accepts as much as version 2."""
    def both(r, frozen):
        m = methods(r, first)
        ours = m.pop("Pakka (ours)")
        return {**m, "Pakka, version 1": ours, "Pakka, version 2": decide(r, second)}
    results = {name: report(TITLES[name] + when, pages, reads, first, both)}
    one, two = curves(pages, reads, first), curves(pages, reads, second)
    near = equal_share(curves(pages, reads, first, numbers_only=False)["Pakka"], results[name]["Pakka, version 2"]["accepted_share"])
    lines = {**against_confidence(one, results[name], "Pakka, version 2"), "Pakka, version 1": one["Pakka"], "Pakka, version 2": two["Pakka"]}
    results[name]["version 1 made stricter"] = {"accepted_share": near[0], "wrong_among_accepted": near[1], "line": near[2]}
    print(f"  Version 1 made stricter until it accepts {near[0]:.1%}: {near[1]:.2%} wrong among accepted (cut-off {near[2]:.3f}).")
    empty, moved = whole_table_wrong(pages, reads)
    results[name]["whole table wrong"] = {"empty": empty, "in a column that is not printed": moved}
    spoiled = [p for p in pages if p["page"] in {*empty, *moved} and any(judge(decide(reads[p["page"]], second)[c], p["truth"][c])["silent"] for c in p["cells"])]
    print(f"  Asked plainly, Patram returns an empty table on {len(empty)} of the {len(pages)} packets, and on {len(moved)} it puts three or more right numbers in a column that is not printed. Version 2 lets an error through on {len(spoiled)} of these {len(empty) + len(moved)}.")
    if not when:  # the chart keeps the right answers from before the second look, like the others
        draw(name, results[name], lines, out / f"{name}.png")
    shown = [p for p in pages if any(p["truth"].values())]
    if len(shown) < len(pages):
        results[f"{name}, without packets that do not say the amount"] = report(f"{TITLES[name]}{when}, without the {len(pages) - len(shown)} that do not show what amount the numbers are for", shown, reads, first, both)
    return results


def third_version(pages, reads, first, second, name, out, when=""):
    """Version 3 next to the older ones on the same answers. It has the weights and the accept line of version 2."""
    third = {**second, "version": 3}

    def all_three(r, frozen):
        m = methods(r, first)
        ours = m.pop("Pakka (ours)")
        return {**m, "Pakka, version 1": ours, "Pakka, version 2": decide(r, second), "Pakka, version 3": decide(r, third)}
    results = report(TITLES[name] + when, pages, reads, first, all_three)
    lines = curves(pages, reads, third)
    own = against_confidence(lines, results, "Pakka, version 3")
    old, new = ([count([judge(decide(reads[p["page"]], f)[c], p["truth"][c]) for c in p["cells"]]) for p in pages] for f in (second, third))
    wrong = lambda version, draw: sum(version[i]["silent"] for i in draw) / max(1, sum(version[i]["alone"] - version[i]["empty_ok"] for i in draw))
    draws = redraws(pages)
    fewer = sum(wrong(new, d) < wrong(old, d) for d in draws) / len(draws)
    results["version 3 has the smaller share of wrong"] = fewer
    print(f"  Drawing the packets again and again, version 3 has a smaller share of wrong ones than version 2 in {fewer:.0%} of the draws.")
    if not when:
        draw(name, results, {**own, "Pakka, version 2": curves(pages, reads, second)["Pakka"], "Pakka, version 3": lines["Pakka"]}, out / f"{name}.png")
    return {name + when: results}


def draw(name, results, lines, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 4.6))
    colours = {CONFIDENCE: "#8a8f98", "Pakka": "#0b6e4f", "Pakka, version 1": "#86bfa6", "Pakka, version 2": "#0b6e4f", "Pakka, version 3": "#c2571a"}
    for label, points in lines.items():
        points = [q for q in points if q[0] >= 0.3]  # below this the share rests on a handful of numbers
        ax.plot([100 * q[0] for q in points], [100 * q[1] for q in points], color=colours[label], lw=2.4, label=label)
        ours = results.get(label) or results.get(f"{label} (ours)")
        if ours:
            ax.scatter(100 * ours["accepted_share"], 100 * ours["wrong_numbers"], color=colours[label], s=80, zorder=3)
    ax.set(xlabel="Printed values accepted without a person (%)", ylabel="Wrong among accepted numbers (%)", title=f"{TITLES[name]} (dot: where we set the line beforehand)", ylim=(0, None), xlim=(29, 101))
    ax.grid(alpha=0.25)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=4)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def without_headings(name, pages, folder, versions):
    """Done after all results were known, so it proves less than the rest: the same answers, weights and lines, without the question about the headings."""
    reads = load_reads(name, pages, folder, skip=("headings",))
    for r in reads.values():
        if any(a["value"] for a in r["first"].values()):
            r["to_a_person"] = {}  # without the question, the rule about headings has nothing to go by; the one about empty tables stays
    return report(f"{TITLES[name]}, without the question about headings", pages, reads, None, lambda r, _: {f"Pakka, version {i}": decide(r, f) for i, f in versions.items()})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stub", action="store_true")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--gate", action="store_true")
    ap.add_argument("--out", type=pathlib.Path, default=None)
    args = ap.parse_args()
    out = args.out or ROOT / ("data/cache/stub_results" if args.stub else "results")
    out.mkdir(parents=True, exist_ok=True)
    if args.stub:
        print("STUB READER: this tests the plumbing. It is not Patram and these numbers mean nothing.")
        from pakka.stub import stub_reads
        fit, line = load_pages("fit") + load_pages("line"), load_pages("line2")
        frozen, get = freeze(fit, stub_reads(fit), line, stub_reads(line)), lambda name, pages: stub_reads(pages)
    else:
        if not FROZEN.exists():
            raise SystemExit("The accept line is not frozen yet, so the final pages stay closed.")
        folder = ROOT / "reads"
        if args.gate:
            pages = load_pages("line2")
            passed = gate(pages, load_reads("line2", pages), json.loads(FROZEN.read_text()))
            print("Pakka accepts the most." if passed else "Pakka does not accept more than every baseline.")
            raise SystemExit(not passed)
        if args.live:
            from pakka.patram import collect, reader
            folder, patram = ROOT / "data/cache/live", reader()  # stopped halfway? run it again and it goes on where it was
            for name in [*FINAL, *NEW, *LAST]:
                collect(name, folder, patram)
        frozen, get = json.loads(FROZEN.read_text()), lambda name, pages: load_reads(name, pages, folder)
    print(f"Accept line {frozen['line']}, set on tuning pages so that at most {frozen['promise']:.0%} of accepted answers are wrong.")
    if frozen["promise"] != PROMISE:
        print(f"The promise of {PROMISE:.0%} was not reached on the line pages.")
    everything = {}
    for name in FINAL:
        pages = load_pages(name)
        reads = get(name, pages)
        everything[name] = report(name, pages, reads, frozen)
        lines = curves(pages, reads, frozen)
        lines = {**against_confidence(lines, everything[name], "Pakka (ours)"), "Pakka": lines["Pakka"]}
        draw(name, everything[name], lines, out / f"{name}.png")
        checked = after_second_look(pages)
        if checked != pages:
            everything[f"{name}, after the second look"] = report(f"{TITLES[name]}, after the second look at the right answers", checked, reads, frozen)
        if name == "heldout":
            everything["heldout, one signal off"] = report(f"{TITLES[name]}, one signal switched off", pages, reads, frozen, one_signal_off)
        if name == "stress":
            for kind in sorted({p["kind"] for p in pages}):
                some = [p for p in pages if p["kind"] == kind]
                everything[f"stress/{kind}"] = report(f"stress/{kind}", some, reads, frozen)
    if FROZEN2.exists() and not args.stub:
        second = json.loads(FROZEN2.read_text())
        print(f"\nVERSION 2, on packets no earlier version was tried on. Accept line {second['line']}.")
        for name in NEW:
            if (folder / f"{name}.jsonl").exists():
                pages = load_pages(name)
                reads = get(name, pages)
                everything |= second_version(pages, reads, frozen, second, name, out)
                checked = after_second_look(pages)
                if checked != pages:
                    everything[f"{name}, after the second look"] = second_version(checked, reads, frozen, second, name, out, ", after the second look at the right answers")[name]
        for name in LAST:
            if (folder / f"{name}.jsonl").exists():
                print(f"\nVERSION 3, on packets no earlier version was tried on. The accept line is that of version 2.")
                pages = load_pages(name)
                reads = get(name, pages)
                everything |= third_version(pages, reads, frozen, second, name, out)
                checked = after_second_look(pages)
                if checked != pages:
                    everything |= third_version(checked, reads, frozen, second, name, out, ", after the second look at the right answers")
    if not args.stub:
        print("\nDONE AFTERWARDS, when all results above were known: the same answers without the question about headings. Same weights, same accept lines.")
        for name, versions in {"heldout": {1: frozen}, "india": {1: frozen}, "india2": {1: frozen, 2: second}, "new2": {1: frozen, 2: second}}.items():
            everything[f"{name}, without the headings question"] = without_headings(name, load_pages(name), folder, versions)
    (out / "results.json").write_text(json.dumps(everything, indent=1))
    print(f"\nCharts and results.json are in {out}")


if __name__ == "__main__":
    main()
