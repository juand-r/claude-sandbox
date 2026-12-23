"""The table of surface layers, and how a scan becomes a layer.

Each entry of LAYERS says where a surface comes from, how many metres one repeat covers, and what is changed.  The order is the order of the layers in the game's
texture arrays: new surfaces go to the end.
"""
from dataclasses import dataclass, field

import numpy as np

import materials_fetch as fetch
import materials_gen as gen
from materials_lib import N, blur, cavity, contrast, flatten, from_slopes, height_of, hexa, level, linear, lum, mix, set_mean, shrink, tame, tame_slopes, to_slopes

EVEN = 40                                                          # texels: brightness that changes over more than this is evened out


@dataclass
class Layer:
    name: str
    size: float                                                    # metres covered by one repeat
    source: str                                                    # asset of a library ("ph:", "acg:"), or the name of a function in materials_gen
    colour: object                                                 # wanted mean colour: linear luminance, linear RGB or "#rrggbb"; None = as it is
    own: float = 0.0                                               # share of the picture's own hue that is kept in the mean
    even: float = EVEN                                             # see EVEN; 0 = leave as it is
    punch: float = 1.0                                             # contrast of the colours
    fade: float = 1.0                                              # strength of the colours of single stones against each other: 0 = all of one hue
    lift: float = 0.0                                              # 0..1: how much darkness of the hollows is taken out of the colours (the game shades them itself)
    relief: float = 1.0                                            # factor on the slopes
    calm: float = 0.0                                              # above 0: soften colours that stand out, see tame(); about 1.5 is strong, 3 is mild
    calm_relief: float = 0.0                                       # the same for slopes
    rough: tuple = None                                            # wanted mean roughness, or (mean, factor on the variation)
    crop: tuple = None                                             # x, y, width, height of the part that is used, as shares of the picture
    twice: float = 0.0                                             # pictures twice as wide as high are put above each other twice, the second one shifted by this share
    tint: bool = False                                             # neutral on average: the game multiplies it with the colour of the house
    metal: float = 0.0                                             # how much of the surface reflects as bare metal
    extra: list = field(default_factory=list)                      # further sources used by the function
    note: str = ""


def _part(a, crop):
    if a is None or crop is None:
        return a
    h, w = a.shape[:2]
    x, y, cw, ch = crop
    return a[round(y * h):round((y + ch) * h), round(x * w):round((x + cw) * w)]


def _twice(a, shift):
    return a if a is None or not shift else np.vstack([a, np.roll(a, round(a.shape[1] * shift), axis=1)])


def scan(source, metres, crop=None, twice=0.0, relief=1.0, calm=0.0, n=N):
    """Maps of a library asset at the final size, with heights in metres that belong to the normals."""
    m = {k: _twice(_part(a, crop), twice) for k, a in fetch.load(source).items()}
    albedo = np.maximum(shrink(linear(m["colour"]), n), 1e-4)
    gx, gy = to_slopes(level(m["normal"][..., :2] * 2 - 1))
    sx, sy = shrink(gx, n), shrink(gy, n)
    if calm:
        sx, sy = tame_slopes(sx, sy, calm)
    lost = np.maximum(shrink(gx * gx + gy * gy, n) - sx * sx - sy * sy, 0) * relief ** 2          # fine bumps that no longer fit: they widen the highlight instead
    rough = shrink(m["rough"], n) if m["rough"] is not None else np.full((n, n), 0.8, np.float32)
    rough = np.clip(rough ** 4 + lost, 0, 1) ** 0.25                                               # GGX: alpha^2 = 2 x variance of a slope, alpha = rough^2
    normal = from_slopes(sx * relief, sy * relief)
    height = height_of(normal, metres)
    ao = shrink(m["ao"], n) if m["ao"] is not None else cavity(height, metres)
    return {"albedo": albedo, "normal": normal, "height": height, "rough": rough, "ao": ao}


def finish(e, m):
    """Even brightness, wanted colour and roughness."""
    c = m["albedo"]
    if e.lift:
        c = c / np.maximum(m["ao"], 0.15)[..., None] ** e.lift
    if e.fade != 1:
        grey = lum(c)[..., None] * (c.mean((0, 1)) / lum(c).mean())
        c = mix(grey, c, e.fade)
    if e.even:
        c = flatten(c, e.even)
    if e.calm:
        c = tame(c, e.calm, e.even or EVEN)
    if e.punch != 1:
        c = contrast(c, e.punch)
    m["albedo"] = c if e.colour is None else set_mean(c, hexa(e.colour) if isinstance(e.colour, str) else e.colour, e.own)
    if e.rough is not None:
        mean, gain = e.rough if isinstance(e.rough, tuple) else (e.rough, 1.0)
        r = m["rough"]
        r = r - blur(r, EVEN) if e.even else r - r.mean()
        m["rough"] = np.clip(mean + r * gain, 0.04, 1)
    if e.even:
        m["height"] = m["height"] - blur(m["height"], N / 6)       # slow swells are guesses of the scanner
        m["ao"] = np.clip(m["ao"] / np.maximum(blur(m["ao"], EVEN), 0.05) * m["ao"].mean(), 0, 1)
    top = np.percentile(m["ao"], 97)
    m["ao"] = np.clip(m["ao"] / top, 0, 1)
    return {k: v.astype(np.float32) for k, v in m.items()}


