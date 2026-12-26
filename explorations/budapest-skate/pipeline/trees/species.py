"""The trees of the game: shapes that are grown (MODELS) and the look of each species (LOOKS: leaf, bark, colours through the year).

The species codes are those of pipeline/objects_species.py (39 species of Budapest).  Several species share a shape.
"""
import numpy as np

from grow import Habit as H

# name: (habit, leaf kind, twig cards near, size of a card against the cell of its leaf kind, kind of twig arrangement, options)
MODELS = {
    "hackberry_s": (H(7.0, 2.6, 0.32, (0.55, 0.45), leader=0.45, limbs=6, limb_angle=0.80, limb_angle_top=0.3, limb_bend=0.25, lumps=20, lump_size=0.34, rounds=((300, 0.10), (900, 0.065), (2000, 0.045)), masses=7, mass_size=0.42, uneven=1.0), "hackberry", 820, 1.0, "twigs", {}),
    "hackberry_m": (H(12.0, 4.6, 0.25, (0.60, 0.42), leader=0.35, limbs=6, limb_angle=0.85, limb_angle_top=0.35, limb_bend=0.30, wobble=0.13, masses=12, mass_size=0.38, uneven=0.9), "hackberry", 1700, 1.12, "twigs", {}),
    "hackberry_l": (H(18.0, 6.6, 0.24, (0.60, 0.42), leader=0.35, limbs=7, limb_angle=0.95, limb_angle_top=0.35, limb_bend=0.35, wobble=0.13, lumps=42, lump_size=0.23, trunk=0.0165, masses=16, mass_size=0.34, uneven=0.8), "hackberry", 2100, 1.42, "twigs", {}),
    "lime_s": (H(7.0, 2.1, 0.30, (0.40, 0.60), leader=0.8, limbs=9, limb_angle=0.95, limb_angle_top=0.3, limb_bend=0.4, forks=1, lumps=22, lump_size=0.36, rounds=((300, 0.11), (900, 0.075), (2000, 0.05)), masses=11, mass_size=0.42, uneven=0.6), "lime", 760, 1.0, "twigs", {}),
    "lime_m": (H(13.0, 3.9, 0.20, (0.42, 0.62), leader=0.80, limbs=11, limb_angle=1.0, limb_angle_top=0.35, limb_bend=0.45, forks=1, lumps=44, masses=16, mass_size=0.38, uneven=0.6), "lime", 1650, 1.10, "twigs", {}),
    "lime_l": (H(21.0, 6.0, 0.18, (0.42, 0.58), leader=0.80, limbs=13, limb_angle=1.05, limb_angle_top=0.35, limb_bend=0.45, forks=2, lumps=52, lump_size=0.22, trunk=0.0165, masses=20, mass_size=0.34, uneven=0.6), "lime", 2100, 1.45, "twigs", {}),
    "plane_m": (H(15.0, 5.4, 0.26, (0.55, 0.45), leader=0.5, limbs=7, limb_angle=0.85, limb_angle_top=0.30, limb_bend=0.35, trunk=0.015, masses=12, mass_size=0.38, uneven=0.9), "plane", 1500, 1.0, "twigs", {}),
    "plane_l": (H(26.0, 9.6, 0.24, (0.62, 0.40), leader=0.30, limbs=7, limb_angle=0.90, limb_angle_top=0.30, limb_bend=0.35, wobble=0.12, lumps=48, lump_size=0.22, trunk=0.0185, masses=16, mass_size=0.34, uneven=0.9), "plane", 2400, 1.35, "twigs", {}),
    "chestnut_m": (H(13.5, 5.0, 0.19, (0.48, 0.52), leader=0.6, limbs=9, limb_angle=1.10, limb_angle_top=0.4, limb_bend=0.60, lumps=36, lump_size=0.27, trunk=0.017, masses=15, mass_size=0.37, uneven=0.6), "chestnut", 1250, 1.05, "twigs", {}),
    "maple_s": (H(7.0, 2.5, 0.30, (0.48, 0.52), leader=0.5, limbs=8, limb_angle=0.85, limb_angle_top=0.3, limb_bend=0.4, lumps=22, lump_size=0.34, rounds=((300, 0.10), (900, 0.065), (2000, 0.045)), masses=8, mass_size=0.42, uneven=1.0), "maple", 760, 0.95, "twigs", {}),
    "maple_m": (H(13.0, 4.6, 0.22, (0.48, 0.50), leader=0.45, limbs=8, limb_angle=0.90, limb_angle_top=0.3, limb_bend=0.4, lumps=38, masses=13, mass_size=0.38, uneven=0.8), "maple", 1600, 1.05, "twigs", {}),
    "ash_m": (H(14.0, 4.2, 0.24, (0.48, 0.52), leader=0.65, limbs=8, limb_angle=0.80, limb_angle_top=0.3, limb_bend=0.45, lumps=34, masses=14, mass_size=0.38, uneven=0.8), "ash", 1300, 1.02, "twigs", {}),
    "ash_l": (H(20.0, 6.0, 0.24, (0.52, 0.48), leader=0.55, limbs=8, limb_angle=0.80, limb_angle_top=0.3, limb_bend=0.45, lumps=42, lump_size=0.24, trunk=0.0155, masses=18, mass_size=0.34, uneven=0.8), "ash", 1750, 1.30, "twigs", {}),
    "robinia_m": (H(15.0, 4.4, 0.30, (0.62, 0.38), leader=0.45, limbs=6, limb_angle=0.62, limb_angle_top=0.25, limb_bend=0.15, wobble=0.18, lumps=22, lump_size=0.29, rough=0.24, trunk=0.0145, masses=11, mass_size=0.36, uneven=1.0), "robinia", 1150, 1.10, "twigs", {}),
    "sophora_m": (H(12.0, 5.0, 0.24, (0.62, 0.38), leader=0.30, limbs=6, limb_angle=0.95, limb_angle_top=0.4, limb_bend=0.30, wobble=0.16, lumps=30, lump_size=0.28, masses=10, mass_size=0.38, uneven=1.0), "robinia", 1500, 1.10, "twigs", {}),
    "poplar_l": (H(25.0, 6.4, 0.18, (0.48, 0.52), leader=0.70, limbs=10, limb_angle=0.75, limb_angle_top=0.3, limb_bend=0.4, lumps=46, lump_size=0.24, rough=0.2, trunk=0.0165, masses=22, mass_size=0.38, uneven=0.6), "poplar", 2000, 1.75, "twigs", {}),
    "lombardy_l": (H(24.0, 2.3, 0.07, (0.18, 0.50), leader=0.92, limbs=34, limb_angle=0.34, limb_angle_top=0.18, limb_bend=0.16, forks=1, limb_length=0.95, lumps=54, lump_size=0.5, hollow=0.2, tropism=0.28, rough=0.1, trunk=0.0150, rounds=((400, 0.30), (1500, 0.20), (2600, 0.14))), "poplar", 1500, 1.35, "twigs", {"droop": -0.45, "side": 0.3}),
    "willow_m": (H(13.0, 5.4, 0.30, (0.55, 0.40), leader=0.30, limbs=7, limb_angle=0.75, limb_angle_top=0.3, limb_bend=-0.55, lumps=30, lump_size=0.28, trunk=0.019, rounds=((400, 0.085), (1100, 0.055), (1600, 0.045)), masses=11, mass_size=0.38, uneven=0.8), "willow", 1500, 1.35, "hanging", {"low": 1.6}),
    "birch_m": (H(12.5, 3.0, 0.24, (0.40, 0.60), leader=0.88, limbs=14, limb_angle=0.70, limb_angle_top=0.3, limb_bend=-0.10, forks=1, lumps=36, trunk=0.0095, wobble=0.12, masses=14, mass_size=0.40, uneven=0.6), "birch", 1300, 1.15, "hanging", {"low": 2.6, "spread": 0.35}),
    "pine_m": (H(14.0, 3.8, 0.36, (0.48, 0.42), leader=0.80, limbs=15, limb_angle=1.35, limb_angle_top=0.6, limb_bend=0.55, forks=2, lumps=26, lump_size=0.27, hollow=0.60, rough=0.22, wobble=0.16, trunk=0.0145, rounds=((500, 0.085), (1500, 0.055), (2600, 0.045)), masses=10, mass_size=0.36, uneven=0.9), "pine", 1500, 1.05, "twigs", {"droop": -0.35}),
    "spruce_m": (H(15.0, 2.9, 0.05, (0.06, 0.86), leader=0.985, limbs=84, limb_angle=1.72, limb_angle_top=0.95, limb_bend=0.30, limb_length=0.92, forks=1, lumps=60, lump_size=0.22, hollow=0.5, tropism=-0.05, rough=0.06, trunk=0.0110, rounds=((300, 0.13), (900, 0.10), (1100, 0.08))), "spruce", 1500, 1.15, "twigs", {"droop": 0.30}),
    "oak_m": (H(13.0, 4.8, 0.25, (0.52, 0.45), leader=0.45, limbs=7, limb_angle=1.05, limb_angle_top=0.4, limb_bend=0.35, wobble=0.18, lumps=32, lump_size=0.28, masses=12, mass_size=0.38, uneven=0.9), "oak", 1650, 1.15, "twigs", {}),
    "oak_l": (H(20.0, 7.0, 0.28, (0.55, 0.42), leader=0.40, limbs=7, limb_angle=1.05, limb_angle_top=0.4, limb_bend=0.32, wobble=0.18, lumps=42, lump_size=0.24, trunk=0.0175, masses=16, mass_size=0.34, uneven=0.9), "oak", 2000, 1.50, "twigs", {}),
    "vase_s": (H(6.5, 2.5, 0.34, (0.62, 0.38), leader=0.12, limbs=4, limb_angle=0.66, limb_angle_top=0.45, limb_bend=0.05, limb_from=0.92, lumps=18, lump_size=0.30, rounds=((300, 0.10), (900, 0.065), (1800, 0.045)), masses=7, mass_size=0.37, uneven=1.0), "robinia", 680, 0.95, "twigs", {}),
    "young_s": (H(6.5, 1.55, 0.36, (0.40, 0.60), leader=0.85, limbs=9, limb_angle=0.75, limb_angle_top=0.3, limb_bend=0.3, forks=1, lumps=18, lump_size=0.36, rounds=((250, 0.13), (700, 0.09), (1300, 0.065)), trunk=0.0085, lean=0.035, masses=8, mass_size=0.40, uneven=0.8), "lime", 420, 0.95, "twigs", {}),
    "small_s": (H(5.0, 2.1, 0.28, (0.50, 0.50), leader=0.25, limbs=6, limb_angle=0.95, limb_angle_top=0.4, limb_bend=0.35, lumps=20, lump_size=0.34, rounds=((300, 0.11), (900, 0.07), (1800, 0.05)), trunk=0.0155, masses=7, mass_size=0.44, uneven=1.0), "small", 900, 0.98, "twigs", {}),
    "globe_s": (H(5.4, 1.8, 0.42, (0.50, 0.50), leader=0.12, limbs=11, limb_angle=0.95, limb_angle_top=0.15, limb_bend=0.12, limb_from=1.0, forks=2, rough=0.04, lumps=26, lump_size=0.30, rounds=((300, 0.11), (900, 0.08), (1600, 0.06)), trunk=0.0130, lean=0.012), "maple", 720, 0.80, "twigs", {}),
    "thuja_s": (H(6.0, 1.05, 0.02, (0.16, 0.55), leader=0.96, limbs=40, limb_angle=0.60, limb_angle_top=0.25, limb_bend=0.35, forks=1, lumps=40, lump_size=0.55, hollow=0.55, tropism=0.25, rough=0.10, trunk=0.0120, rounds=((300, 0.30), (700, 0.22), (900, 0.17))), "thuja", 760, 0.62, "twigs", {"droop": -0.6, "side": 0.3}),
    "bush_s": (H(2.3, 1.4, 0.06, (0.42, 0.55), leader=0.45, limbs=10, limb_angle=0.75, limb_angle_top=0.3, limb_bend=0.25, forks=1, stems=5, lumps=16, lump_size=0.42, rounds=((300, 0.14), (700, 0.10), (900, 0.08)), trunk=0.0080, tip=0.0035), "small", 480, 0.92, "twigs", {}),
    "hedge_s": (None, "small", 230, 0.80, "hedge", {"length": 2.0, "height": 1.5, "width": 0.8}),
}

