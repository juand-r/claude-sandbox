"""Three simple props to test the system with; the real ones replace them.   python props/samples.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import Kit, export


def lamp(k):
    k.material("steel", "#5b6166", rough=0.55, metal=0.4)
    k.material("glass", "#ffffff", rough=0.3, kind="light", tint=True, lit=1.0)
    if k.lod == 2:
        with k.use("steel"):
            k.box(0.14, 0.14, 9.0)
            k.box(0.25, 1.8, 0.1, 0, -0.9, 9.0, bottom=True)
        return
    with k.use("steel"):
        k.lathe([(0.11, 0), (0.10, 1.2), (0.075, 1.25), (0.045, 9.0)], n=12)
        k.beam((0, 0, 8.9), (0, -1.6, 9.1), 0.06, 0.06)
        k.box(0.28, 0.62, 0.09, 0, -1.7, 9.06, bottom=True)
    with k.use("glass"):
        k.box(0.22, 0.45, 0.02, 0, -1.72, 9.04, bottom=True)


def bollard(k):
    k.material("steel", "#3c4246", rough=0.5, metal=0.3)
    k.material("band", "#e8e8e4", rough=0.5)
    if k.lod == 2:
        with k.use("steel"):
            k.box(0.12, 0.12, 0.95)
        return
    with k.use("steel"):
        k.cylinder(0.06, 0.95, n=12)
    with k.use("band"):
        k.cylinder(0.063, 0.1, z=0.75, n=12)


def bench(k):
    k.material("wood", "#7c5a3a", rough=0.8, pattern="planks", size=(2.0, 0.1))
    k.material("iron", "#2e3a34", rough=0.6)
    if k.lod == 2:
        with k.use("wood"):
            k.box(1.86, 0.5, 0.06, 0, 0, 0.42)
            k.box(1.86, 0.08, 0.4, 0, 0.3, 0.5)
        with k.use("iron"):
            k.box(1.5, 0.3, 0.4)
        return
    with k.use("wood"):
        for i in range(4):
            k.box(1.86, 0.09, 0.04, 0, -0.18 + 0.12 * i, 0.43, bottom=True)
        for i in range(3):
            k.box(1.86, 0.03, 0.09, 0, 0.27 + 0.03 * i, 0.58 + 0.13 * i, bottom=True)
    with k.use("iron"):
        for x in (-0.75, 0.75):
            k.box(0.05, 0.5, 0.43, x, 0, 0)
            k.beam((x, 0.22, 0.43), (x, 0.36, 0.95), 0.05, 0.05)


if __name__ == "__main__":
    for name, f in (("lamp_mast", lamp), ("bollard", bollard), ("bench", bench)):
        export(name, f, group="props", rays=(64, 32, 16))
