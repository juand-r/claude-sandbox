"""Every number the report quotes, from the logs, as LaTeX macros in docs/numbers.tex.

A missing result becomes a visible red "??" in the PDF, never a silent blank.
usage: report_numbers.py [--matched 2000] [--final 6000]
"""
import argparse, json, os, re, textwrap
from collections import Counter
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--matched", type=int, default=2000)
ap.add_argument("--final", type=int, default=6000, help="last step of part 2 of the fly and the GRU (night8.sh)")
args = ap.parse_args()
M, F = args.matched, args.final
out = {}


def jl(path):
    return [json.loads(l) for l in open(path)] if os.path.exists(path) else []


def put(name, value):
    assert name.isalpha(), name
    out[name] = value


def at(run, step=None, full=True):
    rs = [r for r in jl(f"runs/{run}/eval.jsonl") if (not full or "math" in r) and (step is None or r["step"] == step)]
    return rs[-1] if rs else None


DOM = {"story": "Story", "math": "Math", "code": "Code", "logic": "Logic"}
base = at("fly", 0, full=False)
for d, D in DOM.items():
    put("Freq" + D, f"{base['bits'][d]:.2f}" if base else None)

TASKS = [("math", "SumAcc"), ("logic", "LogicAcc"), ("code_runs", "CodeRuns"), ("code_correct", "CodeOk")]


def model_numbers(tag, r):
    """Bits per character and exact-answer percentages of one evaluation record."""
    for d, D in DOM.items():
        put(tag + D, f"{r['bits'][d]:.2f}" if r else None)
    for k, K in TASKS:
        put(tag + K, f"{100 * r[k]:.1f}" if r else None)


for run, tag in [("fly", "FlyM"), ("degree", "ShufM"), ("layered", "LayM"), ("frozen", "FrozM"), ("gru", "GruM")]:
    model_numbers(tag, at(run, M))

for run, tag in [("fly", "FlyF"), ("gru", "GruF")]:
    last = at(run)
    if last is not None and last["step"] <= M:
        last = None                                      # not trained past the matched step yet
    model_numbers(tag, last)
    put(tag + "Step", f"{last['step']:,}" if last else None)
    put(tag + "Chars", f"{last['chars'] / 1e6:.1f}" if last else None)
put("Matched", f"{M:,}")
mr = at("fly", M)
put("MatchedChars", f"{mr['chars'] / 1e6:.1f}" if mr else None)

# the frozen-reservoir grid (first experiment, King James text)
grid = jl("results/grid.jsonl")             # copy of ./results.jsonl, the grid's live output
for w, W in [("fly", "Fly"), ("degree", "Deg"), ("counts", "Cnt"), ("random", "Rnd")]:
    for ro, R in [("descending", "Desc"), ("wide", "Wide")]:
        for leak, L in [(0.5, "A"), (0.8, "B")]:
            v = [g["val"] for g in grid if g["wiring"] == w and g["readout"] == ro and g["gain"] == 3.0 and g["leak"] == leak]
            put("Grid" + W + R + L, f"{v[-1]:.2f}" if v else None)

LOGIC_NEW = 10       # longest puzzle answer generated (evaluate.full: exact(..., tasks.logic_problem, n, 12, 10)); shorter ones stopped
# the start of training, fly and degree shuffle: batch loss at steps 1 and 50 (paired batches), held-out gaps at steps 500 and M
lg = {r: {x["step"]: x for x in jl(f"runs/{r}/log.jsonl")} for r in ("fly", "degree")}
ok = all(st in lg[r] for r in lg for st in (1, 50))
put("TrainStepOne", f"{lg['fly'][1]['bits']:.2f}" if ok and abs(lg['fly'][1]['bits'] - lg['degree'][1]['bits']) < 1e-6 else None)
put("TrainFlyFifty", f"{lg['fly'][50]['bits']:.2f}" if ok else None)
put("TrainDegFifty", f"{lg['degree'][50]['bits']:.2f}" if ok else None)
# the frozen fly's training loss: step 1, then mean over windows of logged steps (start, end inclusive)
lz = jl("runs/frozen/log.jsonl")
for name, lo, hi in [("Early", 10, 50), ("Mid", 60, 500), ("Late", M - 490, M)]:
    v = [x["bits"] for x in lz if lo <= x["step"] <= hi]
    put("FrozTrain" + name, f"{np.mean(v):.2f}" if lz and lz[-1]["step"] >= M else None)
put("FrozTrainStepOne", f"{lz[0]['bits']:.2f}" if lz and lz[0]["step"] == 1 else None)
e5 = {r: at(r, 500, full=False) for r in ("fly", "degree")}
e20 = {r: at(r, M, full=False) for r in ("fly", "degree")}
for d, D in [("story", "Story"), ("code", "Code"), ("logic", "Logic"), ("math", "Math")]:
    put(f"GapEarly{D}", f"{e5['fly']['bits'][d] - e5['degree']['bits'][d]:.2f}" if all(e5.values()) else None)
    put(f"GapLate{D}", f"{e20['fly']['bits'][d] - e20['degree']['bits'][d]:.2f}" if all(e20.values()) else None)
    curve = {r: [x[d] for x in jl(f"runs/{r}/log.jsonl") if "sec" in x and x["step"] <= M] for r in ("fly", "degree")}
    if len(curve["fly"]) == len(curve["degree"]) == M // 10 + 1:          # logged at steps 1, 10, 20, ..., M
        smooth = lambda y: np.convolve(y, np.ones(5) / 5, mode="valid")    # window of plots.train_curves
        put(f"CurveMinGap{D}", f"{np.min(smooth(curve['fly']) - smooth(curve['degree'])):.3f}")
    else:
        put(f"CurveMinGap{D}", None)

