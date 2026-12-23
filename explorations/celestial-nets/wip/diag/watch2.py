"""One line when any training starts, ends or prints a warning; and each validation of the runs named in FOLLOW."""
import glob, json, os, re, subprocess, time
S = "/tmp/claude-0/s/090941981747/scratchpad/"
FOLLOW = ("cap4_lr03", "writer_final", "painter_final", "painter_pool")
KEYS = ("val_loss_monitor", "val_loss_monitor_fine", "echo_vs_autograd", "launch_speed_rms", "echo_check", "val_acc",
        "val_nearest_mse", "val_cnn_fd", "test_acc", "cond_class_acc", "cnn_fd", "val_loss")
def running():
    ps = subprocess.run(["pgrep", "-af", "python experiments/train_machine.py"], capture_output=True, text=True).stdout
    return {m.group(2): int(m.group(1)) for m in re.finditer(r"^(\d+) .*?--name (\S+)", ps, re.M)}
def folder(pid):
    return os.readlink(f"/proc/{pid}/cwd") + "/"
def last(where, n):
    rows = [r for r in map(json.loads, open(f"{where}results/{n}/log.jsonl")) if any(k in r for k in KEYS)]
    return rows
short = lambda r: {k: round(v, 4) for k, v in r.items() if k in KEYS and isinstance(v, float)}
known, seen, warned = {}, {}, set()
first = True
while True:
    now = running()
    for n, pid in now.items():
        if n not in known:
            try: known[n] = folder(pid)
            except OSError: continue
            if not first: print("STARTED", n, flush=True)
            seen[n] = -1
    for n in list(known):
        where = known[n]
        try: rows = last(where, n)
        except FileNotFoundError: rows = []
        if seen[n] < 0: seen[n] = len(rows) if first else 0
        if n in FOLLOW:
            for r in rows[seen[n]:]: print(n, r["step"], short(r), flush=True)
        seen[n] = len(rows)
        text = open(f"{where}logs/{n}.log").read()
        if "WARNING" in text and n not in warned:
            warned.add(n); print(n, next(l for l in text.splitlines() if "WARNING" in l)[:200], flush=True)
        if n not in now:
            f = f"{where}results/{n}/final.json"
            print("ENDED", n, "final" if os.path.exists(f) else "", short(json.load(open(f))) if os.path.exists(f) else [(r["step"], short(r)) for r in rows], text.strip().splitlines()[-1][-160:] if "rror" in text[-400:] else "", flush=True)
            del known[n]
    first = False
    time.sleep(20)
