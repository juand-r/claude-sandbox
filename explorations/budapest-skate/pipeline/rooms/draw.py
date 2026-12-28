"""Finds all things and builds the tracer."""
import importlib
import subprocess
import sys

from thing import HERE
from packlib import BUILD  # noqa: E402  (BUDAPEST_BUILD in the environment chooses it; common.BUILD would always be the shared one)

sys.path.append(str(HERE.parent / "props"))                         # the bicycles of the streets stand in shop windows too (last: some files there have the same names as files here)
TOOL = BUILD / "bin" / "roomtracer"
ROOM = (0.075, 0.066, 0.055)                                        # a dim room behind the things, for looking at them
MODULES = ["fronts", "middles", "backs", "lamps", "glass", "own"]


def everything(modules=MODULES):
    for m in modules:
        importlib.import_module(m)


def tool():
    """The tracer, compiled again when its source is newer."""
    src = HERE / "tracer.cpp"
    if not TOOL.exists() or TOOL.stat().st_mtime < max(src.stat().st_mtime, (HERE.parent / "kit" / "meshtool.cpp").stat().st_mtime):
        TOOL.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["g++", "-O3", "-march=native", "-std=c++17", "-w", str(src), "-o", str(TOOL), "-lpthread"], check=True)
    return TOOL