# run-to-run variation: a second seed (new initial values, data order and, for the shuffle, a new graph)
for run, tag in [("fly", "SdFlyA"), ("fly_s1", "SdFlyB"), ("degree", "SdDegA"), ("degree_s1", "SdDegB")]:
    r = at(run, 500, full=False)
    for d, D in DOM.items():
        put(tag + D, f"{r['bits'][d]:.2f}" if r else None)
SEED_RUNS = {"fly": ("fly", "fly_s1"), "degree": ("degree", "degree_s1")}
seed = {k: [at(r, 500, full=False) for r in v] for k, v in SEED_RUNS.items()}
seed_ok = all(all(v) for v in seed.values())
for d, D in DOM.items():
    if seed_ok:
        fly2, deg2 = [x["bits"][d] for x in seed["fly"]], [x["bits"][d] for x in seed["degree"]]
    put(f"SeedSdFly{D}", f"{abs(fly2[0] - fly2[1]):.2f}" if seed_ok else None)    # spread = difference of the two runs
    put(f"SeedSdDeg{D}", f"{abs(deg2[0] - deg2[1]):.2f}" if seed_ok else None)
    put(f"SeedGapFive{D}", f"{fly2[1] - deg2[1]:.2f}" if seed_ok else None)    # run 2 of the fly minus run 2 of the shuffle
    put(f"SeedMinGap{D}", f"{min(fly2) - max(deg2):.2f}" if seed_ok else None)     # smallest fly-minus-shuffle difference over run pairs

# analyses (analysis.py), results/analysis/*.json
AN = "results/analysis"


def ja(name):
    p = f"{AN}/{name}.json"
    return json.load(open(p)) if os.path.exists(p) else None


def pct(v):
    return f"{100 * v:.2f}" if v < 0.01 else f"{100 * v:.1f}"


for w, W in [("fly", "Fly"), ("degree", "Deg"), ("layered", "Lay")]:
    g = ja(f"graph_{w}_s0")
    put("Recip" + W, pct(g["reciprocity"]) if g else None)
    put("Conns" + W, f"{g['connections']:,}" if g else None)
    put("VisVis" + W, pct(g["visual_to_visual_share"]) if g else None)
    for k, K in [(1, "One"), (2, "Two"), (3, "Three"), (4, "Four"), (5, "Five")]:
        assert g is None or g["hops"][k - 1]["within"] == k
        put("Dn" + W + K, f"{g['hops'][k - 1]['descending']:,}" if g else None)
        put("Vis" + W + K, pct(g["hops"][k - 1]["visual_share"]) if g else None)

gf = ja("graph_fly_s0")
for w, W in [("degree", "Deg"), ("layered", "Lay")]:
    g = ja(f"graph_{w}_s0")
    put("Merged" + W, f"{100 * (1 - g['connections'] / gf['connections']):.1f}" if g and gf else None)

# each neuron's inhibitory share of input, fly against a shuffle (analysis.py signs)
for w, W in [("degree", "Deg"), ("layered", "Lay")]:
    sg = ja(f"signs_{w}_s0")
    put("SignCorr" + W, f"${sg['per_neuron_inhibitory_share']['corr']:.2f}$" if sg else None)   # math mode: a real minus sign
    put("SignBig" + W, f"{100 * sg['per_neuron_inhibitory_share']['share_changed_by_0.2_or_more']:.0f}" if sg else None)
    put("SignMean" + W, f"{sg['per_neuron_inhibitory_share']['rewired_mean']:.2f}" if sg else None)
    put("SignMeanFly", f"{sg['per_neuron_inhibitory_share']['fly_mean']:.2f}" if sg else None)

# the test problems are the same for every model (fixed seeds), so any breakdown file gives their counts
import glob
bks = [json.load(open(p)) for p in sorted(glob.glob(f"{AN}/breakdown_*.json"))]
bks = [b for b in bks if "sums_strict" in b]
for b in bks[1:]:
    assert b["sums_strict"]["no_twin"]["n"] == bks[0]["sums_strict"]["no_twin"]["n"], "different test sums"
b0 = bks[0] if bks else None
put("SumsNoTwin", str(b0["sums_strict"]["no_twin"]["n"]) if b0 else None)
put("SumsTwin", str(256 - b0["sums_strict"]["no_twin"]["n"]) if b0 else None)
put("SumsDistinct", str(b0["sums_strict"]["distinct"]["n"]) if b0 else None)
put("Products", str(b0["sums_strict"]["products"]) if b0 else None)
put("ProductsDistinct", str(b0["sums_strict"]["products_distinct"]) if b0 else None)
put("IdentityShare", f"{100 * b0['sums_strict']['identity_rule_baseline']:.1f}" if b0 else None)
put("CodeDistinct", str(b0["code"]["distinct_specs"]) if b0 else None)
bc = [b for b in bks if "twin_in_training" in b["code"]]     # breakdowns made after the code-twin check (21:58)
for b in bc[1:]:
    assert b["code"]["twin_in_training"] == bc[0]["code"]["twin_in_training"], "different code problems"
c0 = bc[0]["code"] if bc else None
for name, key in [("CodeChained", "chained"), ("CodeChainedDistinct", "chained_distinct"),
                  ("CodeTwin", "twin_in_training"), ("CodeTwinDistinct", "twin_in_training_distinct"),
                  ("CodePoolTest", "pool_held_out_chained"), ("CodePoolTwin", "pool_held_out_chained_with_twin")]:
    put(name, str(c0[key]) if c0 else None)
