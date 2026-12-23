"""Wheels that turn: the engine may lay them over the wheels that every body has already (they are 1 % larger and hide them).   python vehicles/road_wheels.py
Frame: the axle is x, the middle of the outer face lies at the origin, outside is +x."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import export  # noqa: E402
from vehicles import road_parts as parts  # noqa: E402
from vehicles.road_pack import squeeze  # noqa: E402


def wheel(rear):
    def build(k):
        parts.materials(k)
        r = 0.478 * 1.01
        if k.lod == 2:
            with k.use("tyre"), k.at(0, 0, 0, roll=-90):
                k.lathe([(r, -0.3), (r, 0.004), (0, 0.004)], 14)
            return
        with k.at(0, 0, -r):
            parts.wheel(k, 0.004, 0, r, 0.31, rear, n=24)
    return build


if __name__ == "__main__":
    for name, rear in (("bus_wheel_front", False), ("bus_wheel_rear", True)):
        export(name, wheel(rear), group="vehicles", rays=(48, 24, 16), info=dict(r=0.478), solid_level=2)
        print(f"    {squeeze(name) / 1024:.0f} KB")
