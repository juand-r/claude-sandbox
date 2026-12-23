"""Minimal job queue: keeps at most K jobs running; new jobs can be appended at any time.

Queue file jobs/queue.txt: one job per line, "name | shell command"; lines starting with #
are ignored; the file is re-read every 20 s, so jobs can be added or reordered while it runs.
The number of parallel jobs is read from jobs/k.txt (default --k).

Bookkeeping:
  jobs/started.txt     names of jobs launched (appended)
  jobs/finished.txt    "HH:MM:SS name exit=code" (appended)
  jobs/running/<name>.pid   pid of each job while it runs
  results/logs/<name>.log   the job's output (appended across restarts)

Restart behaviour (the container restarted once and killed every job): a job counts as done
only once it appears in finished.txt. On start-up, a job that was started but never finished
is relaunched if its process is gone (the training scripts resume from their checkpoints),
and adopted if its process is still alive. A job that finished with a non-zero exit code is
not retried automatically.

  nohup python experiments/jobqueue.py --k 2 &
"""
import argparse
import os
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JOBS = ROOT / "jobs"
LOGS = ROOT / "results" / "logs"
PIDS = JOBS / "running"


def read_queue():
    jobs = []
    for line in (JOBS / "queue.txt").read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "|" in line:
            name, cmd = (s.strip() for s in line.split("|", 1))
            jobs.append((name, cmd))
    return jobs


def finished_names():
    f = JOBS / "finished.txt"
    return {l.split()[1] for l in f.read_text().splitlines() if l.strip()} if f.exists() else set()


def alive(pid):
    """True if pid is a live process running one of our jobs (guards against pid reuse
    after a container restart: every job's command line mentions experiments/)."""
    try:
        os.kill(pid, 0)
        status = Path(f"/proc/{pid}/status").read_text().lower()
        cmd = Path(f"/proc/{pid}/cmdline").read_bytes().decode(errors="replace")
    except OSError:
        return False
    return "zombie" not in status and "experiments/" in cmd


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--k", type=int, default=2)
    args = p.parse_args()
    for d in (JOBS, LOGS, PIDS):
        d.mkdir(parents=True, exist_ok=True)
    running = {}       # name -> Popen (our children)
    adopted = {}       # name -> pid (alive jobs from an earlier runner)
    for pf in PIDS.glob("*.pid"):
        name, pid = pf.stem, int(pf.read_text())
        if name not in finished_names() and alive(pid):
            adopted[name] = pid
            print(f"adopted running job {name} (pid {pid})", flush=True)
        else:
            pf.unlink()
    while True:
        for name, proc in list(running.items()):
            if proc.poll() is not None:
                with open(JOBS / "finished.txt", "a") as f:
                    f.write(f"{time.strftime('%H:%M:%S')} {name} exit={proc.returncode}\n")
                (PIDS / f"{name}.pid").unlink(missing_ok=True)
                del running[name]
        for name, pid in list(adopted.items()):
            if not alive(pid):
                # not our child: no exit code; count it as finished only if it wrote final.json
                ok = (ROOT / "results" / name / "final.json").exists()
                with open(JOBS / "finished.txt", "a") as f:
                    f.write(f"{time.strftime('%H:%M:%S')} {name} exit={'0' if ok else 'unknown'}\n")
                (PIDS / f"{name}.pid").unlink(missing_ok=True)
                del adopted[name]
        k_file = JOBS / "k.txt"
        k = int(k_file.read_text().strip()) if k_file.exists() else args.k
        done = finished_names()
        for name, cmd in read_queue():
            if len(running) + len(adopted) >= k:
                break
            if name in done or name in running or name in adopted:
                continue
            log = open(LOGS / f"{name}.log", "a")
            log.write(f"\n=== launched {time.strftime('%Y-%m-%d %H:%M:%S')} ===\n")
            log.flush()
            running[name] = subprocess.Popen(cmd, shell=True, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            (PIDS / f"{name}.pid").write_text(str(running[name].pid))
            with open(JOBS / "started.txt", "a") as f:
                f.write(name + "\n")
            print(f"{time.strftime('%H:%M:%S')} launched {name}", flush=True)
        time.sleep(20)


if __name__ == "__main__":
    main()