def build(e):
    if ":" in e.source:
        m = scan(e.source, e.size, e.crop, e.twice, e.relief, e.calm_relief)
    else:
        m = getattr(gen, e.source)(e, scan)
    return finish(e, m)


LAYERS = [
    # ---- roads and pavements ----
    Layer("asphalt_smooth", 2.0, "ph:clean_asphalt", 0.080, own=0.35, even=24, punch=0.9),
    Layer("asphalt_worn", 2.0, "acg:Asphalt031", 0.100, own=0.5, even=24, punch=0.9),
    Layer("asphalt_patched", 4.0, "asphalt_patched", 0.088, own=0.4, even=0, extra=["acg:Asphalt031", "ph:asphalt_track"]),
    Layer("concrete_smooth", 2.0, "ph:concrete_floor_worn_001", (0.27, 0.262, 0.25), even=32),
    Layer("concrete_panels", 2.7, "ph:concrete_wall_008", (0.27, 0.262, 0.248), even=90, punch=1.5, relief=1.8),
    Layer("concrete_rough", 3.0, "acg:Concrete044A", (0.235, 0.228, 0.215), even=40, fade=0.35, relief=1.4),
    Layer("sett_small", 2.5, "ph:patterned_cobblestone", (0.135, 0.130, 0.124), even=48),
    Layer("sett_large", 2.52, "acg:PavingStones046", (0.140, 0.136, 0.130), even=64, fade=0.45),
    Layer("paving_slabs", 1.8, "ph:concrete_pavement", (0.215, 0.208, 0.195), even=64),
    Layer("brick_paving", 1.75, "acg:PavingStones118", 0.16, own=1.0, even=64),
    Layer("cobble", 2.4, "ph:cobblestone_floor_08", (0.185, 0.175, 0.160), even=56, fade=0.6),
    Layer("gravel", 1.6, "acg:Gravel041", (0.26, 0.24, 0.20), even=32),
    Layer("ballast", 1.5, "ph:gray_rocks", (0.150, 0.137, 0.120), even=48),
    Layer("dirt", 2.0, "ph:dirt", (0.175, 0.145, 0.108), even=32),
    Layer("sand", 2.5, "acg:Ground054", (0.34, 0.29, 0.205), even=40, relief=0.75, calm=2.0, calm_relief=3.0),
    # ---- soft ground ----
    Layer("grass_short", 1.4, "acg:Grass004", (0.068, 0.092, 0.030), own=0.0, even=24),
    Layer("grass_long", 1.6, "grass_long", (0.072, 0.092, 0.034), even=24),
    Layer("forest_floor", 1.6, "ph:dry_decay_leaves", (0.105, 0.080, 0.056), even=40, calm=1.8),
    Layer("autumn_leaves", 1.8, "acg:Ground040", (0.150, 0.095, 0.042), even=40),
    Layer("rock", 2.4, "ph:marble_rock_01", (0.33, 0.308, 0.262), even=32, calm=1.7, calm_relief=2.7),
    # ---- walls ----
    Layer("plaster_smooth", 2.0, "ph:plastered_wall", 0.45, even=32, tint=True),
    Layer("plaster_rough", 1.8, "ph:white_stucco_02", 0.42, even=32, tint=True),
    Layer("plaster_weathered", 4.0, "plaster_weathered", None, even=0, tint=True, extra=["ph:medieval_red_brick", "ph:plastered_wall", "ph:gravel_concrete"]),
    Layer("plaster_dirty", 3.0, "ph:worn_mossy_plasterwall", 0.36, even=44, fade=0.7, punch=0.8, calm=2.0, tint=True),
    Layer("limestone_ashlar", 3.0, "ph:sandstone_blocks_08", (0.47, 0.41, 0.31), even=90, rough=0.82),
    Layer("limestone_rough", 3.0, "ph:sandstone_blocks_05", (0.36, 0.315, 0.245), even=60, fade=0.5, calm=2.2),
    Layer("sandstone", 3.0, "ph:sandstone_cracks", (0.40, 0.32, 0.215), even=50, fade=0.6, relief=0.7, calm=2.2, calm_relief=3.0),
    Layer("granite", 1.2, "acg:Granite002A", (0.33, 0.325, 0.32), even=24),
    Layer("marble", 1.6, "acg:Marble001", (0.505, 0.493, 0.468), even=60, punch=1.2),
    Layer("brick_red", 1.6, "ph:red_brick", 0.17, own=1.0, even=64),
    Layer("brick_old", 2.0, "ph:medieval_red_brick", 0.16, own=1.0, even=64),
    Layer("brick_yellow", 2.4, "acg:Bricks105", (0.325, 0.234, 0.124), own=0.2, even=64, twice=0.5, punch=1.25, relief=1.4),
    # ---- roofs ----
    Layer("roof_beaver", 2.16, "roof_beaver", "#8a4b38", even=0, calm=1.4),
    Layer("roof_interlocking", 2.6, "ph:clay_roof_tiles_03", "#8f4c34", own=0.3, even=70, calm=2.4),
    Layer("roof_old", 2.16, "roof_old", "#6b4a3c", own=0.3, even=0, calm=1.6),
    Layer("roof_slate", 1.8, "ph:grey_roof_tiles_02", "#4b4e55", even=70),
    Layer("roof_copper", 2.4, "seams_copper", "#6f9a88", even=0),
    Layer("roof_zinc", 2.4, "seams_zinc", "#7d8285", even=0, metal=0.5),
    Layer("roof_bitumen", 3.0, "bitumen", "#4a4a4c", even=0),
    Layer("roof_zsolnay", 2.16, "roof_zsolnay", 0.45, even=0, tint=True),
    # ---- metal, wood, the rest ----
    Layer("metal_corrugated", 1.216, "corrugated", 0.42, even=0, tint=True),
    Layer("metal_painted", 1.5, "ph:green_metal_rust", 0.42, even=32, fade=0.0, calm=1.3, calm_relief=2.5, tint=True),
    Layer("metal_rusted", 1.6, "acg:Rust008", 0.10, own=1.0, even=32, calm=2.5),
    Layer("wood_planks", 1.2, "ph:brown_planks_03", (0.150, 0.118, 0.085), even=60),
    Layer("wood_parquet", 1.8, "acg:WoodFloor053", (0.23, 0.145, 0.075), own=0.5, even=70),
    Layer("wood_painted", 1.6, "ph:distressed_painted_planks", 0.40, even=60, fade=0.15, calm=1.5, tint=True),
    Layer("fabric", 1.0, "acg:Carpet016", 0.35, even=40, tint=True),
    Layer("bark", 1.2, "acg:Bark007", (0.125, 0.100, 0.076), even=40),
    Layer("moss", 1.0, "acg:Moss002", (0.062, 0.088, 0.022), even=24),
    Layer("snow", 2.5, "acg:Snow010A", (0.80, 0.82, 0.86), even=40, relief=0.8, calm=2.5),
    Layer("terrazzo", 1.0, "acg:Terrazzo005", 0.40, own=0.5, even=32),
    Layer("tiles_white", 1.2, "acg:Tiles107", 0.62, own=0.2, even=0),
    # ---- beyond the list that was asked for ----
    Layer("keramit", 1.6, "keramit", (0.30, 0.235, 0.105), even=0),
    Layer("paving_blocks", 2.4, "ph:herringbone_pavement_03", (0.205, 0.198, 0.185), even=64, fade=0.5),
    Layer("concrete_washed", 1.5, "acg:Concrete025", (0.30, 0.28, 0.245), even=32, relief=0.45),
    Layer("gravel_path", 3.0, "acg:Ground062L", (0.245, 0.215, 0.165), even=32),
    Layer("cliff", 12.0, "ph:marble_cliff_05", (0.33, 0.303, 0.26), even=60),
]

# Layers that are rarely seen from close by get half the resolution, so that all of them together stay under 90 MB on the graphics card:
# a layer takes 2.80 MB (two RGBA8 textures of 512 x 512 with mipmaps) or 0.70 MB (256 x 256).
FAR = {"concrete_rough", "gravel", "ballast", "dirt", "sand", "grass_long", "forest_floor", "autumn_leaves", "rock", "sandstone", "granite", "marble", "brick_yellow",
       "roof_interlocking", "roof_old", "roof_slate", "roof_copper", "roof_zinc", "roof_bitumen", "roof_zsolnay", "metal_corrugated", "metal_painted", "metal_rusted",
       "wood_planks", "wood_parquet", "wood_painted", "fabric", "bark", "moss", "snow", "terrazzo", "tiles_white", "concrete_washed", "cliff"}


def texels(e):
    return N // 2 if e.name in FAR else N