put("CodeNoTwin", str(c0["no_twin"]["n"]) if c0 else None)
put("CodeNoTwinDistinct", str(c0["distinct_specs"] - c0["twin_in_training_distinct"]) if c0 else None)   # descriptions
pds = [json.load(open(p)) for p in sorted(glob.glob(f"{AN}/perdoc_*.json"))]
pds = [p for p in pds if "story_cut" in p]
put("StoriesCut", str(sum(pds[0]["story_cut"])) if pds else None)

# paired bootstrap over held-out documents: A minus B, bits per character (positive: A is worse)
final = at("fly")
FS = final["step"] if final and final["step"] > M else None
for a, b, tag in [(f"fly_{M}", f"degree_{M}", "FlyDeg"), (f"fly_{M}", f"layered_{M}", "FlyLay"),
                  (f"layered_{M}", f"degree_{M}", "LayDeg"), (f"fly_{M}", f"gru_{M}", "FlyGru"),
                  (f"fly_{M}", f"frozen_{M}", "FlyFroz"), (f"fly_{FS}", f"gru_{F}", "FlyGruF")]:
    c = ja(f"compare_{a}_vs_{b}")
    for d, D in list(DOM.items()) + [("story_uncut", "StoryUncut")]:
        put(f"Cmp{tag}{D}", f"${c[d]['diff']:+.3f}$ (${c[d]['lo']:+.3f}$ to ${c[d]['hi']:+.3f}$)" if c and d in c else None)
        put(f"Dif{tag}{D}", f"{c[d]['diff']:+.2f}" if c and d in c else None)
        put(f"Gap{tag}{D}", f"{c[d]['diff']:.2f}" if c and d in c else None)    # unsigned, for prose

# share of the fly-minus-degree gap that the layered shuffle keeps, (Y - D) / (F - D) (analysis.py share)
sh = ja(f"share_fly_{M}_degree_{M}_layered_{M}")
for d, D in list(DOM.items()) + [("story_uncut", "StoryUncut")]:
    put(f"Share{D}", f"${sh[d]['share']:.2f}$" if sh and d in sh else None)
    put(f"ShareCI{D}", f"${sh[d]['lo']:.2f}$ to ${sh[d]['hi']:.2f}$" if sh and d in sh else None)
# the same share from single held-out evaluations during training (no interval), to show how much it moves
for step, S in [(500, "Five"), (1000, "Ten"), (1500, "Fifteen")]:
    ev = {r: at(r, step, full=False) for r in ("fly", "degree", "layered")}
    for d, D in DOM.items():
        put(f"ShareAt{S}{D}", f"{(ev['layered']['bits'][d] - ev['degree']['bits'][d]) / (ev['fly']['bits'][d] - ev['degree']['bits'][d]):.2f}"
            if all(ev.values()) else None)

# routes from flyscope's input cells to its readout cells, real mask and row shuffle (prior_reach.py)
fs = ja("prior_flyscope_reach")
for g, G in [("real", "Real"), ("control", "Shuf")]:
    put(f"Fs{G}Edges", f"{fs[g]['edges']:,}" if fs else None)
    put(f"Fs{G}Reached", f"{fs[g]['outputs_reached']}" if fs else None)
    put(f"Fs{G}Rank", f"{fs[g]['structural_rank']}" if fs else None)
# the same for Fly as a language model, one count per seed: ranges over its six seeds
fa = ja("prior_flyasalm_reach")
for g, G in [("real", "Real"), ("control", "Shuf")]:
    e = [s[g]["edges"] for s in fa["seeds"].values()] if fa else None
    put(f"As{G}EdgesLo", f"{min(e):,}" if fa else None)
    put(f"As{G}EdgesHi", f"{max(e):,}" if fa else None)
more = [s["real"]["edges"] / s["control"]["edges"] - 1 for s in fa["seeds"].values()] if fa else None
put("AsMoreLo", f"{100 * min(more):.0f}" if fa else None)
put("AsMoreHi", f"{100 * max(more):.0f}" if fa else None)

# cost of replacing one character, k characters before the prediction (analysis.py latest)
# FlyB and DegB: the second runs at step 500 (added after the results, NOTES.md 27 December)
for w, W in [(f"fly_{M}", "Fly"), (f"degree_{M}", "Deg"), (f"layered_{M}", "Lay"), ("fly_s1_500", "FlyB"), ("degree_s1_500", "DegB")]:
    la = ja(f"latest_{w}")
    for k, K in enumerate(["Zero", "One", "Two", "Three"]):
        put(f"Lat{K}{W}", f"{la['cost_bits'][k]:.2f}" if la else None)
        put(f"Lat{K}CI{W}", f"${la['lo'][k]:.2f}$ to ${la['hi'][k]:.2f}$" if la else None)
    if W == "FlyB":
        put("LatShareFlyB", f"{la['cost_bits'][0] / sum(la['cost_bits']):.3f}" if la else None)
    if W == "Fly":
        put("LatShareFly", f"{la['cost_bits'][0] / sum(la['cost_bits']):.3f}" if la else None)
        put("LatStories", str(la["stories"]) if la else None)
        put("LatPositions", str(la["positions_per_story"]) if la else None)
        put("LatFourFly", f"{la['cost_bits'][4]:.2f}" if la else None)
        put("LatLastK", str(la["k"][-1]) if la else None)
        put("LatLastFly", f"{la['cost_bits'][-1]:.3f}" if la else None)
        put("LatLastCIFly", f"${la['lo'][-1]:.3f}$ to ${la['hi'][-1]:.3f}$" if la else None)
        put("LatFirstThreeFly", f"{100 * sum(la['cost_bits'][:3]) / sum(la['cost_bits']):.0f}" if la else None)
