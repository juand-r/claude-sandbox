"""Checkpoint and resume for the training scripts.

The container can restart at any moment (it did once, at 01:33 UTC on Dec 23, and killed
every run). Each training script saves results/<name>/ckpt.pt every few hundred steps and,
when started again with the same name, continues from it.

A checkpoint holds the step, the state dicts of the named modules, the optimizer state, the
global torch RNG state and a dict of loop variables ("extra": elapsed time, best loss, ...).
It is written to a temporary file and renamed, so a crash during the write leaves the
previous checkpoint intact.
"""
import json
import os
from pathlib import Path

import torch


def save_ckpt(path, step, modules: dict, opt, extra=None):
    state = {"step": step, "modules": {k: m.state_dict() for k, m in modules.items()},
             "opt": opt.state_dict(), "rng": torch.get_rng_state(), "extra": extra or {}}
    tmp = Path(str(path) + ".tmp")
    torch.save(state, tmp)
    os.replace(tmp, path)


def load_ckpt(path, modules: dict, opt):
    """Restore modules, optimizer and RNG from path. Returns (step, extra); (0, {}) if absent."""
    if not Path(path).exists():
        return 0, {}
    state = torch.load(path, weights_only=False)
    for k, m in modules.items():
        m.load_state_dict(state["modules"][k])
    opt.load_state_dict(state["opt"])
    torch.set_rng_state(state["rng"])
    print(f"resumed from {path} at step {state['step']}", flush=True)
    return state["step"], state["extra"]


def open_log(path, resume_step):
    """Open a JSONL log for appending. On resume, drop the records written after the
    checkpoint (they belong to steps that will be run again)."""
    path = Path(path)
    if resume_step and path.exists():
        keep = [l for l in path.read_text().splitlines() if l.strip() and json.loads(l)["step"] <= resume_step]
        path.write_text("".join(l + "\n" for l in keep))
        return open(path, "a")
    return open(path, "w")