BARKS = ["plane", "hackberry", "furrowed", "deep", "smooth", "pine", "birch"]


def darker(hex_, k):
    """The colours below were chosen by eye from pictures of sunlit crowns; as a share of reflected light green leaves are darker (8 to 10 percent in the green)."""
    c = np.array([int(hex_[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    l = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) * k
    l = l + (l.mean() - l) * 0.12
    s = np.where(l <= 0.0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - 0.055)
    return "#" + "".join(f"{round(float(v) * 255):02x}" for v in s)


def look(leaf, bark, summer, autumn, autumn2, spring="#86a045", wood=("#4a443c", "#8f8779"), under=1.25, shift=0, evergreen=False, keep=0.0, dense=1.0):
    """under: brightness of the lower side of the leaves; shift: days that this species is later (+) or earlier (-) than the calendar of the game;
    keep: share of dead leaves that stay on in winter; dense: share of the twigs that are drawn."""
    return dict(leaf=leaf, bark=bark, summer=darker(summer, 0.55), autumn=darker(autumn, 0.75), autumn2=darker(autumn2, 0.75), spring=darker(spring, 0.62), wood=wood, under=under, shift=shift, evergreen=evergreen, keep=keep, dense=dense)


GREY = ("#45423d", "#8d877c")
BROWN = ("#3b332b", "#85786a")
# code: (key, shapes, look).  A tree takes a shape of about its own height; where several fit, lots are drawn, so that neighbours differ (choose() in web/src/world/tree_models.js).
LOOKS = {
    1: ("hackberry", ["hackberry_s", "vase_s", "young_s", "hackberry_m", "plane_m", "hackberry_l", "ash_l"], look("hackberry", "hackberry", "#5a7434", "#b9a640", "#8f9440", wood=("#4c4842", "#949086"))),
    2: ("lime", ["lime_s", "young_s", "lime_m", "ash_m", "lime_l"], look("lime", "furrowed", "#557032", "#c9ab35", "#a8973a", wood=GREY, under=1.35)),
    3: ("plane", ["maple_s", "vase_s", "plane_m", "hackberry_m", "plane_l"], look("plane", "plane", "#647c36", "#a98740", "#8d7a3c", wood=("#6d6a55", "#c9c5b0"), under=1.3, shift=6)),
    4: ("chestnut", ["maple_s", "lime_s", "chestnut_m", "maple_m"], look("chestnut", "deep", "#4c6829", "#9a6a2e", "#b08a35", wood=("#40382f", "#83776a"), shift=-10)),
    5: ("maple", ["maple_s", "young_s", "maple_m", "ash_m", "hackberry_l"], look("maple", "furrowed", "#4e6b2c", "#d0a02a", "#c0702a", wood=GREY)),
    6: ("ash", ["maple_s", "vase_s", "young_s", "ash_m", "robinia_m", "ash_l"], look("ash", "furrowed", "#53702f", "#bfa83c", "#8c6a45", wood=("#4d4a42", "#99938a"), shift=4)),
    7: ("sophora", ["vase_s", "hackberry_s", "sophora_m", "robinia_m"], look("robinia", "deep", "#48662d", "#a9a043", "#7f8c3b", wood=BROWN, shift=10)),
    8: ("robinia", ["vase_s", "young_s", "robinia_m", "sophora_m"], look("robinia", "deep", "#5d7a3a", "#a8a04a", "#87903f", wood=("#3d362e", "#8b7f70"), shift=8, dense=0.85)),
    9: ("poplar", ["birch_m", "ash_m", "poplar_l"], look("poplar", "deep", "#5e7a40", "#cbb03a", "#a39a40", wood=("#55534b", "#aaa89c"), under=1.7)),
    10: ("lombardy", ["lombardy_l"], look("poplar", "deep", "#587536", "#c9ae3a", "#a19a3e", wood=GREY)),
    11: ("willow", ["willow_m"], look("willow", "deep", "#78904a", "#b9ae48", "#96a04a", wood=BROWN, under=1.45, shift=-4)),
    12: ("pine", ["pine_m"], look("pine", "pine", "#3a4f30", "#3a4f30", "#445a36", "#4c6338", wood=("#4a3a2f", "#96785f"), under=1.0, evergreen=True)),
    13: ("spruce", ["thuja_s", "spruce_m"], look("spruce", "deep", "#314a30", "#314a30", "#3a5236", "#46603a", wood=("#3f342b", "#7d6c5c"), under=1.0, evergreen=True)),
    14: ("oak", ["maple_s", "hackberry_s", "oak_m", "plane_m", "oak_l"], look("oak", "deep", "#526c2e", "#a07434", "#8b6a35", wood=("#3e3a33", "#8a8376"), shift=6, keep=0.06)),
    15: ("beech", ["lime_s", "lime_m", "ash_m", "lime_l"], look("beech", "smooth", "#4e6d2b", "#b5762c", "#9a6a30", "#8fae48", wood=("#5a5a52", "#9c9c92"), keep=0.03)),
    16: ("birch", ["birch_m"], look("birch", "birch", "#64803c", "#d2b23a", "#b9a63c", wood=("#3a3632", "#dedad0"))),
    17: ("cherry", ["small_s", "maple_s"], look("small", "smooth", "#516b30", "#c0642c", "#c08a34", wood=("#4a3c35", "#8b7468"))),
    18: ("fruit", ["small_s", "vase_s"], look("small", "furrowed", "#5b7539", "#b0983c", "#9a8a3c", wood=GREY)),
    19: ("walnut", ["maple_s", "small_s", "sophora_m", "oak_m"], look("ash", "furrowed", "#5a7636", "#a89a3f", "#85713c", wood=("#55534c", "#a5a196"), shift=8)),
    20: ("hornbeam", ["lime_s", "maple_s", "lime_m"], look("beech", "smooth", "#54722f", "#c2a03a", "#a88a3a", wood=("#4e4e48", "#92928a"), keep=0.05)),
    21: ("thuja", ["thuja_s"], look("thuja", "deep", "#41582c", "#4a582e", "#41582c", "#506a34", wood=BROWN, under=1.0, evergreen=True)),
    22: ("yew", ["thuja_s"], look("spruce", "deep", "#2c4224", "#2c4224", "#324a28", "#3c5530", wood=("#4a3228", "#80604e"), under=1.0, evergreen=True)),
    23: ("ailanthus", ["maple_s", "vase_s", "robinia_m", "sophora_m"], look("ash", "smooth", "#587536", "#b5a545", "#8f8a40", wood=("#55514a", "#a39d92"), shift=6)),
    24: ("cedar", ["pine_m", "oak_l"], look("spruce", "deep", "#42594a", "#42594a", "#4a6252", "#4e6854", wood=GREY, under=1.0, evergreen=True)),
    25: ("elm", ["hackberry_s", "vase_s", "hackberry_m", "plane_m", "hackberry_l"], look("beech", "deep", "#4f6b2e", "#c0a438", "#a09038", wood=GREY)),
    26: ("pear", ["lime_s", "young_s"], look("small", "furrowed", "#4b682c", "#b0502c", "#b8803a", wood=GREY, shift=10)),
    27: ("goldenrain", ["small_s", "vase_s"], look("ash", "furrowed", "#53702e", "#c88a30", "#c0a03a", wood=GREY)),
    28: ("hazel", ["lime_s", "lime_m"], look("lime", "furrowed", "#4f6c30", "#c0a63a", "#a8963a", wood=GREY)),
    29: ("boxelder", ["hackberry_s", "small_s", "vase_s", "sophora_m"], look("ash", "furrowed", "#64803a", "#c4b044", "#a8a044", wood=GREY)),
    30: ("silvermaple", ["maple_s", "maple_m", "poplar_l"], look("maple", "furrowed", "#5c7a3e", "#c9b03e", "#b88a3a", wood=GREY, under=1.7)),
    31: ("locust", ["vase_s", "maple_s", "sophora_m", "robinia_m"], look("robinia", "furrowed", "#607e36", "#cbb038", "#b0a03c", wood=GREY)),
    32: ("purpleplum", ["small_s", "vase_s"], look("small", "smooth", "#4a2a2c", "#6e3028", "#5a2a2a", "#6a3034", wood=("#3e342f", "#786860"), under=1.1)),
    33: ("ginkgo", ["young_s", "birch_m"], look("poplar", "furrowed", "#5e7c36", "#d8b428", "#cbb038", wood=GREY)),
    34: ("mulberry", ["small_s", "hackberry_s"], look("lime", "furrowed", "#56742c", "#bfa83c", "#a0983c", wood=GREY)),
    35: ("alder", ["lime_s", "birch_m"], look("small", "furrowed", "#465f28", "#5f6a30", "#54662c", wood=("#3f3b34", "#7d766a"), shift=8)),
    36: ("globe", ["globe_s"], look("maple", "furrowed", "#4c692b", "#cfa22c", "#b8902e", wood=GREY)),
    37: ("catalpa", ["small_s", "hackberry_s"], look("lime", "furrowed", "#526c33", "#a9a044", "#8c8a40", wood=GREY, shift=12)),
    38: ("magnolia", ["small_s"], look("small", "smooth", "#4b682e", "#a08040", "#8a7a3c", wood=GREY)),
    39: ("giant", ["spruce_m"], look("thuja", "deep", "#3f5630", "#4a5632", "#3f5630", "#4c6638", wood=("#5a3a2a", "#94664e"), under=1.0, evergreen=True)),
    40: ("shrub", ["bush_s"], look("small", "smooth", "#526e30", "#b08a38", "#9a6a34", wood=("#4a443c", "#857c70"))),
    41: ("hedge", ["hedge_s"], look("beech", "smooth", "#46622a", "#7f7434", "#6a6a30", wood=GREY, keep=0.35)),
    42: ("box", ["hedge_s"], look("small", "smooth", "#3a5426", "#3a5426", "#40582a", "#4c6a30", wood=GREY, under=1.0, evergreen=True)),
}