# paired: B minus A (analysis.py latest_compare); share of the summed cost at k = 0. Tags: Deg and Lay are a
# shuffle minus the fly, DegLay the degree shuffle minus the layered one, DegB degree seed 1 at step 500 minus the fly
# (a check matched roughly for quality), DegBLay the same run minus the layered shuffle. The margin for "equivalent" is 10% of the fly's L_0 (NOTES.md, 27 December).
lf = ja(f"latest_fly_{M}")
put("LatMargin", f"{0.1 * lf['cost_bits'][0]:.2f}" if lf else None)
SHARE_MARGIN = 0.03                                  # margin for the share at k = 0 (same NOTES.md entry)
put("LatShareMargin", f"{SHARE_MARGIN:.2f}")
KS = ["Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"]
def ci3(v, lo, hi):
    return f"${v:+.2f}$ (${lo:+.2f}$ to ${hi:+.2f}$)"


for A_, B_, W in [(f"fly_{M}", f"degree_{M}", "Deg"), (f"fly_{M}", f"layered_{M}", "Lay"),
                  (f"layered_{M}", f"degree_{M}", "DegLay"), (f"fly_{M}", "degree_s1_500", "DegB"),
                  (f"layered_{M}", "degree_s1_500", "DegBLay"),       # DegBLay and the rest: added after the results
                  ("fly_s1_500", "degree_s1_500", "DegFive"),           # the second runs, both at step 500
                  ("fly_s1_500", f"fly_{M}", "FlyGrow"), ("degree_s1_500", f"degree_{M}", "DegGrow")]:   # step 500 to M
    lc = ja(f"latest_cmp_{A_}_{B_}")
    for k, K in enumerate(KS):
        put(f"LatCmp{K}{W}", ci3(lc["diff_bits"][k], lc["diff_lo"][k], lc["diff_hi"][k]) if lc else None)
    for part, P in [("intact", "Intact"), ("replaced", "Replaced")]:
        for k, K in enumerate(["Zero", "One", "Two"]):
            put(f"LatCmp{P}{K}{W}", ci3(*(lc[f"{part}_diff_{x}"][k] for x in ("bits", "lo", "hi"))) if lc else None)
    put(f"LatShare{W}", f"{lc['share0_b']:.3f}" if lc else None)
    put(f"LatShareCmp{W}", f"${lc['share0_diff_lo']:+.3f}$ to ${lc['share0_diff_hi']:+.3f}$" if lc else None)
    put(f"LatLetters{W}", f"{lc['letters_cost0_b']:.2f}" if lc else None)
    put(f"LatLettersCmp{W}", ci3(lc["letters_diff0"], lc["letters_diff0_lo"], lc["letters_diff0_hi"]) if lc else None)
    if W == "Deg":
        put("LatLettersFly", f"{lc['letters_cost0_a']:.2f}" if lc else None)
        put("LatLettersPositions", f"{lc['letters_positions']:,}" if lc else None)

# the extra cost the quality-matched run would show if it grew in proportion to the gap in held-out story bits
lc_deg = ja(f"latest_cmp_fly_{M}_degree_{M}")
ok = lc_deg and all(at(r, st, full=False) for r, st in [("fly", M), ("degree", M), ("degree_s1", 500)])
if ok:
    story = lambda r, st: at(r, st, full=False)["bits"]["story"]
    prop = lc_deg["diff_bits"][0] * (story("fly", M) - story("degree_s1", 500)) / (story("fly", M) - story("degree", M))
put("LatPropDegB", f"{prop:.2f}" if ok else None)
# how far training moved the strengths
for name, tag in [(f"fly_{M}", "FlyM"), (f"degree_{M}", "DegM"), (f"layered_{M}", "LayM"), (f"fly_{FS}", "FlyF")]:
    st = ja(f"strengths_{name}")
    put("StrCorr" + tag, f"{st['corr_start_vs_now']:.4f}" if st else None)
    put("StrTwofold" + tag, pct(st["share_changed_2x"]) if st else None)
    put("StrSame" + tag, f"{100 * st['share_unchanged']:.0f}" if st and "share_unchanged" in st else None)
    put("StrLo" + tag, f"{np.exp(st['change_quantiles']['0.01']):.2f}" if st else None)
    put("StrHi" + tag, f"{np.exp(st['change_quantiles']['0.99']):.2f}" if st else None)
    put("BiasLo" + tag, f"${st['bias_quantiles']['0.01']:+.2f}$" if st else None)
    put("BiasHi" + tag, f"${st['bias_quantiles']['0.99']:+.2f}$" if st else None)
    put("SpeedLo" + tag, f"{st['leak_quantiles']['0.01']:.2f}" if st else None)
    put("SpeedHi" + tag, f"{st['leak_quantiles']['0.99']:.2f}" if st else None)


TEX_ESCAPES = {"\\": "\\textbackslash{}", "&": "\\&", "%": "\\%", "$": "\\$", "#": "\\#", "_": "\\_",
               "{": "\\{", "}": "\\}", "~": "\\textasciitilde{}", "^": "\\textasciicircum{}"}


def tex(text):
    """Text for running LaTeX: the special characters escaped, one character at a time."""
    return "".join(TEX_ESCAPES.get(ch, ch) for ch in text)


def table(path, head, rows, groups=None):
    """A booktabs table; groups = [(title, number of columns), ...] adds a header row above head."""
    with open(path, "w") as f:
        f.write("% generated by report_numbers.py; do not edit\n")
        f.write("\\begin{tabular}{l" + "r" * (len(head) - 1) + "}\n\\toprule\n")
        if groups:
            cells, rules, col = [""], [], 2
            for title, n in groups:                       # an empty title leaves its columns without a group header
                if title:
                    cells.append(f"\\multicolumn{{{n}}}{{c}}{{{title}}}")
                    rules.append(f"\\cmidrule(lr){{{col}-{col + n - 1}}}")
                else:
                    cells.extend([""] * n)
                col += n
            f.write(" & ".join(cells) + " \\\\\n" + "".join(rules) + "\n")
        f.write(" & ".join(head) + " \\\\\n\\midrule\n")
        for r in rows:
            f.write(" & ".join(r) + " \\\\\n")
        f.write("\\bottomrule\n\\end{tabular}\n")


