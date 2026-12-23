"""Collect every finished run (results/<name>/final.json) into one markdown table,
docs/runs.md, which the PDF build appends to the report as Appendix B.

  python experiments/summarize_runs.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"

# which script made a run, recognised from its config.json
KINDS = [("classifier (Level 0)", lambda c: "probes" in c and "sim_steps" not in c and "readout" in c and "arch" not in c),
         ("generator", lambda c: "n_eval" in c),
         ("language model", lambda c: "ctx" in c),
         ("vision transformer", lambda c: "patch" in c and "n_eval" not in c)]


def kind_of(cfg):
    for name, test in KINDS:
        if test(cfg):
            return name
    return "other"


def metric(kind, f):
    if kind == "classifier (Level 0)" or kind == "vision transformer":
        return f"test accuracy {100 * f['test_acc']:.2f}%"
    if kind == "language model":
        return f"val loss {f['final_val_loss']:.3f} nats/char"
    if kind == "generator":
        return (f"class accuracy {100 * f['cond_class_acc']:.1f}%, CNN-FD {f['cnn_fd']:.1f} "
                f"(floor {f['cnn_fd_real_floor']:.1f})")
    return ""


def main():
    rows = []
    for d in sorted(RES.iterdir()):
        fin, cfg = d / "final.json", d / "config.json"
        if not (fin.exists() and cfg.exists()):
            continue
        f, c = json.loads(fin.read_text()), json.loads(cfg.read_text())
        k = kind_of(c)
        hours = f.get("train_time_s", 0) / 3600
        note = ""
        if "note" in f:      # --eval_only: final.json timed the evaluation; take training time from the log
            log = [json.loads(l) for l in (d / "log.jsonl").read_text().splitlines() if l.strip()]
            hours = log[-1]["time"] / 3600
            note = " (final evaluation rerun after the restart)"
        rows.append(f"| `{d.name}` | {k} | {f.get('params', ''):,} | {metric(k, f)}{note} | {hours:.2f} |")
    out = ["# Appendix B. All runs", "",
           "Every run with a `final.json`, in alphabetical order. Parameters are as counted by the "
           "training script (for the field control this includes 192 unused launch velocities). "
           "Training time is wall-clock hours on 2 threads, with another job running.", "",
           "| run | kind | parameters | result | hours |",
           "|:--------------------|:-------------|-------:|:------------------------------------|-----:|"] + rows
    (ROOT / "docs" / "runs.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
