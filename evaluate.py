"""Prints every number in the write-up and draws the main chart.

  python evaluate.py          use Patram's saved answers in reads/ (no graphics card needed)
  python evaluate.py --live   ask Patram about every final page again first (see pakka/patram.py for where it runs)
  python evaluate.py --stub   test the plumbing with a make-believe reader; the numbers mean nothing
  python evaluate.py --gate   the same table on the 'line2' pages, where the accept line was set
"""
import argparse, json, pathlib

from pakka.data import FINAL, NEW, ROOT, after_second_look, load_pages, load_reads
from pakka.decide import FROZEN, FROZEN2, by_token_probability, decide, simple
from pakka.fit import PROMISE, freeze, redraws, upper_limit
from pakka.score import count, curve, judge, with_ranges
from pakka.values import same


def methods(r, frozen):
    return {
        "Patram alone, always accepted": simple(r["plain"], lambda c: True),
        "Patram with its own 'unclear'": simple(r["first"], lambda c: True),
        "Token probability, with a cut-off": by_token_probability(r, frozen["probability_only"]),  # its cut-off was set on the same tuning pages, with the same promise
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
    print(f"\n{(FINAL | NEW).get(name, name)}: {len(pages)} pages, {sum(v is not None for p in pages for v in p['truth'].values())} printed values")
    print(f"  {'method':34s} {'accepted':>9s} {'wrong among accepted':>28s} {'sent to a person':>17s}")
    out = {}
    for m, by_page in judged.items():
        r = out[m] = with_ranges(by_page)
        lo, hi = r["wrong_among_accepted_range"]
        print(f"  {m:34s} {r['accepted_share']:9.1%} {r['silent']:5d} of {r['alone'] - r['empty_ok']:5d} = {r['wrong_among_accepted']:6.2%} ({lo:.2%} to {hi:.2%}) {r['sent_to_person']:9.1%}")
    return out


def gate(pages, reads, frozen):
    """Does Pakka keep the limit it was frozen for on these pages, and accept more there than any baseline that keeps it too?"""
    results, draws, kept = report("New line pages (tuning, not a result)", pages, reads, frozen), redraws(pages), {}
    for m in results:
        rates = [count([judge(methods(reads[p["page"]], frozen)[m][c], p["truth"][c]) for c in p["cells"]]) for p in pages]
        upper = upper_limit([(r["silent"], r["alone"] - r["empty_ok"]) for r in rates], draws)
        kept[m] = results[m]["accepted_share"] if upper <= frozen.get("promise", PROMISE) else 0.0
        print(f"  {m:34s} upper 95% limit {upper:.2%}, accepted while keeping the limit {kept[m]:.1%}")
    ours = kept.pop("Pakka (ours)")
    return ours > max(kept.values())


def by_probability(r, frozen):
    return simple(r["first"], lambda c: True), {c: a["probability"] for c, a in r["first"].items()}


def by_everything(r, frozen):
    answers = decide(r, {**frozen, "line": 0.0})
    return answers, {c: a["trust"] for c, a in answers.items()}


def curves(pages, reads, frozen):
    """Risk against coverage for the two methods that have a dial: token probability alone, and everything together."""
    out = {}
    for label, dial in (("Token probability alone", by_probability), ("Pakka (ours)", by_everything)):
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
        out[label] = curve(cells, printed, missed)
    return out


def second_version(pages, reads, first, second, name, out, when=""):
    """Version 2 next to version 1 on the same answers, and version 1 with a stricter cut-off that accepts as much as version 2."""
    def both(r, frozen):
        m = methods(r, first)
        ours = m.pop("Pakka (ours)")
        return {**m, "Pakka, version 1": ours, "Pakka, version 2": decide(r, second)}
    results = {name: report(NEW[name] + when, pages, reads, first, both)}
    lines = {f"Version {i}, any cut-off": curves(pages, reads, f)["Pakka (ours)"] for i, f in ((1, first), (2, second))}
    share = results[name]["Pakka, version 2"]["accepted_share"]
    near = min(lines["Version 1, any cut-off"], key=lambda q: abs(q[0] - share))
    results[name]["version 1 made stricter"] = {"accepted_share": near[0], "wrong_among_accepted": near[1], "line": near[2]}
    print(f"  Version 1 made stricter until it accepts {near[0]:.1%}: {near[1]:.2%} wrong among accepted (cut-off {near[2]:.3f}).")
    if not when:  # the chart keeps the right answers from before the second look, like the others
        draw(name, results[name], lines, out / f"{name}.png")
    shown = [p for p in pages if any(p["truth"].values())]
    if len(shown) < len(pages):
        results[f"{name}, without packets that do not say the amount"] = report(f"{NEW[name]}{when}, without the {len(pages) - len(shown)} that do not show what amount the numbers are for", shown, reads, first, both)
    return results


def draw(name, results, lines, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 5))
    results = {m: r for m, r in results.items() if "silent" in r and r["accepted_share"] > 0}  # a method that accepts nothing is in the table only
    left = min([0.3] + [r["accepted_share"] for r in results.values()])  # below this a few missed values swamp a handful of answers
    for (label, points), colour in zip(lines.items(), ("#8a8f98", "#0b6e4f")):
        points = [q for q in points if q[0] >= left]
        ax.plot([100 * q[0] for q in points], [100 * q[1] for q in points], color=colour, lw=2, label=label)
    marks = {"Patram alone, always accepted": "X", "Patram with its own 'unclear'": "s", "Token probability, with a cut-off": "^", "Two ways of asking agree": "D", "Pakka (ours)": "o", "Pakka, version 1": "o", "Pakka, version 2": "P"}
    for m, r in results.items():
        ax.scatter(100 * r["accepted_share"], 100 * r["wrong_among_accepted"], marker=marks[m], s=90, zorder=3,
                   color="#0b6e4f" if "Pakka" in m else "#c0392b" if "always" in m else "#d08a1d", label=m + (" at our frozen line" if "Pakka" in m else ""))
    ax.set(xlabel="Printed values accepted without a person (%)", ylabel="Wrong among accepted (%)", title=f"{(FINAL | NEW).get(name, name)}: wrong answers against answers accepted", ylim=(0, None), xlim=(100 * left - 1, 101))
    ax.grid(alpha=0.25)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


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
            for name in [*FINAL, *NEW]:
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
        draw(name, everything[name], curves(pages, reads, frozen), out / f"{name}.png")
        checked = after_second_look(pages)
        if checked != pages:
            everything[f"{name}, after the second look"] = report(f"{FINAL[name]}, after the second look at the right answers", checked, reads, frozen)
        if name == "heldout":
            everything["heldout, one signal off"] = report("Held-out packets, one signal switched off", pages, reads, frozen, one_signal_off)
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
    (out / "results.json").write_text(json.dumps(everything, indent=1))
    print(f"\nCharts and results.json are in {out}")


if __name__ == "__main__":
    main()