# the main comparison: every model at the matched step, bits per character and exact answers
def model_row(label, r):
    bits = [f"{r['bits'][d]:.2f}" for d in DOM] if r else ["--"] * 4
    acc = [f"{100 * r[k]:.1f}" if r and k in r else "--" for k, _ in TASKS]
    return [label] + bits + acc


def model_table(path, rows):
    with open(path, "w") as f:
        f.write("% generated by report_numbers.py; do not edit\n")
        f.write("\\begin{tabular}{lrrrrrrrr}\n\\toprule\n")
        f.write(" & \\multicolumn{4}{c}{bits per character} & \\multicolumn{4}{c}{exact answers (\\%)} \\\\\n")
        f.write("\\cmidrule(lr){2-5}\\cmidrule(lr){6-9}\n")
        f.write("network & stories & sums & code & puzzles & sums & puzzles & code runs & code correct \\\\\n\\midrule\n")
        for r in rows:
            f.write(" & ".join(r) + " \\\\\n")
        f.write("\\bottomrule\n\\end{tabular}\n")


# the networks' names in every generated table, as the report's text uses them
NAME = {"fly": "fly network", "degree": "degree shuffle", "layered": "layered shuffle", "frozen": "frozen fly", "gru": "GRU"}
rows = [model_row(NAME[run], at(run, M)) for run in ("fly", "degree", "layered", "frozen", "gru")]
rows.append(model_row("letter frequencies", base))
model_table("docs/tab_matched.tex", rows)
# held-out bits at step 500 of both runs of the fly network and the degree shuffle
if seed_ok:
    table("docs/tab_seeds.tex", ["network", "run", "stories", "sums", "code", "puzzles"],
          [[NAME[k] if i == 0 else "", str(i + 1)] + [f"{x['bits'][d]:.2f}" for d in DOM]
           for k in SEED_RUNS for i, x in enumerate(seed[k])])
else:
    table("docs/tab_seeds.tex", ["network"], [["not yet run"]])
# latest-character profiles of every network and run measured, for one table
LAT_RUNS = [(NAME["fly"], "1", "fly", M), ("", "2", "fly_s1", 500), (NAME["degree"], "1", "degree", M),
            ("", "2", "degree_s1", 500), (NAME["layered"], "1", "layered", M)]
rows = []
for name, run, r, st in LAT_RUNS:
    la, ev = ja(f"latest_{r}_{st}"), at(r, st, full=False)
    if la and ev:
        c = la["cost_bits"]
        rows.append([name, run, f"{st:,}", f"{ev['bits']['story']:.2f}"] + [f"{x:.2f}" for x in c[:3]] + [f"{c[0] / sum(c):.3f}"])
table("docs/tab_latest_runs.tex", ["network", "run", "step", "stories", "0", "1", "2", "share at 0"], rows,
      groups=[("", 3), ("extra cost at readout", 3), ("", 1)])

fin = [(run, NAME[run], at(run)) for run in ("fly", "gru")]
model_table("docs/tab_final.tex", [model_row(f"{label}, step {r['step']:,}", r) for run, label, r in fin if r and r["step"] > M]
            or [model_row("not yet run", None)])

# activity by region while reading held-out text: share of neurons with mean rate above 0.01
ACT_KEYS = {"optic lobe": "Optic", "sensory": "Sensory", "central brain": "Central", "ascending": "Ascending",
            "visual projection": "VisProj", "descending": "Descending"}
for n, T in [(f"fly_{M}", "Fly"), (f"degree_{M}", "Deg"), (f"layered_{M}", "Lay")]:
    act = {r["region"]: r for r in (ja(f"activity_{n}") or [])}
    for g, K in ACT_KEYS.items():
        put("Act" + K + T, f"{100 * act[g]['active_share']:.1f}" if act else None)
    n_all = sum(r["neurons"] for r in act.values()) if act else None             # every region, so all 139,255
    put("ActAll" + T, f"{100 * sum(r['neurons'] * r['active_share'] for r in act.values()) / n_all:.1f}" if act else None)
    put("ActDescN" + T, f"{act['descending']['neurons'] * act['descending']['active_share']:.0f}" if act else None)
acts = {t: ja(f"activity_{n}") for t, n in [("fly", f"fly_{M}"), ("layered", f"layered_{M}"), ("degree", f"degree_{M}")]}
if all(acts.values()):
    by = {t: {r["region"]: r for r in rows} for t, rows in acts.items()}
    regions = sorted(by["fly"], key=lambda g: -by["fly"][g]["neurons"])
    table("docs/tab_activity.tex", ["region", "neurons", "fly", "degree shuffle", "layered shuffle"],
          [[g, f"{by['fly'][g]['neurons']:,}"] + [f"{100 * by[t][g]['active_share']:.0f}\\%" for t in ("fly", "degree", "layered")]
           for g in regions])

# silencing one group at a time: increase in held-out bits per character, with each group's distance from the input
hops = ja("group_hops_fly_s0")
SHOWN = {"antennal lobe projection neurons": "projection neurons (antennal lobe)",
         "antennal lobe local neurons": "local neurons (antennal lobe)",
         "random central neurons, as many as antennal lobe projection neurons": "random central neurons",
         "random central neurons, as many as central complex": "random central neurons",
         "mushroom body output and dopamine": "mushroom body (MBON, DAN, MBIN)",
         "lateral horn": "lateral horn (LHLN, LHCENT)"}
