"""Build web/index.html from web/template.html and a trained Level 0 model.

  python web/build.py --model nc_mnist_h64_free
Requires results/<model>/export.json (from experiments/plot_newtonian.py) and final.json.
Comparison rows are read from the results directories that exist; missing ones are skipped.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"


def test_acc(name, key="test_acc"):
    f = RES / name / "final.json"
    return json.loads(f.read_text())[key] * 100 if f.exists() else None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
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
    html = (ROOT / "web" / "template.html").read_text()
    html = html.replace("/*MODEL_JSON*/", json.dumps(model, separators=(",", ":")))
    html = html.replace("/*EXAMPLES_JSON*/", json.dumps(examples, separators=(",", ":")))
    html = html.replace("/*STATS_JSON*/", json.dumps(stats, separators=(",", ":")))
    (ROOT / "web" / "index.html").write_text(html)
    print("wrote web/index.html", len(html) // 1024, "KB")


if __name__ == "__main__":
    main()
