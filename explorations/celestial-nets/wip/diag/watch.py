"""Print a line for each new validation of the writer pilots, the reader and the painter, and one
when a run ends or its log shows an error."""
import json, subprocess, time
S = "/tmp/claude-0/s/090941981747/scratchpad/"
RUNS = {"cap_lr1": S + "snapshots/writer_cap/", "cap_lr03": S + "snapshots/writer_cap/",
        "reader_main": S + "dev/", "painter_main": S + "dev/"}
KEYS = ("val_loss_monitor", "val_loss_monitor_fine", "echo_vs_autograd", "launch_speed_rms", "val_acc", "val_nearest_mse", "val_cnn_fd")
def rows(n):
    return [r for r in map(json.loads, open(f"{RUNS[n]}results/{n}/log.jsonl")) if any(k in r for k in KEYS)]
seen, alive = {n: len(rows(n)) for n in RUNS}, set(RUNS)
while alive:
    time.sleep(20)
    ps = subprocess.run(["pgrep", "-af", "train_machine"], capture_output=True, text=True).stdout
    for n in sorted(alive):
        new = rows(n)
        for r in new[seen[n]:]:
            print(n, r["step"], {k: round(r[k], 4) for k in KEYS if k in r}, "warn" if "WARNING" in open(f"{RUNS[n]}logs/{n}.log").read() else "", flush=True)
        seen[n] = len(new)
        if f"--name {n} " not in ps:
            print(n, "ENDED:", open(f"{RUNS[n]}logs/{n}.log").read().strip().splitlines()[-1][-300:], flush=True)
            alive.discard(n)