for name in (f"fly_{M}", f"fly_{FS}"):
    ab = ja(f"ablate_{name}")
    if ab:
        ab0 = ab.pop("none")
        assert hops and set(hops) == set(ab), "group_hops_fly_s0.json must cover the silencing groups"
        names = sorted(ab, key=lambda k: -np.mean([ab[k][d] - ab0[d] for d in DOM]))
        table(f"docs/tab_ablate_{name}.tex", ["silenced", "neurons", "connections", "within 2 (\\%)", "stories", "sums", "code",
                                              "puzzles"],
              [[SHOWN.get(k, k), f"{ab[k]['neurons']:,}", f"{ab[k]['connections']:,}", f"{100 * hops[k]['within_2']:.0f}"] +
               [f"{ab[k][d] - ab0[d]:+.2f}" for d in DOM] for k in names],
              groups=[("", 3), ("increase in bits per character", 4)])
for k, K in [("antennal lobe projection neurons", "Pn"), ("antennal lobe local neurons", "Ln"), ("lateral horn", "Lh"),
             ("Kenyon cells", "Kc"), ("central complex", "Cx"), ("visual system", "Vis"),
             ("random central neurons, as many as antennal lobe projection neurons", "RndPn")]:
    put("HopsOne" + K, f"{100 * hops[k]['within_1']:.0f}" if hops else None)
    put("HopsTwo" + K, f"{100 * hops[k]['within_2']:.0f}" if hops else None)
    put("HopsMed" + K, f"{hops[k]['median_hops']:.0f}" if hops else None)
ab = ja(f"ablate_fly_{M}")
if ab:
    for k, K in [("antennal lobe projection neurons", "Pn"), ("random central neurons, as many as antennal lobe projection neurons", "RndPn"),
                 ("central complex", "Cx"), ("random central neurons, as many as central complex", "RndCx"),
                 ("Kenyon cells", "Kc"), ("visual system", "Vis"), ("antennal lobe local neurons", "Ln"), ("lateral horn", "Lh"),
                 ("other central brain", "Other")]:
        inc = [ab[k][d] - ab["none"][d] for d in DOM]
        put("SilLo" + K, f"{min(inc):.2f}")
        put("SilHi" + K, f"{max(inc):.2f}")
    gf = ja("graph_fly_s0")                                   # all connections of the fly wiring
    put("SilVisConnShare", f"{100 * ab['visual system']['connections'] / gf['connections']:.0f}" if gf else None)
put("UniformBits", f"{np.log2(97):.1f}")
rd = ja(f"readout_fly_{M}")
put("ReadActive", f"{rd['intact']['active_median']:.0f}" if rd else None)
put("ReadActiveMin", str(rd["intact"]["active_min"]) if rd else None)
put("ReadActiveMax", str(rd["intact"]["active_max"]) if rd else None)
put("ReadSpread", f"{rd['intact']['spread_median']:.1e}".replace("e-0", "\\times10^{-") + "}" if rd else None)
put("ReadRateMax", f"{rd['intact']['rate_max']:.3f}" if rd else None)
put("ReadBits", f"{rd['intact']['bits']:.2f}" if rd else None)
put("ReadActiveSil", f"{rd['projection neurons silenced']['active_median']:.0f}" if rd else None)
put("ReadSpreadSil", f"{rd['projection neurons silenced']['spread_median']:.1e}".replace("e-0", "\\times10^{-") + "}" if rd else None)
put("ReadBitsSil", f"{rd['projection neurons silenced']['bits']:.1f}" if rd else None)

# partial credit on the exact-answer tasks (analysis.py breakdown), one row per model, with baselines
BK_ROWS = [(f"fly_{M}", f"{NAME['fly']}, {M:,} steps"), (f"degree_{M}", NAME["degree"]), (f"layered_{M}", NAME["layered"]),
           (f"frozen_{M}", NAME["frozen"]), (f"gru_{M}", NAME["gru"]),
           (f"fly_{FS}", f"{NAME['fly']}, {FS:,} steps" if FS else f"{NAME['fly']}, final"), (f"gru_{F}", f"{NAME['gru']}, {F:,} steps")]
rows, bk0 = [], None
for name, label in BK_ROWS:
    b = ja(f"breakdown_{name}")
    if not b:
        continue
    s_, p_, st = b["sums"]["all"], b["puzzles"]["by_kind"]["exact"], b["sums_strict"]
    rows.append([label] + [f"{100 * v:.1f}" for v in (s_["exact"], st["no_twin"]["exact"], s_["last"], s_["first"], p_["order"],
                                                         p_["syllogism"], b["code"]["code_runs"], b["code"]["code_correct"],
                                                         b["code"]["no_twin"]["correct"])])
    bk0 = bk0 or b
if rows:
    bc, pb = bk0["sums"]["baseline_best_constant"], bk0["puzzle_baselines"]
    st0 = bk0["sums_strict"]
    rows.append(["best simple guess"] + [f"{100 * v:.1f}" for v in (st0["identity_rule_baseline"], st0["identity_rule_baseline_no_twin"],
                 bc["last"], bc["first"], max(pb["order_always_last_name"], pb["order_always_first_name"]),
                 pb["syllogism_majority_answer"])] + ["--", "--", "--"])
    table("docs/tab_breakdown.tex", ["model", "all", "no twin", "last digit", "first digit", "order",
                                     "syllogisms", "runs", "correct", "no twin"], rows,
          groups=[("sums (\\%)", 4), ("puzzles (\\%)", 2), ("code (\\%)", 3)])
else:                                                   # never leave an old table behind
    table("docs/tab_breakdown.tex", ["model"], [["not yet run"]])
