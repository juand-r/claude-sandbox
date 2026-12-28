"""How each kind of ground looks: which surface texture, which colour.  Used by the near ground (pack_ground.py -> web/src/world/ground.js), by the far ground
(pack_albedo.py) and by the game, which takes the sound and the feel of rolling from the name.

A look: (texture layer of docs/sources/materials.md, colour or None for that of the layer, mode)
  colour  linear red, green, blue: the average of the surface, so near and far ground agree
  mode    "pattern": laid along a direction (slabs, setts, planks); "free": without direction, drawn without a visible repeat; "mix": several surfaces in patches,
          put together by the shader
The number of a look is stored in the region files: add new ones at the end.
"""
import json

import common
import squares

LOOKS = {
    "asphalt": ("asphalt_worn", (0.098, 0.097, 0.098), "free"),                      # carriageways
    "asphalt_walk": ("asphalt_smooth", (0.150, 0.147, 0.142), "free"),               # mastic asphalt of the pavements, grey with age
    "slabs": ("paving_slabs", (0.215, 0.208, 0.194), "pattern"),
    "blocks": ("paving_blocks", (0.205, 0.198, 0.184), "pattern"),
    "sett_small": ("sett_small", (0.140, 0.135, 0.127), "pattern"),
    "sett_large": ("sett_large", (0.145, 0.140, 0.131), "pattern"),
    "cobble": ("cobble", (0.180, 0.171, 0.155), "pattern"),
    "keramit": ("keramit", (0.300, 0.235, 0.105), "pattern"),
    "brick": ("brick_paving", (0.240, 0.138, 0.095), "pattern"),
    "concrete": ("concrete_smooth", (0.250, 0.244, 0.231), "free"),
    "concrete_plates": ("concrete_rough", (0.225, 0.219, 0.206), "pattern"),
    "stone": ("granite", (0.300, 0.290, 0.268), "pattern"),
    "gravel": ("gravel", (0.250, 0.231, 0.192), "free"),
    "gravel_fine": ("gravel_path", (0.245, 0.214, 0.162), "free"),
    "ballast": ("ballast", (0.150, 0.137, 0.119), "free"),
    "dirt": ("dirt", (0.180, 0.150, 0.110), "free"),
    "sand": ("sand", (0.338, 0.291, 0.205), "free"),
    "clay": ("sand", (0.290, 0.115, 0.060), "free"),                                 # tennis courts
    "tartan": ("asphalt_smooth", (0.225, 0.080, 0.056), "free"),                     # running tracks, playgrounds, faded by sun and dust
    "rubber": ("asphalt_smooth", (0.055, 0.056, 0.058), "free"),
    "turf": ("grass_short", (0.035, 0.105, 0.028), "free"),                          # artificial grass
    "grass": ("grass_short", (0.060, 0.099, 0.029), "free"),                         # watered; how a lawn dries depends on green / red: LAWN in web/src/world/grass_shaders.js
    "meadow": ("grass_long", (0.078, 0.100, 0.038), "free"),
    "verge": ("grass_short", (0.082, 0.100, 0.040), "free"),                         # strips beside streets, dry and trodden
    "forest": ("forest_floor", (0.098, 0.078, 0.053), "free"),
    "scrub": ("grass_long", (0.056, 0.076, 0.028), "free"),
    "garden": ("grass_short", (0.064, 0.095, 0.033), "mix"),
    "cemetery": ("grass_short", (0.085, 0.105, 0.050), "mix"),
    "yard": ("grass_short", (0.098, 0.108, 0.056), "mix"),                           # plots of the family houses: grass, paths, paving
    "court": ("concrete_smooth", (0.170, 0.160, 0.140), "mix"),                      # yards of the town houses: asphalt, concrete, keramit
    "playground": ("gravel_path", (0.210, 0.165, 0.115), "free"),
    "rock": ("rock", (0.285, 0.257, 0.207), "free"),
    "wood": ("wood_planks", (0.150, 0.118, 0.085), "pattern"),
    "metal": ("metal_painted", (0.120, 0.122, 0.125), "pattern"),
    "grass_paver": ("sett_large", (0.125, 0.130, 0.080), "pattern"),
    "granite_stairs": ("concrete_washed", (0.270, 0.258, 0.232), "free"),
    "water": (None, (0.030, 0.038, 0.032), "free"),
    "bridge": ("concrete_rough", (0.200, 0.196, 0.186), "free"),
    "kerb": ("granite", (0.290, 0.283, 0.268), "free"),
    "quay": ("limestone_rough", (0.250, 0.230, 0.195), "free"),
    "bed": ("dirt", (0.090, 0.080, 0.055), "free"),
    "masonry": ("limestone_rough", (0.215, 0.200, 0.172), "pattern"),                # stone on steep banks and walls (ground_slopes.py), laid in level courses
    "sett_dark": ("sett_large", (0.092, 0.092, 0.096), "pattern"),                   # courts of Buda Castle
    # Squares with a paving of their own (squares.py): the pattern is in web/src/world/paving.js, the colour here is its average.
    "trinity": ("sett_large", (0.126, 0.129, 0.132), "pattern"),
    "bastion": ("granite", (0.206, 0.208, 0.201), "pattern"),
    "basilica": ("sett_small", (0.173, 0.156, 0.139), "pattern"),
    "nyugati": ("granite", (0.259, 0.222, 0.179), "pattern"),
    "kossuth": ("granite", (0.234, 0.225, 0.206), "pattern"),
    "heroes": ("granite", (0.148, 0.149, 0.142), "pattern"),
    "vorosmarty": ("granite", (0.188, 0.177, 0.160), "pattern"),
    "vaci": ("granite", (0.196, 0.157, 0.137), "pattern"),
    "deak": ("granite", (0.248, 0.248, 0.241), "pattern"),
    "zrinyi": ("sett_small", (0.179, 0.171, 0.158), "pattern"),
    "herzl": ("brick_paving", (0.266, 0.129, 0.084), "pattern"),
    "szell": ("granite", (0.265, 0.256, 0.235), "pattern"),
    "kalvin": ("granite", (0.149, 0.136, 0.121), "pattern"),
    "marc15": ("granite", (0.239, 0.228, 0.203), "pattern"),
    "liszt": ("granite", (0.113, 0.114, 0.113), "pattern"),
    "jnador": ("granite", (0.245, 0.234, 0.212), "pattern"),
    "ferenciek": ("granite", (0.221, 0.210, 0.188), "pattern"),
}
NAMES = list(LOOKS)
NUMBER = {n: i for i, n in enumerate(NAMES)}
MODES = ("pattern", "free", "mix")

