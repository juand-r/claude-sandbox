"""Minimal job queue: keeps at most K jobs running; new jobs can be appended at any time.

The number of parallel jobs can be changed while running by writing it to jobs/k.txt.
Queue file format: one job per line, "name | shell command". Lines starting with # are
ignored. A job runs once; its output goes to results/logs/<name>.log. Started jobs are
recorded in jobs/started.txt, finished ones (with exit code) in jobs/finished.txt.

  nohup python experiments/jobqueue.py --k 2 &
"""
import argparse
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JOBS = ROOT / "jobs"
LOGS = ROOT / "results" / "logs"


def read_queue():
    jobs = []
    for line in (JOBS / "queue.txt").read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "|" in line:
            name, cmd = (s.strip() for s in line.split("|", 1))
            jobs.append((name, cmd))
    return jobs


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--k", type=int, default=2)
    args = p.parse_args()
    JOBS.mkdir(exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    started_file = JOBS / "started.txt"
    started = set(started_file.read_text().split()) if started_file.exists() else set()
    running = {}
    while True:
        for name, proc in list(running.items()):
            if proc.poll() is not None:
                with open(JOBS / "finished.txt", "a") as f:
                    f.write(f"{time.strftime('%H:%M:%S')} {name} exit={proc.returncode}\n")
                del running[name]
        k_file = JOBS / "k.txt"
        k = int(k_file.read_text().strip()) if k_file.exists() else args.k
        for name, cmd in read_queue():
            if len(running) >= k:
                break
            if name in started:
                continue
            log = open(LOGS / f"{name}.log", "w")
            running[name] = subprocess.Popen(cmd, shell=True, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            started.add(name)
            with open(started_file, "a") as f:
                f.write(name + "\n")
        time.sleep(20)


if __name__ == "__main__":
    main()