put("BaseLastDigit", f"{100 * bc['last']:.1f}" if rows else None)
put("BaseFirstDigit", f"{100 * bc['first']:.1f}" if rows else None)
put("BaseOrderLast", f"{100 * pb['order_always_last_name']:.1f}" if rows else None)
put("BaseSylMajority", f"{100 * pb['syllogism_majority_answer']:.1f}" if rows else None)

# details of the answers, per model (analysis.py answers and breakdown), for the text
SYL_ANSWERS = ("Yes", "No", "Unknown")
code_ops = lambda body: re.findall(r"[-+*]", body)                  # arithmetic operators, in order


def code_kind(body):
    """Kind of a list function's body: comprehension or counting loop, and its comparison."""
    kind = "comprehension" if "[x" in body else "loop" if "for x in xs" in body else "other"
    return kind, ">" if ">" in body else "<" if "<" in body else ""


for name, tag in [(f"fly_{M}", "FlyM"), (f"degree_{M}", "ShufM"), (f"layered_{M}", "LayM"), (f"frozen_{M}", "FrozM"),
                  (f"gru_{M}", "GruM"), (f"fly_{FS}", "FlyF"), (f"gru_{F}", "GruF")]:
    b, a = ja(f"breakdown_{name}"), ja(f"answers_{name}")
    pct = lambda v: f"{100 * v:.1f}" if b else None
    put(tag + "LastDigit", pct(b["sums"]["all"]["last"]) if b else None)
    put(tag + "FirstDigit", pct(b["sums"]["all"]["first"]) if b else None)
    put(tag + "SumsNoTwinOk", pct(b["sums_strict"]["no_twin"]["exact"]) if b else None)
    put(tag + "OrderWell", pct(b["puzzles"]["by_kind"]["well_formed"]["order"]) if b else None)
    put(tag + "CodeNoTwinOk", pct(b["code"]["no_twin"]["correct"]) if b else None)
    put(tag + "SumsProdOk", pct(b["sums"]["by_op"]["exact"]["*"]) if b else None)
    put(tag + "SumsAddOk", pct(b["sums"]["by_op"]["exact"]["+"]) if b else None)
    put(tag + "SumsSubOk", pct(b["sums"]["by_op"]["exact"]["-"]) if b else None)
    put(tag + "SumsNoIdentityOk", pct(b["sums_strict"]["no_identity"]["exact"]) if b else None)
    put(tag + "SumsNoIdentityN", str(b["sums_strict"]["no_identity"]["n"]) if b else None)
    put(tag + "SylOk", pct(b["puzzles"]["by_kind"]["exact"]["syllogism"]) if b else None)
    put(tag + "OrderOk", pct(b["puzzles"]["by_kind"]["exact"]["order"]) if b else None)
    put(tag + "CodeDistinct", str(len({g for _, _, g in a["code"]})) if a else None)    # different code answers
    prods = [(re.match(r"(\d+)\*(\d+)=", p).groups(), g.rstrip()) for p, _, g in a["math"] if "*" in p] if a else None
    put(tag + "ProdCopy", str(sum(g in xy for xy, g in prods)) if a else None)        # answer equals one of the numbers
    put(tag + "ProdN", str(len(prods)) if a else None)
    if a:
        assert max(len(g) for _, _, g in a["logic"]) <= LOGIC_NEW, "puzzle answers longer than the limit"
    put(tag + "PuzzleStop", pct(np.mean([len(g) < LOGIC_NEW for _, _, g in a["logic"]])) if a else None)
    for ans in ("Yes", "No", "Unknown"):                                   # syllogisms, by their right answer
        put(tag + "Syl" + ans + "N", str(sum(w == ans for _, w, _ in a["logic"])) if a else None)
        put(tag + "Syl" + ans + "Ok", str(sum(w == ans and g == ans for _, w, g in a["logic"])) if a else None)
    # code answers whose kind matches the prompt's function: list code for f(xs), no list for f(a, b)
    put(tag + "CodeForm", str(sum(("def f(xs)" in q) == ("xs" in g or "for x" in g) for q, _, g in a["code"])) if a else None)
    sums = [g.rstrip() for _, _, g in a["math"]] if a else None
    put(tag + "SumsAnswers", str(len(set(sums))) if a else None)         # different answers to the sums
    if a:
        top = Counter(sums).most_common(3)
        put(tag + "SumsTop", ", ".join(x for x, _ in top[:-1]) + f" and {top[-1][0]}")
        right = Counter(p + w for p, w, g in a["math"] if g.rstrip() == w)
        times = {2: " (twice)", 3: " (three times)"}
        items = [f"\\texttt{{{q}}}" + times.get(k, f" ({k} times)" if k > 3 else "") for q, k in right.items()]
        put(tag + "SumsRight", (", ".join(items[:-1]) + " and " + items[-1]) if len(items) > 1 else (items[0] if items else "none"))
    else:
        put(tag + "SumsTop", None)
        put(tag + "SumsRight", None)
    put(tag + "SumsBinary", str(sum(bool(x) and set(x) <= set("01") for x in sums)) if a else None)   # answers made of 0s and 1s
    put(tag + "SumsOkN", str(sum(g.rstrip() == w for _, w, g in a["math"])) if a else None)       # exact sums, count
    put(tag + "SumsRightLength", str(sum(len(g.rstrip()) == len(w) for _, w, g in a["math"])) if a else None)
    # finer partial credit, used for the GRU: first digit of the subtractions (none has a twin in training),
    # syllogism answers by the premise's first word, and the operators and kind of the code answers
    put(tag + "SubFirst", str(sum(bool(g.strip()) and g.strip()[0] == w[0] for p, w, g in a["math"] if "-" in p)) if a else None)
    syl = [(q.split()[0], w, g.strip()) for q, w, g in a["logic"] if w in SYL_ANSWERS] if a else None
    put(tag + "SylNoUnknown", str(sum(f == "No" and g == "Unknown" for f, _, g in syl)) if a else None)
    put(tag + "SylAllYes", str(sum(f == "All" and g == "Yes" for f, _, g in syl)) if a else None)
    put(tag + "SylAllYesOnUnknown", str(sum(f == "All" and w == "Unknown" and g == "Yes" for f, w, g in syl)) if a else None)
    put(tag + "CodeOpOrder", str(sum(code_ops(w) == code_ops(g) for q, w, g in a["code"] if "def f(a, b)" in q)) if a else None)
    code_vars = lambda body: re.findall(r"\b[ab]\b", body)          # variables used, in order
    put(tag + "CodeVarsWrong", str(sum(code_vars(w) != code_vars(g) for q, w, g in a["code"] if "def f(a, b)" in q)) if a else None)
    put(tag + "CodeListKind", str(sum(code_kind(w) == code_kind(g) for q, w, g in a["code"] if "def f(xs)" in q)) if a else None)
    if b:
        top, n_top = next(iter(b["puzzles"]["syllogism_answers"].items()))           # most common answer, first 10 characters
        put(tag + "SylTop", tex(top))
        put(tag + "SylTopN", str(n_top))
    else:
        put(tag + "SylTop", None)
        put(tag + "SylTopN", None)
