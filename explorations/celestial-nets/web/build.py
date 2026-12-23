"""Build web/index.html from the page parts in web/parts/ and the trained models.

The page is assembled from one HTML part and one script per band, so that each band can be
edited on its own: head.html (styles and header), classifier.html, generator.html, lm.html,
foot.html, then the scripts classifier.js, generator.js, lm.js (each wrapped in <script>,
last in the body), then tail.html.

  python web/build.py --model nc_mnist_h64_free [--gen flow_mnist_newtonian]
Requires results/<model>/export.json (from experiments/plot_newtonian.py) and final.json.
Comparison rows are read from the results directories that exist; missing ones are skipped.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
PARTS = ROOT / "web" / "parts"
HTML_PARTS = ["head.html", "classifier.html", "generator.html", "lm.html", "foot.html"]
SCRIPT_PARTS = ["classifier.js", "generator.js", "lm.js"]


def assemble():
    """The page template: the HTML parts in order, then each script in its own <script> element."""
    html = "".join((PARTS / n).read_text() for n in HTML_PARTS)
    html += "".join("<script>\n" + (PARTS / n).read_text() + "</script>\n" for n in SCRIPT_PARTS)
    return html + (PARTS / "tail.html").read_text()


CLASSIFIER_LEDE = ("The ink of a digit becomes mass. Sixty-four test particles, launched from positions and "
                   "with velocities found by training, fall through its gravity for three time units. A linear "
                   "read-out of where they end up and how fast they move decides the digit. Nothing else "
                   "computes: no neurons, only Newton's law of gravitation.")
# Page title, search description and lede for each combination of machines on the page.
HEADERS = {
    "reads": {
        "title": "Gravity reads digits",
        "search": ("An interactive page with a machine built only from Newtonian gravity: a handwritten digit "
                   "becomes a mass distribution and trained test particles fall through its gravity; where they "
                   "land decides which digit it is. You draw or pick digits and watch the orbits in 3-D, like a "
                   "planetarium simulation of a neural network."),
        "lede": CLASSIFIER_LEDE,
    },
    "reads+draws": {
        "title": "Gravity reads and draws digits",
        "search": ("An interactive page with two machines built only from Newtonian gravity. In the first, a "
                   "handwritten digit becomes a mass distribution and trained test particles fall through its "
                   "gravity; where they land decides which digit it is. In the second, stars fall through the "
                   "gravity of random noise and their photograph gradually becomes a digit you choose. You draw "
                   "or pick digits, watch the orbits in 3-D, and see noise turn into handwriting, like a "
                   "planetarium simulation of a neural network."),
        "lede": CLASSIFIER_LEDE,
    },
    "reads+draws+writes": {
        "title": "Gravity reads, draws and writes",
        "search": ("An interactive page with three machines built only from Newtonian gravity. In the first, a "
                   "handwritten digit becomes a mass distribution and trained test particles fall through its "
                   "gravity; where they land decides which digit it is. In the second, stars fall through the "
                   "gravity of random noise and their photograph gradually becomes a digit you choose. In the "
                   "third, each character of a text launches a small constellation of bodies that pulls on the "
                   "constellations of later characters, and where the newest constellation ends up predicts the "
                   "next character; trained on Shakespeare's plays, it writes text letter by letter in the "
                   "browser. You draw digits, watch orbits in 3-D, see noise turn into handwriting and watch "
                   "text being written, like a planetarium simulation of a neural network."),
        "lede": ("Three machines in which Newtonian gravity does all the computing between the input and a "
                 "simple read-out. The first reads handwritten digits: the ink becomes mass, and 64 trained test "
                 "particles fall through its gravity; where they end up names the digit. The second draws "
                 "digits: stars fall through the gravity of random noise, and their photograph gradually becomes "
                 "the digit you asked for. The third writes, one character at a time: each character launches "
                 "eight bodies that pull on the bodies of the characters after it, and where the newest bodies "
                 "end up predicts the next character."),
    },
}


def test_acc(name, key="test_acc"):
    f = RES / name / "final.json"
    return json.loads(f.read_text())[key] * 100 if f.exists() else None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    p.add_argument("--gen", default=None, help="star-field generator run with export.json (optional)")
    p.add_argument("--lm", default=None, help="Level 0 language model run with export_lm.json (optional)")
    args = p.parse_args()
    model = json.loads((RES / args.model / "export.json").read_text())
    final = json.loads((RES / args.model / "final.json").read_text()) if (RES / args.model / "final.json").exists() else {}
    examples = json.loads((ROOT / "web" / "examples.json").read_text())
    rows = []
    if final:
        rows.append({"name": f"This system ({final['params']:,} learned numbers)", "acc": final["test_acc"] * 100, "hi": True})
    base = RES / "baselines_pixels_mnist" / "final.json"
    if base.exists():
        b = json.loads(base.read_text())
        rows.append({"name": f"Logistic regression on pixels ({b['logreg']['params']:,})", "acc": b["logreg"]["test_acc"] * 100})
        rows.append({"name": f"Neural net 784-5-10 ({b['mlp_5']['params']:,})", "acc": b["mlp_5"]["test_acc"] * 100})
        if "mlp_100" in b:
            rows.append({"name": f"Neural net 784-100-10 ({b['mlp_100']['params']:,})", "acc": b["mlp_100"]["test_acc"] * 100})
        if "tiny_cnn" in b:
            rows.append({"name": f"Small convolutional net ({b['tiny_cnn']['params']:,})", "acc": b["tiny_cnn"]["test_acc"] * 100})
    for name, label in [("nc_mnist_h64_field", "Same probes, no motion (linear response)"),
                        ("nc_mnist_h64_reservoir", "Untrained random probes, trained read-out")]:
        acc = test_acc(name)
        if acc is not None:
            rows.append({"name": label, "acc": acc})
    floor = 80.0
    stats = {
        "rows": rows, "floor": floor,
        "text": ("Accuracy on the 10,000 MNIST test digits, which played no part in training. "
                 "Numbers in brackets are learned parameters. The gravitational reader beats logistic "
                 "regression, matches a one-hidden-layer neural net with 19 times as many parameters, "
                 "and loses to a small convolutional net with half as many."),
        "note": (f"Bars start at {floor:.0f}% to make the differences visible. "
                 + (f"With four times finer time steps the test accuracy is {final['test_acc_dt_over_4']*100:.2f}% "
                    f"(standard steps: {final['test_acc']*100:.2f}%)." if final else "")),
    }
    html = assemble()
    html = html.replace("/*MODEL_JSON*/", json.dumps(model, separators=(",", ":")))
    html = html.replace("/*EXAMPLES_JSON*/", json.dumps(examples, separators=(",", ":")))
    html = html.replace("/*STATS_JSON*/", json.dumps(stats, separators=(",", ":")))
    gen = None
    if args.gen:
        gen = json.loads((RES / args.gen / "export.json").read_text())
        gfin = RES / args.gen / "final.json"
        if gfin.exists():
            g = json.loads(gfin.read_text())
            n_eval = json.loads((RES / args.gen / "config.json").read_text())["n_eval"]
            gen["quality"] = (f"How often it works: a separate convolutional classifier reads "
                              f"{100 * g['cond_class_acc']:.1f}% of {n_eval} digits generated by this model "
                              f"in PyTorch as the digit that was asked for "
                              f"({g['sample_steps']} flow steps there; the page uses {gen['page_steps']}).")
    html = html.replace("/*GEN_JSON*/", json.dumps(gen, separators=(",", ":")))
    lm = None
    if args.lm:
        lm = json.loads((RES / args.lm / "export_lm.json").read_text())
        n_params = json.loads((RES / args.lm / "final.json").read_text())["params"]
        ngram = json.loads((RES / "baselines_ngram_shakespeare" / "final.json").read_text())
        lm["quality"] = (f"How good it is: {lm['val_loss']:.3f} nats per character on held-out text "
                         f"(lower is better; {n_params:,} learned numbers). Counting which character follows "
                         f"the current one gives {ngram['2-gram']['val_loss']:.3f}; counting what follows "
                         f"the last four characters gives {ngram['5-gram']['val_loss']:.3f}.")
    html = html.replace("/*LM_JSON*/", json.dumps(lm, separators=(",", ":")))
    if args.lm and not args.gen:
        raise SystemExit("--lm without --gen has no page header; add one to HEADERS first")
    header = HEADERS["reads" + ("+draws" if args.gen else "") + ("+writes" if args.lm else "")]
    html = (html.replace("%%TITLE%%", header["title"]).replace("%%SEARCH%%", header["search"])
            .replace("%%LEDE%%", header["lede"]))
    assert "%%" not in html, "unfilled placeholder in template"
    (ROOT / "web" / "index.html").write_text(html)
    print("wrote web/index.html", len(html) // 1024, "KB")


if __name__ == "__main__":
    main()