# word of OpenStreetMap or of the ground step -> look
BY_SURFACE = {
    "asphalt": "asphalt", "chipseal": "asphalt", "paved": "slabs", "paving_stones": "slabs", "tiles": "slabs", "sett": "sett_small", "cobblestone": "cobble", "unhewn_cobblestone": "cobble",
    "cobblestone:flattened": "sett_large", "bricks": "brick", "brick": "brick", "concrete": "concrete", "concrete:lanes": "concrete_plates", "concrete:plates": "concrete_plates", "plates": "concrete_plates",
    "stone": "stone", "grass_paver": "grass_paver", "gravel": "gravel", "pebblestone": "gravel", "fine_gravel": "gravel_fine", "compacted": "gravel_fine", "unpaved": "gravel_fine", "ballast": "ballast",
    "dirt": "dirt", "ground": "dirt", "earth": "dirt", "mud": "dirt", "sand": "sand", "clay": "clay", "tartan": "tartan", "rubber": "rubber", "acrylic": "tartan", "artificial_turf": "turf",
    "grass": "grass", "meadow": "meadow", "golf": "grass", "dog_park": "verge", "verge": "verge", "forest": "forest", "broadleaved": "forest", "needleleaved": "forest", "mixed": "forest", "scrub": "scrub",
    "shrubbery": "scrub", "garden": "garden", "flowerbed": "garden", "allotments": "yard", "cemetery": "cemetery", "bare_rock": "rock", "rock": "rock", "wood": "wood", "metal": "metal", "metal_grid": "metal",
    "soccer": "grass", "tennis": "clay", "basketball": "asphalt", "table_tennis": "asphalt", "multi": "tartan", "equestrian": "sand",
}
# class -> look where the surface is not known
BY_CLASS = {
    "road": "asphalt", "sidewalk": "asphalt_walk", "plaza": "slabs", "setts": "sett_small", "path": "gravel_fine", "ballast": "ballast", "tram_paved": "asphalt", "tram_grass": "grass", "parking": "asphalt",
    "concrete": "concrete", "bridge_deck": "asphalt", "stairs": "granite_stairs", "yard": "yard", "grass": "grass", "forest": "forest", "scrub": "scrub", "garden": "garden", "cemetery": "cemetery",
    "dirt": "dirt", "sand": "sand", "pitch": "turf", "playground": "playground", "court": "court", "rock": "rock", "water": "water", "kerb": "kerb", "quay": "quay", "bed": "bed",
}
# (class, surface) where the class changes the look of the surface
SPECIAL = {
    ("sidewalk", "asphalt"): "asphalt_walk", ("plaza", "asphalt"): "asphalt_walk", ("path", "asphalt"): "asphalt_walk", ("stairs", "asphalt"): "asphalt_walk", ("stairs", "concrete"): "granite_stairs",
    ("stairs", "paving_stones"): "stone", ("stairs", "stone"): "stone", ("road", "paving_stones"): "blocks", ("parking", "paving_stones"): "blocks", ("road", "sett"): "sett_large", ("tram_paved", "sett"): "sett_large",
    ("tram_paved", "concrete"): "concrete_plates", ("water", ""): "water",
    ("setts", "stone"): "sett_large",                                                # the quays (ground_partition.quays): worn granite and basalt
}


def look(cls, surface):
    """Name of the look for a ground class (packlib.GROUND) and a surface word."""
    if cls in ("water", "bed", "kerb", "quay"):
        return cls
    if (cls, surface) in SPECIAL:
        return SPECIAL[cls, surface]
    return BY_SURFACE.get(surface) or BY_CLASS[cls]


def export():
    """For city/index.json: one entry for each look; layer = -1: no texture; at, front: frame of the pattern of a square (squares.py)."""
    layers = {x["name"]: x for x in json.loads((common.DATA / "tex/materials.json").read_text())["layers"]}
    out = []
    for n, (layer, colour, mode) in LOOKS.items():
        if layer and layer not in layers:
            raise KeyError(f"look {n}: no texture layer {layer}")
        out.append({"name": n, "layer": layers[layer]["layer"] if layer else -1, "colour": list(colour or layers[layer]["albedo"]), "mode": MODES.index(mode)})
        if squares.frame(n):
            (e, north), front = squares.frame(n)
            out[-1].update(at=[e, north], front=front)
    return out