put("SylN", str(b0["puzzles"]["n_by_kind"]["syllogism"]) if b0 else None)
a0 = ja(f"answers_fly_{M}")                         # the code prompts are the same for every model
put("CodeABN", str(sum("def f(a, b)" in q for q, _, _ in a0["code"])) if a0 else None)
put("CodeN", str(len(a0["code"])) if a0 else None)
put("SumsAll", str(len(a0["math"])) if a0 else None)
put("CodeListN", str(sum("def f(xs)" in q for q, _, _ in a0["code"])) if a0 else None)
if a0:
    subs = [w for p, w, _ in a0["math"] if "-" in p]
    put("SubN", str(len(subs)))
    put("BaseSubFirst", str(Counter(w[0] for w in subs).most_common(1)[0][1]))    # best constant first digit
    by_op = {}
    for p, w, _ in a0["math"]:
        by_op.setdefault(re.search(r"[-+*]", p).group(), []).append(len(w))
    put("BaseLenN", str(sum(Counter(v).most_common(1)[0][1] for v in by_op.values())))   # best constant length per operator
    syl0 = [(q.split()[0], w) for q, w, _ in a0["logic"] if w in SYL_ANSWERS]
    put("SylNoN", str(sum(f == "No" for f, _ in syl0)))
    put("SylAllN", str(sum(f == "All" for f, _ in syl0)))
    put("SylAllUnknownN", str(sum(f == "All" and w == "Unknown" for f, w in syl0)))
else:
    for k in ("SubN", "BaseSubFirst", "BaseLenN", "SylNoN", "SylAllN", "SylAllUnknownN"):
        put(k, None)
put("OrderN", str(b0["puzzles"]["n_by_kind"]["order"]) if b0 else None)


# what the network writes: a verbatim block of samples per model (analysis.py answers)
WIDTH, STORY_CHARS, N_SUMS, N_PUZZLES = 92, 330, 8, 4


def clean(text):
    """Printable ASCII only, so the verbatim block cannot break LaTeX; tabs become spaces."""
    return "".join(ch if 32 <= ord(ch) < 127 or ch == "\n" else "?" for ch in text.expandtabs(4))


def samples_tex(name):
    path = f"docs/samples_{name}.tex"
    a = ja(f"answers_{name}")
    with open(path, "w") as f:
        f.write("% generated by report_numbers.py; do not edit\n\\begin{verbatim}\n")
        if not a:
            f.write("not yet run\n\\end{verbatim}\n")
            return
        lines = ["STORIES (sampled at temperature 0.7; the prompt is the first few words)"]
        for st in a["stories"][:2]:
            st = clean(st)[:STORY_CHARS] + "..."
            for para in st.split("\n"):
                lines += textwrap.wrap(para, WIDTH) or [""]
            lines.append("")
        lines.append("SUMS (greedy, at most 6 characters; the network's answer, then the right one)")
        lines += [f"  {clean(p):<9s}{clean(g) or '(nothing)':<10s} right: {ans}" for p, ans, g in a["math"][:N_SUMS]]
        lines += ["", "LOGIC PUZZLES (greedy, at most 10 characters; the network's answer, then the right one)"]
        for p, ans, g in a["logic"][:N_PUZZLES]:
            lines += textwrap.wrap(clean(p), WIDTH, initial_indent="  ", subsequent_indent="  ")
            lines.append(f"      {clean(g) or '(nothing)':<14s} right: {ans}")
        lines += ["", "CODE (greedy; the comment and first line are the prompt; first three lines written)"]
        p, ref, g = a["code"][0]
        lines += ["  " + l for l in clean(p).splitlines()] + ["  " + l for l in clean(g).splitlines()[:3]]
        f.write("\n".join(lines) + "\n\\end{verbatim}\n")


for name in [f"fly_{M}", f"gru_{M}", f"gru_{F}"] + ([f"fly_{FS}"] if FS else []):
    samples_tex(name)

with open("docs/numbers.tex", "w") as f:
    f.write("% generated by report_numbers.py from the run logs; do not edit\n")
    for k, v in out.items():
        val = v if v is not None else r"\textcolor{red}{??}"
        f.write(f"\\newcommand{{\\{k}}}{{{val}}}\n")
missing = [k for k, v in out.items() if v is None]
print(f"{len(out)} numbers, {len(missing)} missing: {' '.join(missing)}")
