"""The facade pieces of Budapest as numbers: openings, joinery and relief of about 80 window axes, gates, shop fronts and balconies.

Frame of a piece: x = 0 middle of the axis, z = 0 floor of the storey (ground floor: pavement), z = cell height the floor above; metres.
out: how far the front face stands before the wall, in centimetres (negative: behind the wall).  Parts are listed from back to front.
Sizes come from measures.py where the note names houses; depths marked "typical" in depths_from are building practice, not measured.
"""
P = []                      # the pieces, the index in this list is the number of the piece

OLD = dict(kind="double casement in a box frame, transom light above", sashes=2, transom=0.73, frame=0.06, post=0.12, rail=0.16, bar=0.03, panes=0)
WHITE = dict(OLD, kind="replacement of the old window in the same division", post=0.16, rail=0.16)
BAROQUE = dict(kind="double casement, small panes", sashes=2, transom=0.64, frame=0.07, post=0.10, rail=0.11, bar=0.03, panes=1)
WIDE3 = dict(kind="three lights, transom lights divided", sashes=3, transom=0.74, frame=0.07, post=0.10, rail=0.12, bar=0.03, panes=0)
MODERN2 = dict(kind="two casements without transom", sashes=2, transom=0, frame=0.06, post=0.12, rail=0, bar=0, panes=0)
MODERN3 = dict(MODERN2, kind="three casements without transom", sashes=3)
MODERN4 = dict(MODERN2, kind="two pairs of casements, thicker post in the middle", sashes=4)
PANEL2 = dict(kind="one wide tilting leaf and one narrow casement", sashes=2, transom=0, frame=0.07, post=0.12, rail=0, bar=0, panes=0, split=0.62)
PVC2 = dict(kind="plastic window, two leaves", sashes=2, transom=0, frame=0.08, post=0.14, rail=0, bar=0, panes=0)
DARK2 = dict(kind="slim aluminium window, two leaves", sashes=2, transom=0, frame=0.06, post=0.09, rail=0, bar=0, panes=0)
SINGLE = dict(kind="one pane", sashes=1, transom=0, frame=0.06, post=0, rail=0, bar=0, panes=0)
STEEL = dict(kind="steel sash with small panes", sashes=1, transom=0, frame=0.05, post=0, rail=0, bar=0.03, panes=0, grid=[0.45, 0.45])


def r(v):
    return round(float(v), 3)


def opening(w, h, sill, shape="rect", rise=0.0, x=0.0, depth=15, fill="window", joinery=None):
    return dict(shape=shape, x=r(x), sill=r(sill), w=r(w), h=r(h), rise=r(w / 2 if shape == "arched" else rise), depth_cm=depth, fill=fill, joinery=joinery)


def part(k, what, x, z, w, h, out, mat="trim", **more):
    return dict(k=k, what=what, x=r(x), z=r(z), w=r(w), h=r(h), out=out, mat=mat, **more)


def frame(o, b, out=6, profile="moulded", mat="trim", bottom=False, what="surround", **more):
    """Band around an opening (of its shape), without the lower side unless bottom is set."""
    return part("frame", what, o["x"], o["sill"], o["w"], o["h"], out, mat, b=b, shape=o["shape"], rise=o["rise"], profile=profile, bottom=bottom, **more)


def sill(o, over=0.12, h=0.11, out=13, mat="trim", **more):
    return part("box", "sill", o["x"], o["sill"] - h, o["w"] + 2 * over, h, out, mat, profile="sill", **more)


def band(what, x, z, w, h, out, profile="hood", mat="trim", **more):
    return part("band", what, x, z, w, h, out, mat, profile=profile, **more)


def pair(k, what, dx, z, w, h, out, mat="trim", x=0.0, **more):
    return [part(k, what, x + s * dx, z, w, h, out, mat, **more) for s in (-1, 1)]


def rail(what, w, h, out, z=0.0, mat="iron", pitch=0.13, d=0.016, x=0.0, **more):
    return part("bars", what, x, z, w, h, out, mat, pitch=pitch, d=d, **more)


def balusters(what, w, z, h, out, pitch=0.20, d=0.14, x=0.0, mat="trim", **more):
    return part("balusters", what, x, z, w, h, out, mat, pitch=pitch, d=d, **more)


def piece(name, title, role, cell, openings, parts, note, tags, houses=(), special=None, priority=1, depths="typical", **more):
    flat = []
    for q in parts:
        flat += q if isinstance(q, list) else [q]
    P.append(dict(index=len(P), name=name, title=title, role=role, cell=list(cell), priority=priority, tags=list(tags), special=special,
                  openings=openings, parts=flat, note=note, seen_at=list(houses), depths_from=depths, **more))


# ---------------------------------------------------------------- 0: nothing
piece("blank", "Wall without opening", "blind", (2.8, 4.4), [], [], "Plain wall. Used for end piers, fire walls and blind axes.", ["all"])

# ---------------------------------------------------------------- eclectic apartment houses, 1860-1914
ECL = (2.8, 4.4)
o = opening(1.07, 2.25, 0.90, joinery=OLD)
piece("ecl_hood", "Window with a straight hood on two brackets", "upper", ECL, [o], [
    part("box", "apron field", 0, 0.28, 1.20, 0.42, 3), pair("box", "small brackets under the sill", 0.62, 0.40, 0.16, 0.38, 10), sill(o, 0.30, 0.12, 14),
    frame(o, 0.20), part("ornament", "frieze with a garland", 0, 3.36, 1.45, 0.26, 4, motif="garland"),
    pair("console", "brackets of the hood", 0.80, 3.05, 0.18, 0.57, 22, foot=6), band("hood", 0, 3.62, 2.20, 0.28, 32)],
    "The standard window of the first and second floor. The hood is wide: 75 to 85 % of the axis. Its shadow falls on the frieze and on the upper third of the "
    "surround. The top of the hood is black with soot on houses that were not cleaned.", ["eclectic", "rendered", "main", "upper"], ["Andrássy út 9", "Ferenc körút 16", "Ferenc körút 28"])
o = opening(1.15, 2.45, 0.75, joinery=OLD)
piece("ecl_pediment", "Main floor window with a triangular pediment", "upper", ECL, [o], [
    part("panel", "ground of the blind balustrade", 0, 0.06, 1.75, 0.58, -4), balusters("blind balustrade", 1.60, 0.10, 0.48, 6), band("rail on it, also the sill", 0, 0.62, 2.00, 0.13, 14, "sill"),
    pair("pilaster", "flat pilasters", 0.74, 0.75, 0.24, 2.62, 8, cap=0.22, base=0.14), frame(o, 0.06, 3), pair("console", "brackets", 0.76, 3.02, 0.20, 0.46, 24, foot=8),
    band("entablature", 0, 3.46, 2.30, 0.20, 26), part("pediment", "pediment", 0, 3.66, 2.40, 0.50, 34, shape="triangle", b=0.13, field=6)],
    "First floor (main floor) of richer houses and of side axes. The pediment is flat, its height is a fifth of its width.", ["eclectic", "rendered", "main", "rich"],
    ["Andrássy út 9", "Teréz körút 27", "Andrássy út 31"])
o = opening(1.05, 2.20, 0.90, joinery=WHITE)
piece("ecl_segment", "Window with a segmental pediment on brackets", "upper", ECL, [o], [
    sill(o, 0.26, 0.12, 14), frame(o, 0.17), part("ornament", "small relief in the frieze", 0, 3.30, 1.10, 0.22, 4, motif="scroll"),
    pair("console", "brackets", 0.72, 3.06, 0.20, 0.44, 22, foot=6), part("pediment", "segmental pediment", 0, 3.50, 2.10, 0.42, 32, shape="segment", b=0.13, field=5)],
    "Alternates with the triangular pediment (A-B-A) or stands alone on the second floor.", ["eclectic", "rendered", "upper", "top"],
    ["Teréz körút 27", "Belgrád rakpart 19"])
o = opening(1.14, 2.25, 0.90, "arched", joinery=dict(OLD, transom=0.70))
piece("ecl_arch_ring", "Round arched window in a ring of wedge stones", "upper", (2.9, 4.4), [o], [
    band("string course that is also the sill", 0, 0.74, 2.90, 0.16, 14, "string"), part("frame", "ring and side blocks", 0, 0.90, 1.14, 2.25, 7, b=0.36, shape="arched", rise=0.57, profile="blocks", bottom=False, blocks=0.21),
    part("console", "key stone", 0, 3.02, 0.32, 0.66, 18, foot=9)],
    "Neo-Renaissance house, all upper floors alike. The blocks of the ring are cut to flat pyramids or have open joints. The wall between is jointed as ashlar (rustic 4).",
    ["eclectic", "rendered", "upper", "main", "ashlar"], ["Andrássy út 17"])
o = opening(1.00, 2.20, 0.90, "arched", joinery=WHITE)
piece("ecl_arch_hood", "Round arched window between colonnettes, straight hood", "upper", ECL, [o], [
    sill(o, 0.36, 0.14, 15), pair("column", "colonnettes", 0.64, 0.90, 0.15, 1.62, 10, cap=0.16, base=0.10), pair("box", "imposts", 0.64, 2.52, 0.26, 0.12, 13),
    frame(o, 0.17), part("console", "key stone", 0, 2.98, 0.20, 0.30, 14, foot=8), band("hood", 0, 3.44, 1.95, 0.22, 26)],
    "Second or third floor. Without colonnettes on plainer houses.", ["eclectic", "rendered", "upper", "top"], ["Belgrád rakpart 19", "Teréz körút 27", "Ferenc körút 16"])
o = opening(1.03, 2.05, 0.90, joinery=OLD)
piece("ecl_frame", "Top floor window in a flat frame", "upper", ECL, [o], [
    sill(o, 0.24, 0.11, 13), frame(o, 0.22, 5, ears=0.06), band("small cornice on the frame", 0, 3.17, 1.62, 0.13, 13)],
    "Last floor. Window lower than on the floors below, ornament flatter. Often stands on a string course.", ["eclectic", "rendered", "top", "plain"],
    ["Andrássy út 9", "Andrássy út 31"])
o = opening(1.08, 2.15, 0.90, joinery=WHITE)
piece("ecl_cartouche", "Window in an eared frame with a cartouche", "upper", (2.5, 4.4), [o], [
    sill(o, 0.22, 0.11, 13), frame(o, 0.20, 6, ears=0.08), part("ornament", "cartouche with a head or shell", 0, 3.06, 0.56, 0.52, 13, motif="cartouche"),
    band("curved cornice", 0, 3.48, 1.35, 0.12, 18)],
    "Around 1890-1905, neo-Baroque. The cartouche breaks through the lintel.", ["eclectic", "rendered", "brick", "upper", "top", "1890s"], ["Ferenc körút 16", "Ferenc körút 18"])
W2 = [opening(0.92, 2.25, 0.90, x=s * 0.62, joinery=WHITE) for s in (-1, 1)]
FIELD = opening(2.16, 2.25, 0.90)
piece("ecl_pair_hood", "Pair of windows in one frame, common hood", "upper", (4.2, 4.4), W2, [
    band("common sill", 0, 0.78, 2.70, 0.12, 14, "sill"), frame(FIELD, 0.20), part("pilaster", "pier between the windows", 0, 0.90, 0.24, 2.25, 6, cap=0.18, base=0.0),
    part("ornament", "frieze with scrolls", 0, 3.38, 2.30, 0.26, 5, motif="scroll"), pair("console", "brackets", 1.28, 3.05, 0.20, 0.60, 22, foot=6), band("hood", 0, 3.65, 3.30, 0.28, 32)],
    "Paired windows are the rule on wider axes of the Great Boulevard, 1890-1900. Rhythm: paired, single, paired.", ["eclectic", "rendered", "pair", "main", "upper", "top"],
    ["Ferenc körút 34", "Andrássy út 74", "Ferenc körút 18"])
piece("ecl_pair_segment", "Pair of windows under one segmental pediment", "upper", (4.2, 4.4), W2, [
    band("common sill", 0, 0.78, 2.70, 0.12, 14, "sill"), frame(FIELD, 0.20), part("pilaster", "pier between the windows", 0, 0.90, 0.24, 2.25, 6, cap=0.18, base=0.0),
    pair("console", "brackets", 1.26, 3.08, 0.22, 0.44, 24, foot=6), band("entablature", 0, 3.46, 2.95, 0.14, 24),
    part("pediment", "segmental pediment with a shell", 0, 3.60, 3.05, 0.56, 34, shape="segment", b=0.14, field=5, motif="shell")],
    "The accented axis of a house with paired windows, above the gate or at both ends.", ["eclectic", "rendered", "pair", "main", "rich"], ["Ferenc körút 18", "Ferenc körút 34"])
L2 = [opening(0.60, 2.05, 0.90, "arched", x=s * 0.41, depth=20, joinery=dict(SINGLE, transom=0)) for s in (-1, 1)]
piece("ecl_bifora", "Twin arched lights with a column under one arch", "upper", (3.06, 5.0), L2, [
    part("frame", "wedge stones of the outer arch", 0, 0.90, 1.95, 2.78, 6, b=0.36, shape="arched", rise=0.975, profile="blocks", bottom=False, blocks=0.27),
    part("panel", "sunk field of the big arch", 0, 0.90, 1.95, 2.78, -8, shape="arched", rise=0.975), [frame(q, 0.07, 0) for q in L2],
    part("column", "middle column", 0, 0.90, 0.15, 1.74, 4, cap=0.20, base=0.12), part("disc", "medallion", 0, 3.18, 0.44, 0.44, 0), sill(opening(2.0, 1, 0.90), 0.1, 0.14, 14)],
    "Florentine palace type of the 1880s. The whole wall is rusticated with joints every 0.35 m (rustic 4). Roller blinds in the lights are common.",
    ["eclectic", "ashlar", "main", "upper", "rich"], ["Teréz körút 13", "Andrássy út 6"], priority=2)
W3 = [opening(1.05, 2.15, 0.90, "arched", x=s * 1.30, joinery=WHITE) for s in (-1, 1)]
piece("ecl_arcade_blind", "Two arched windows with a blind arch between", "upper", (4.6, 4.2), W3, [
    band("common sill", 0, 0.76, 4.00, 0.14, 14, "sill"), [frame(q, 0.18) for q in W3], part("panel", "blind arch", 0, 0.90, 0.95, 2.05, -7, shape="arched", rise=0.475),
    part("frame", "ring of the blind arch", 0, 0.90, 0.95, 2.05, 6, b=0.18, shape="arched", rise=0.475, profile="moulded", bottom=False), pair("box", "imposts", 0.65, 2.40, 0.36, 0.13, 10)],
    "Brick houses of the 1880s and 1890s: ochre render around the openings on a wall of brown-red brick.", ["eclectic", "brick", "pair", "upper", "top"], ["Ferenc körút 12"], priority=2)
o = opening(1.07, 2.15, 0.90, depth=12, joinery=WHITE)
piece("ecl_bare", "Window of a house that lost its ornament", "upper", ECL, [o], [sill(o, 0.08, 0.06, 6, "stone")],
    "After 1945 many damaged houses got a smooth coat instead of new stucco. The openings kept their old proportions: high, narrow, 4.4 m storeys, nothing around them. Often a white roller "
    "shutter box in the upper 0.2 m of the opening.", ["eclectic", "rendered", "bare", "main", "upper", "top"], ["József körút (several)", "Pannónia utca 42"])
o = opening(0.95, 0.80, 0.55, joinery=dict(SINGLE, sashes=2, post=0.10))
piece("ecl_attic", "Low window in the frieze under the main cornice", "attic", (2.8, 1.9), [o], [
    frame(o, 0.14, 4, bottom=True), pair("ornament", "wreaths beside the window", 0.95, 0.62, 0.55, 0.55, 5, motif="wreath")],
    "Attic storey or ventilation of the loft; between the brackets of the main cornice.", ["eclectic", "attic"], ["Andrássy út 9", "Andrássy út 31"], priority=2)
o = opening(1.00, 1.95, 0.95, "segmental", 0.16, joinery=WHITE)
piece("ecl_brick_window", "Window in a brick wall with toothed rendered edges", "upper", (2.6, 4.1), [o], [
    sill(o, 0.30, 0.14, 13), part("frame", "alternating long and short blocks", 0, 0.95, 1.00, 1.95, 4, b=0.30, shape="segmental", rise=0.16, profile="toothed", bottom=False, blocks=0.30, short=0.17),
    part("console", "key stone", 0, 2.80, 0.24, 0.42, 12, foot=8), band("hood", 0, 3.24, 1.45, 0.16, 20)],
    "Yellow, orange or red brick with white render around the openings, 1885-1905. The wall of the piece must use the brick surface.", ["eclectic", "brick", "main", "upper", "top"],
    ["Ferenc körút 28", "Ferenc körút 32", "Belgrád rakpart 3-4"])
o = opening(1.10, 1.75, 1.05, joinery=OLD)
piece("ecl_plain", "Window of a plain apartment house in the outer districts", "upper", (2.7, 3.9), [o], [
    sill(o, 0.16, 0.10, 11), frame(o, 0.15, 3, "flat"), band("strip on the lintel", 0, 2.95, 1.55, 0.12, 9)],
    "Two or three storey houses in Józsefváros, Ferencváros, Angyalföld and Óbuda.", ["eclectic", "rendered", "plain", "main", "upper", "top"], ["Koppány utca 6"])

# ---------------------------------------------------------------- Art Nouveau, 1898-1914
SEC = (3.4, 4.0)
o = opening(1.92, 2.05, 0.85, joinery=WIDE3)
piece("sec_triple", "Wide window of three lights", "upper", SEC, [o], [
    sill(o, 0.14, 0.12, 13), band("strip on the lintel", 0, 3.12, 2.30, 0.12, 12), part("ornament", "stucco crown", 0, 3.24, 1.90, 0.50, 7, motif="leaves"),
    pair("box", "hanging strips beside the head", 1.16, 2.62, 0.20, 0.55, 8)],
    "Three or four lights; the upper panes are small and may be coloured. The window is as wide as high. Wall smooth or with rough cast fields.",
    ["secession", "main", "upper"], ["Belgrád rakpart 26", "Belgrád rakpart 13-15"], grid_note="side lights 0.30 wide, two middle leaves 0.55 each, transom light 0.50 high over the full width")
o = opening(1.92, 2.05, 0.85, "segmental", 0.30, joinery=WIDE3)
piece("sec_segment", "Wide window with a flat arch", "upper", SEC, [o], [
    sill(o, 0.36, 0.12, 14), frame(o, 0.09, -4, "hollow", "wall"), part("ornament", "square relief above", 0, 3.18, 0.75, 0.70, 6, motif="flower")],
    "The edge of the opening is rounded with a radius of about 9 cm instead of having a frame.", ["secession", "upper", "main"], ["Belgrád rakpart 26"])
o = opening(1.55, 2.15, 0.80, "arched", joinery=dict(WIDE3, transom=0.62))
piece("sec_arch", "Wide round arched window or balcony door in a ring of tiles", "upper", SEC, [o], [
    part("frame", "outer ring", 0, 0.80, 1.55, 2.15, 9, b=0.75, shape="arched", rise=0.775, profile="moulded", bottom=False, only_head=True),
    part("frame", "inlay of ceramic tiles in the ring", 0, 0.80, 1.80, 2.28, 10, b=0.30, shape="arched", rise=0.90, profile="tiles", bottom=False, only_head=True, colour="ceramic"),
    pair("ornament", "ends of the ring", 1.15, 1.95, 0.30, 0.45, 12, motif="scroll"), sill(o, 0.2, 0.12, 14)],
    "The accent of the top floor or of the middle axis.", ["secession", "top", "accent"], ["Belgrád rakpart 22", "Bartók Béla út 50"], priority=2)
o = opening(1.10, 2.25, 0.85, joinery=WHITE)
piece("sec_tall", "Two-leaf window with a relief field above", "upper", (2.9, 4.0), [o], [
    sill(o, 0.14, 0.11, 13), frame(o, 0.10, 3, "flat"), part("ornament", "field with flowers, birds or faces", 0, 3.22, 1.30, 0.52, 6, motif="flower")],
    "The narrow axis between wide ones.", ["secession", "upper", "main", "top"], ["Belgrád rakpart 22", "Belgrád rakpart 16"])
o = opening(2.05, 2.05, 0.85, joinery=WIDE3)
piece("sec_gable_hood", "Three-part window under a bent hood", "upper", (4.0, 4.1), [o], [
    band("sill with a swelling below", 0, 0.68, 2.20, 0.17, 16, "torus"), pair("panel", "sunk strips beside the window", 1.30, 1.40, 0.24, 1.40, -3),
    part("pediment", "bent gable", 0, 3.00, 3.20, 0.72, 22, shape="bent", b=0.14, field=5)],
    "1905-1912. The hood rises in the middle in a curve.", ["secession", "upper", "accent"], ["Belgrád rakpart 16", "Belgrád rakpart 26"], priority=2)
S3 = [opening(0.90, 2.0, 0.90, x=s * 0.62, joinery=OLD) for s in (-1, 1)]
piece("sec_pair_columns", "Pair of windows between slender twisted columns", "upper", (3.6, 3.95), S3, [
    [part("column", "slender columns through the storey", x, 0.0, 0.18, 3.95, 9, cap=0.40, base=0.25, motif="leaf") for x in (-1.24, 0, 1.24)],
    band("common sill", 0, 0.78, 2.60, 0.12, 13, "sill"), pair("panel", "sunk fields under the windows", 0.62, 0.18, 0.80, 0.48, -4)],
    "The columns run through two or three floors and tie them together.", ["secession", "upper", "main"], ["Belgrád rakpart 13-15"], priority=2)

# ---------------------------------------------------------------- 18th and early 19th century
BAR = (3.05, 3.6)
o = opening(1.07, 1.90, 0.85, depth=5, joinery=BAROQUE)
piece("bar_stone", "Window in a flat stone frame", "upper", BAR, [o], [
    part("box", "apron field", 0, 0.15, 1.40, 0.48, 2, "trim"), frame(o, 0.17, 3, "flat", "stone"), sill(o, 0.24, 0.10, 8, "stone")],
    "The joinery is almost flush with the wall: only 3 to 6 cm behind it. Two outer leaves that open to the street, each with two or three panes. Frames dark brown, green or white.",
    ["baroque", "upper"], ["Fortuna utca 5", "Országház utca 7", "Fortuna utca 13"], depths="recess measured, frame typical")
o = opening(1.10, 1.90, 0.85, depth=5, joinery=dict(BAROQUE, transom=0.66))
piece("bar_crown", "Window with an eared frame and a crown", "upper", (3.5, 3.6), [o], [
    frame(o, 0.18, 4, "moulded", "stone", ears=0.07), part("ornament", "crown with a head, a shell or a curved hood", 0, 2.92, 1.30, 0.42, 10, "stone", motif="cartouche"), sill(o, 0.22, 0.12, 9, "stone")],
    "Richer houses of the Castle. On Tárnok utca 7 the crown is a curved hood 0.55 high, white like the wall.", ["baroque", "upper", "rich"], ["Fortuna utca 7", "Tárnok utca 7"])
B2 = [opening(0.80, 1.55, 0.95, x=s * 0.50, depth=5, joinery=BAROQUE) for s in (-1, 1)]
piece("bar_pair", "Coupled windows with a cornice", "upper", (3.65, 3.6), B2, [
    part("box", "apron", 0, 0.10, 2.10, 0.70, 3), frame(opening(1.80, 1.55, 0.95), 0.18, 5), part("box", "pier between", 0, 0.95, 0.20, 1.55, 3), band("cornice", 0, 2.75, 2.35, 0.36, 18),
    band("sill", 0, 0.80, 2.35, 0.15, 11, "sill")], "Around 1800-1850.", ["baroque", "upper"], ["Úri utca 18"], priority=2)
piece("bar_niche", "Blind niche between two windows", "blind", BAR, [], [
    part("panel", "niche, half round in plan", 0, 0.85, 0.70, 1.65, -28, shape="arched", rise=0.35, hollow="round"), frame(opening(0.70, 1.65, 0.85, "arched"), 0.12, 4), band("sill", 0, 0.72, 1.12, 0.12, 9, "sill")],
    "Every second axis of some houses in the Castle.", ["baroque", "upper", "blind"], ["Fortuna utca 13"], priority=3)
o = opening(1.08, 1.60, 1.10, depth=5, joinery=BAROQUE)
piece("bar_ground", "Ground floor window with an iron basket", "ground", (3.05, 3.9), [o], [
    frame(o, 0.16, 3, "flat", "stone"), sill(o, 0.2, 0.11, 8, "stone"), part("grille", "wrought iron grille, bulging at the foot", 0, 1.06, 1.12, 1.66, 12, "iron", pitch=0.13, d=0.018, belly=20),
    part("panel", "cellar opening", 0, 0.12, 0.45, 0.40, -15, "iron")],
    "Grilles on about half of the ground floor windows. Cellar opening 0.43 x 0.41 below every second window.", ["baroque", "ground"], ["Fortuna utca 5", "Országház utca 11"], special="iron")

# ---------------------------------------------------------------- 1920-1945
o = opening(2.90, 1.68, 0.92, depth=17, joinery=MODERN4)
piece("mod_four", "Window of four leaves", "upper", (4.4, 3.45), [o], [sill(o, 0.09, 0.08, 9, "stone"), part("box", "slot of the roller shutter", 0, 2.42, 2.90, 0.18, -10, "frame")],
    "Living room window of the 1930s. No surround. A dark slot 0.2 high at the head takes the roller shutter; every third shutter is half down (beige, grey, white).",
    ["modern30", "upper", "main", "top"], ["Belgrád rakpart 2", "Attila út 69"], depths="recess measured")
o = opening(2.10, 1.60, 0.95, depth=17, joinery=MODERN3)
piece("mod_three", "Window of three leaves", "upper", (3.4, 3.45), [o], [sill(o, 0.08, 0.07, 8, "stone"), part("box", "slot of the roller shutter", 0, 2.37, 2.10, 0.18, -10, "frame")],
    "The most frequent window in Újlipótváros.", ["modern30", "upper", "main", "top"], ["Pozsonyi út (several)"])
o = opening(1.30, 1.72, 0.90, depth=17, joinery=MODERN2)
piece("mod_two", "Window of two leaves in a thin frame", "upper", (2.3, 3.45), [o], [frame(o, 0.09, 1, "flat", "trim", bottom=True), sill(o, 0.08, 0.06, 7, "stone"), part("box", "slot of the roller shutter", 0, 2.44, 1.30, 0.18, -10, "frame")],
    "Bedrooms and smaller flats; often in groups of two or three.", ["modern30", "upper", "main", "top"], ["Attila út 53", "Bartók Béla út 52"])
o = opening(0.70, 1.00, 1.55, depth=15, joinery=SINGLE)
piece("mod_small", "Small window of a bathroom or stair", "upper", (1.9, 3.45), [o], [sill(o, 0.05, 0.05, 5, "stone")], "Also as a vertical row that lights the stairs.", ["modern30", "socreal", "slab60", "upper", "stair"], priority=3)
o = opening(1.15, 2.60, 0.15, depth=16, joinery=dict(MODERN2, transom=0.80, rail=0.10))
piece("mod_french", "French window with a guard rail", "upper", (2.66, 3.4), [o], [
    frame(o, 0.10, 4, "flat", "trim", bottom=True), rail("guard rail", 1.10, 0.90, -4, 0.20, pitch=0.12), sill(opening(1.15, 1, 0.12), 0.14, 0.08, 9, "stone")],
    "Large openings close together, 1935-45.", ["modern30", "upper", "main"], ["Attila út 57"], special="iron", priority=2, depths="recess measured")

# ---------------------------------------------------------------- 1945-1960
o = opening(1.20, 1.55, 0.90, depth=14, joinery=dict(MODERN2, transom=0))
piece("soc_window", "Two-leaf window in a flat frame", "upper", (3.3, 3.1), [o], [frame(o, 0.11, 2, "flat", "trim", bottom=True), sill(o, 0.12, 0.07, 7), part("box", "ventilation cover", 0, 0.45, 0.16, 0.16, 2, "frame")],
    "Socialist realist housing: calm rows of equal windows, wide plain wall between, small ventilation covers under many windows.", ["socreal", "upper", "main", "top"], ["Üllői út 124/A", "Bartók Béla út 124-126", "Kerepesi út 78"])
o = opening(1.20, 1.60, 0.90, depth=14, joinery=dict(MODERN2, transom=0))
piece("soc_hood", "Accented window with a hood", "upper", (3.3, 3.1), [o], [frame(o, 0.14, 4, "flat", "trim"), band("hood", 0, 2.60, 1.75, 0.14, 14), part("box", "apron field", 0, 0.12, 1.45, 0.62, 3), sill(o, 0.18, 0.08, 9)],
    "First floor, middle axis or both ends of a block.", ["socreal", "main", "accent"], ["Üllői út 124/A"], priority=2)

# ---------------------------------------------------------------- 1957-1990, not panel
o = opening(3.10, 1.18, 0.95, depth=8, joinery=dict(MODERN4, sashes=4, post=0.08))
piece("s60_ribbon", "Part of a continuous window band", "upper", (3.2, 2.9), [o], [part("box", "spandrel plate", 0, 0.0, 3.20, 0.92, 2, "stone")],
    "Offices of 1960-1985 and infill houses. The band runs on without piers; stone or aluminium plates below.", ["slab60", "new_office", "upper", "office"], ["Belgrád rakpart 5", "Váci út 191"], depths="heights measured")
o = opening(2.10, 1.45, 0.90, depth=10, joinery=dict(MODERN3, post=0.09))
piece("s60_three", "Three-part window with an apron panel", "upper", (3.3, 2.9), [o], [part("box", "apron, painted darker or in colour", 0, 0.0, 2.20, 0.86, 1, "trim"), sill(o, 0.04, 0.04, 4, "frame")],
    "Block of flats of 1960-1975. White plastic replacements stand beside old brown wooden windows in the same house.", ["slab60", "upper", "main", "top"], ["Pöttyös utca 11", "Etele út"])
o = opening(1.50, 1.45, 0.90, depth=10, joinery=PVC2)
piece("s60_two", "Two-leaf window without frame", "upper", (2.8, 2.9), [o], [sill(o, 0.04, 0.04, 4, "frame")], "Also for infill houses of the 1960s in the inner districts.", ["slab60", "socreal", "house", "upper", "main", "top"], ["Pöttyös utca 11"])

# ---------------------------------------------------------------- prefabricated housing estates
PAN = (3.0, 2.75)
JOINT = part("joints", "joints between the panels", 0, 0, 3.0, 2.75, 0, "wall", course=2.75, block=3.0, joint=2.5, depth=1.5)
o = opening(1.68, 1.35, 0.85, depth=8, joinery=PANEL2)
piece("pan_two", "Panel with a two-part window", "upper", PAN, [o], [JOINT, sill(o, 0.03, 0.03, 4, "frame")],
    "One panel for each axis. Bare: washed gravel concrete, grey-brown, dark joint 2.5 cm. Insulated and painted after 2005: smooth, no joints, recess 16 instead of 8 cm.",
    ["panel", "upper", "main", "top"], ["Lajos utca 142-144", "Kápolna utca 14"])
o = opening(2.10, 1.35, 0.85, depth=8, joinery=dict(PANEL2, sashes=3, split=None, kind="three parts, the middle one fixed"))
piece("pan_three", "Panel with a three-part window", "upper", (3.4, 2.75), [o], [dict(JOINT, w=3.4, block=3.4), sill(o, 0.03, 0.03, 4, "frame")], "Living rooms.", ["panel", "upper", "main", "top"], ["Népfürdő utca 21", "Remetehegyi út"])
o = opening(0.90, 1.35, 0.85, depth=8, joinery=SINGLE)
piece("pan_small", "Panel with a kitchen window", "upper", (2.4, 2.75), [o], [dict(JOINT, w=2.4, block=2.4), sill(o, 0.03, 0.03, 4, "frame")], "Kitchen or bathroom; also in end walls.", ["panel", "upper", "main", "top"], priority=2)
piece("pan_blank", "Panel without opening", "blind", PAN, [], [JOINT], "End walls of the blocks: only joints, or a painted pattern over the whole wall.", ["panel", "blind"], ["Madzsar József utca 33-43"], priority=2)
o = opening(2.60, 2.50, 0.10, depth=120, fill="open")
piece("pan_loggia", "Open loggia", "balcony", PAN, [o], [
    part("backwall", "back wall of the loggia with window and door", 0, 0.10, 2.60, 2.50, -120, "wall", windows=[[-0.55, 0.85, 1.30, 1.40], [0.75, 0.10, 0.80, 2.15]]),
    part("box", "parapet: steel frame with a coloured sheet, wired glass or concrete", 0, 0.10, 2.60, 1.00, 0, "trim", palette="panel_parapet"), part("box", "handrail", 0, 1.10, 2.60, 0.05, 2, "iron")],
    "A dark hole 1.4 m high above the parapet. Behind it a window and a door. Laundry, reed screens and dishes are common.", ["panel", "balcony"], ["Lajos utca 142-144", "Népfürdő utca 21"], special="iron", depths="typical; opening height above the parapet measured 1.35")
o = opening(2.60, 1.40, 1.12, depth=6, joinery=dict(PANEL2, sashes=4, split=None, kind="sliding glazing added by the owner"))
piece("pan_loggia_glazed", "Loggia closed with glass by its owner", "balcony", PAN, [o], [part("box", "parapet", 0, 0.10, 2.60, 1.00, 0, "trim", palette="panel_parapet")],
    "Every owner did it differently: white plastic, brown aluminium, steel with small panes. Mixes with open loggias in one column.", ["panel", "slab60", "balcony"], ["Békásmegyer", "Remetehegyi út"], priority=2)
o = opening(1.40, 2.35, 0.20, depth=8, joinery=dict(STEEL, grid=[0.70, 0.60]))
piece("pan_stair", "Stair window strip", "stair", PAN, [o], [], "Glass strip above the entrance, one for each stair, through all storeys. Replaced by small white windows after renovation.", ["panel", "slab60", "stair"], priority=2)

# ---------------------------------------------------------------- flats after 1990
NEW = (3.4, 2.95)
o = opening(1.70, 1.45, 0.85, depth=14, joinery=DARK2)
piece("new_two", "Two-leaf window flush in render", "upper", NEW, [o], [sill(o, 0.03, 0.03, 4, "frame")], "Anthracite, brown or white frames.", ["new_res", "upper", "main", "top"], ["Balázs Béla utca 34"])
o = opening(1.10, 2.35, 0.08, depth=16, joinery=dict(SINGLE, kind="one tall leaf"))
piece("new_french", "Tall window with a glass or bar guard", "upper", (2.6, 2.95), [o], [rail("guard rail", 1.16, 1.00, 2, 0.12, pitch=0.11, d=0.012)], "Dark frame; guard of flat steel bars or of clear glass.",
      ["new_res", "upper", "main", "top"], ["Balázs Béla utca 34"], special="iron")
o = opening(1.40, 1.45, 0.85, x=-0.45, depth=14, joinery=DARK2)
piece("new_colour", "Window with a coloured panel beside it", "upper", NEW, [o], [part("box", "smooth panel", 0.75, 0.85, 1.00, 1.45, -4, "trim", palette="new_panel")],
    "Panel in ochre, brown, dark grey or wood; panel and window form one band.", ["new_res", "upper", "main", "top"], ["Balázs Béla utca 24-28", "Viva (Váci út)"])
o = opening(3.10, 2.55, 0.08, depth=150, fill="open")
piece("new_loggia", "Loggia with a glass parapet", "balcony", NEW, [o], [
    part("backwall", "back wall with a wide glass door", 0, 0.08, 3.10, 2.55, -150, "wall", windows=[[0, 0.10, 2.40, 2.25]]), part("box", "edge of the slab", 0, -0.22, 3.40, 0.30, 0, "trim"),
    part("glazing", "clear or milky glass parapet", 0, 0.10, 3.10, 0.92, -4, "glass"), part("box", "steel handrail", 0, 1.02, 3.10, 0.04, -2, "iron")],
    "Slab edge 0.30, glass 0.86-0.95 high.", ["new_res", "balcony"], ["Balázs Béla utca 24-28", "Corvin sétány"], special="iron")

# ---------------------------------------------------------------- offices after 1990
OFF = (3.0, 3.5)
o = opening(2.92, 3.42, 0.04, depth=0, joinery=dict(kind="curtain wall", sashes=2, transom=0.27, frame=0.03, post=0.05, rail=0.05, bar=0, panes=0))
piece("off_curtain", "Curtain wall", "upper", OFF, [o], [part("glazing", "opaque spandrel glass, a tone darker", 0, 0.04, 2.92, 0.90, 0, "glass", opaque=True), part("bars", "mullion caps", 0, 0, 3.0, 3.5, 5, "frame", pitch=1.5, d=0.05)],
    "Glass from floor to floor, blue-grey or green-grey, module 1.5 m.", ["new_office", "upper", "main", "top", "ground"], ["Váci út (office corridor)"])
o = opening(1.50, 1.90, 0.80, depth=22, joinery=dict(SINGLE, kind="fixed pane with a narrow leaf", sashes=2, split=0.7, post=0.07))
piece("off_punched", "Deep window in a stone or metal grid", "upper", (2.7, 3.5), [o], [part("joints", "stone slabs", 0, 0, 2.7, 3.5, 0, "wall", course=0.70, block=1.35, joint=0.8, depth=1.0)],
    "Stone, ceramic or render grid; the opening may go down to the floor.", ["new_office", "new_res", "upper", "main", "top"], ["Váci utca 81", "Váci út 172"])

# ---------------------------------------------------------------- villas and small houses
o = opening(1.20, 1.95, 0.85, depth=12, joinery=OLD)
piece("vil_shutter", "Villa window with shutters", "upper", (3.2, 3.6), [o], [sill(o, 0.12, 0.10, 11), frame(o, 0.13, 4), pair("slats", "open shutters", 0.96, 0.85, 0.58, 1.95, 5, "wood", pitch=0.06)],
    "Shutters green or brown, on every fifth villa.", ["villa", "house", "upper", "main", "top", "ground"], ["Németvölgyi út 47"], special="wood")
o = opening(1.35, 2.25, 0.85, "segmental", 0.22, depth=14, joinery=WHITE)
piece("vil_ornate", "Villa window with a stucco frame and key stone", "upper", (3.3, 4.2), [o], [sill(o, 0.2, 0.12, 13), frame(o, 0.18), part("ornament", "key stone with leaves", 0, 2.98, 0.42, 0.44, 12, motif="cartouche"), band("strip", 0, 3.46, 1.90, 0.14, 15)],
    "Villas of 1880-1914 around the City Park and on Rózsadomb.", ["villa", "upper", "main", "top", "ground"], ["Benczúr utca 34", "Városligeti fasor 6"])
o = opening(1.70, 1.60, 0.90, depth=14, joinery=MODERN3)
piece("vil_wide", "Wide villa window of the 1930s", "upper", (3.6, 3.4), [o], [sill(o, 0.06, 0.06, 7, "stone")], "Also with a corner window: two of them meet at the corner of the house.", ["villa", "modern30", "upper", "main", "top", "ground"], ["Fenyő utca 7"])
o = opening(1.80, 1.45, 0.90, depth=12, joinery=dict(MODERN3, kind="one middle leaf and two narrow ones, or two leaves"))
piece("hou_three", "Window of a family house", "ground", (3.7, 3.0), [o], [sill(o, 0.05, 0.04, 6), part("slats", "roller shutter, half down", 0, 1.75, 1.80, 0.60, -6, "trim", pitch=0.05)],
    "Cube houses of 1960-1985 and their neighbours. Roller shutter on two of three windows.", ["house", "villa", "ground", "upper"], ["Rákospalota, Csillaghegy"])
o = opening(0.95, 1.35, 0.95, depth=6, joinery=dict(BAROQUE, transom=0.66, panes=0))
piece("hou_old", "Window of an old one-storey house", "ground", (2.7, 3.2), [o], [sill(o, 0.08, 0.07, 7), frame(o, 0.13, 3, "flat", "trim")], "Village houses of Óbuda, Újpest, Budafok, Békásmegyer. A pair of them faces the street, the entrance is in the yard.",
      ["house", "baroque", "ground"], ["Ófalu", "Petőfi utca 58"])

# ---------------------------------------------------------------- industry
o = opening(1.90, 3.10, 1.30, "segmental", 0.30, depth=22, joinery=STEEL)
piece("ind_arch", "Factory window with a flat arch and steel bars", "upper", (3.6, 5.2), [o], [
    part("frame", "arch and edges of lighter or darker brick", 0, 1.30, 1.90, 3.10, 5, b=0.25, shape="segmental", rise=0.30, profile="toothed", bottom=False, blocks=0.30, short=0.13),
    pair("pilaster", "brick piers between the axes", 1.62, 0.0, 0.36, 5.2, 12, "wall", cap=0.0, base=0.0), sill(o, 0.12, 0.12, 8, "stone")],
    "Red or yellow brick, panes 0.45 x 0.45, some broken or painted over.", ["industrial_brick", "upper", "ground", "main", "top"], ["Eiffel Hall", "Óbuda gasworks", "Révész utca"])
o = opening(4.40, 1.30, 3.60, depth=10, joinery=dict(STEEL, grid=[1.1, 0.65]))
piece("ind_ribbon", "High window band of a shed", "ground", (5.0, 6.0), [o], [part("slats", "trapezoidal sheet or concrete panels below", 0, 0.4, 5.0, 3.0, 2, "wall", pitch=0.20, vertical=True)], "Halls of 1960-1990 and newer sheet halls. Lowest 0.4 m concrete plinth.",
      ["industrial_shed", "ground", "upper"], ["Szerémi út 65", "Kunigunda utca"])
o = opening(3.60, 4.00, 0.0, depth=15, fill="door")
piece("ind_door", "Sectional loading door", "gate", (5.0, 6.0), [o], [part("slats", "door leaf", 0, 0, 3.60, 4.00, -12, "wood", pitch=0.50), pair("box", "guard posts", 2.0, 0, 0.16, 1.1, 40, "iron")], "Grey, blue or white; a row of small panes at 1.6 m.",
      ["industrial_shed", "industrial_brick", "box", "gate"], ["Szerémi út 65"], special="wood")

# ---------------------------------------------------------------- churches, public buildings, halls, glasshouses
o = opening(1.70, 5.20, 3.20, "arched", depth=35, joinery=dict(STEEL, grid=[0.42, 0.55], kind="leaded glass"))
piece("chu_arch", "Church window with a round arch", "upper", (5.0, 10.0), [o], [pair("pilaster", "flat pilasters", 2.15, 0.0, 0.55, 10.0, 12, "trim", cap=0.6, base=0.5), frame(o, 0.24, 6), sill(o, 0.2, 0.18, 12)], "Baroque and neoclassical churches: yellow or white, trim white.",
      ["church", "ground", "upper"], ["Óbuda Reformed church", "Krisztinaváros church"])
o = opening(1.30, 5.60, 2.80, "pointed", 1.10, depth=40, joinery=dict(STEEL, grid=[0.40, 0.55], kind="leaded glass"))
piece("chu_lancet", "Pointed church window between buttresses", "upper", (4.6, 10.0), [o], [pair("box", "buttresses", 2.0, 0.0, 0.60, 7.6, 60, "wall"), frame(o, 0.20, 5), sill(o, 0.1, 0.20, 10)], "Neo-Gothic churches of 1880-1930: brick or stone.", ["church", "ground", "upper"], ["Szilágyi Dezső tér", "Rózsadomb"], priority=2)
o = opening(1.40, 2.90, 0.90, "arched", depth=25, joinery=dict(OLD, transom=0.68))
piece("pal_order", "Window between giant pilasters or half columns", "upper", (3.8, 5.4), [o], [
    pair("column", "half columns", 1.62, 0.0, 0.52, 5.4, 26, cap=0.62, base=0.35), sill(o, 0.25, 0.16, 16), frame(o, 0.24, 9), part("console", "key stone", 0, 3.72, 0.30, 0.45, 20, foot=10), band("strip", 0, 4.35, 2.10, 0.20, 22)],
    "Ministries, museums, banks, theatres. The order goes through two floors.", ["palace", "upper", "main", "top"], ["Eötvös tér", "Andrássy út 25"])
o = opening(1.30, 2.50, 0.95, depth=20, joinery=OLD)
piece("pal_pediment", "Large window with pediment and balustrade", "upper", (3.4, 5.0), [o], [
    balusters("balustrade below the window", 1.70, 0.12, 0.62, 10, 0.22, 0.16), band("rail", 0, 0.78, 2.10, 0.17, 18, "sill"), pair("column", "half columns", 0.86, 0.95, 0.26, 2.70, 16, cap=0.28, base=0.18),
    band("entablature", 0, 3.65, 2.55, 0.24, 30), part("pediment", "pediment", 0, 3.89, 2.65, 0.56, 40, shape="triangle", b=0.15, field=8)], "Stone or stone-like render.", ["palace", "main", "upper"], ["Pollack Mihály tér", "Bródy Sándor utca"])
piece("box_clad", "Sheet cladding of a hall or supermarket", "ground", (6.0, 6.0), [], [part("slats", "ribs or flat sheets", 0, 0.5, 6.0, 5.5, 3, "wall", pitch=0.25, vertical=True), part("box", "concrete plinth", 0, 0, 6.0, 0.5, 6, "stone"), part("box", "company colour strip", 0, 5.0, 6.0, 0.9, 5, "sign")],
      "White, silver-grey or anthracite with a strip in the colour of the company.", ["box", "industrial_shed", "ground", "upper", "blind"], ["Tesco Törökőr", "Lidl Óhegy"], special="sign")
o = opening(5.20, 3.00, 0.0, depth=60, joinery=dict(kind="shop front with sliding doors", sashes=4, transom=0.80, frame=0.06, post=0.07, rail=0.10, bar=0, panes=0))
piece("box_entrance", "Glass front of a supermarket", "gate", (6.0, 6.0), [o], [part("box", "canopy", 0, 3.10, 6.0, 0.30, 180, "trim"), part("box", "sign", 0, 3.70, 3.0, 1.20, 20, "sign")], "Entrance under a canopy, big logo above.", ["box", "gate", "shop"], ["Lidl Bókaytelep"], special="sign", priority=2)
o = opening(2.30, 3.80, 0.60, depth=0, joinery=dict(STEEL, grid=[0.58, 0.95], kind="glasshouse glazing"))
piece("gla_bay", "Glasshouse bay", "ground", (2.4, 4.4), [o], [part("box", "masonry base", 0, 0, 2.4, 0.60, 4, "stone")], "White painted iron ribs, thin bars, milky panes.", ["glasshouse", "ground", "upper", "main", "top"], ["Botanical garden", "Zoo palm house"], priority=3)

# ---------------------------------------------------------------- balconies: slab, brackets, railing and the door behind
o = opening(1.10, 2.85, 0.05, joinery=dict(OLD, transom=0.78))
piece("bal_baluster", "Stone balcony with balusters", "balcony", ECL, [o], [
    frame(o, 0.18), part("box", "field above", 0, 3.10, 1.5, 0.30, 4), band("hood", 0, 3.45, 2.10, 0.24, 28), pair("console", "brackets under the slab", 0.95, -0.62, 0.26, 0.45, 75, foot=12),
    part("slab", "slab", 0, -0.17, 2.70, 0.17, 95, profile="slab"), balusters("balustrade on three sides", 2.50, 0.0, 0.80, 88, 0.19, 0.13), band("rail", 0, 0.80, 2.62, 0.14, 92, "sill"), pair("box", "corner posts", 1.18, 0.0, 0.24, 0.94, 92)],
    "Above the gate, or over two to five axes: then the pieces join. Balustrade 0.89 to 0.94 high.", ["eclectic", "rich", "balcony"], ["Ferenc körút 12", "Ferenc körút 18", "Belgrád rakpart 3-4"], depths="width and height measured, depth typical")
piece("bal_iron", "Balcony with an iron railing", "balcony", ECL, [o], [
    frame(o, 0.16), band("hood", 0, 3.35, 1.95, 0.20, 24), pair("console", "stone or iron brackets", 0.88, -0.52, 0.18, 0.38, 65, foot=8), part("slab", "slab", 0, -0.14, 2.35, 0.14, 85, "stone", profile="slab"),
    rail("railing on three sides, with scrolls in the middle", 2.25, 0.98, 80, pitch=0.12, scrolls=True), part("box", "handrail", 0, 0.98, 2.30, 0.04, 82, "iron")],
    "The usual balcony of 1870-1910. Railing 0.95 to 1.05 high, black, dark green or rusty.", ["eclectic", "secession", "villa", "balcony"], ["Belgrád rakpart 19", "Ferenc körút 16"], special="iron", depths="width and height measured, depth typical")
o = opening(1.50, 2.70, 0.05, joinery=dict(WIDE3, transom=0.78))
piece("bal_bowed", "Balcony with a bowed railing", "balcony", SEC, [o], [
    pair("console", "brackets with leaves", 1.0, -0.62, 0.28, 0.46, 78, foot=16), part("slab", "slab with rounded corners", 0, -0.16, 3.00, 0.16, 100, profile="slab", round=0.45),
    rail("railing that swells outwards by 0.2", 2.90, 0.98, 95, pitch=0.13, belly=20, scrolls=True), pair("box", "stone posts", 1.36, 0, 0.22, 1.02, 96)],
    "Art Nouveau: iron flowers between stone posts, or a solid parapet with sunk squares.", ["secession", "eclectic", "balcony", "1900s"], ["Belgrád rakpart 22", "Ferenc körút 16"], special="iron", depths="width and height measured, depth typical")
o = opening(1.70, 2.45, 0.05, depth=17, joinery=dict(MODERN3, transom=0))
piece("bal_concrete", "Balcony with a solid parapet", "balcony", (3.4, 3.45), [o], [part("slab", "slab", 0, -0.16, 3.05, 0.16, 105, "wall", profile="plain"), part("shell", "rendered parapet, corners often round", 0, 0, 3.05, 0.86, 105, "wall", t=0.10, round=0.35), part("bars", "tube on top", 0, 0.95, 3.0, 0.10, 100, "iron", pitch=9, d=0.045)],
    "1930s. Parapet 0.83 to 1.03 high, the tube included. Repeats on every floor at the ends of the front.", ["modern30", "socreal", "slab60", "villa", "balcony"], ["Attila út 53", "Attila út 69", "Belgrád rakpart 2"], special="iron", depths="height measured, depth typical")
o = opening(1.60, 2.20, 0.05, depth=10, joinery=dict(PVC2, kind="window and door in one frame"))
piece("bal_steel60", "Balcony with a steel railing and sheets", "balcony", (3.3, 2.9), [o], [part("slab", "slab", 0, -0.16, 3.0, 0.16, 110, "wall", profile="plain"), part("box", "corrugated, wired glass or coloured sheets in a steel frame", 0, 0.08, 2.95, 0.88, 106, "trim", palette="panel_parapet"), part("box", "handrail", 0, 0.98, 2.98, 0.05, 108, "iron")],
    "1960-1985, also on the first panel blocks.", ["slab60", "panel", "balcony"], ["Pöttyös utca 11"], special="iron", depths="height measured 1.34 with the slab, depth typical")
o = opening(2.20, 2.30, 0.05, depth=14, joinery=DARK2)
piece("bal_glass", "Balcony of a new block", "balcony", NEW, [o], [part("slab", "white slab", 0, -0.24, 3.2, 0.24, 140, "trim", profile="plain"), part("glazing", "glass parapet", 0, 0.0, 3.15, 1.00, 136, "glass"), part("box", "steel handrail", 0, 1.0, 3.15, 0.04, 137, "iron")],
    "Glass, vertical bars or a solid white parapet.", ["new_res", "new_office", "balcony"], ["Corvin sétány"], special="iron")
o = opening(1.30, 1.90, 0.90, depth=-70, joinery=WHITE)
piece("ori_old", "Closed bay window", "balcony", (3.2, 4.2), [o], [
    part("oriel", "bay with sloping or straight sides", 0, 0, 2.30, 4.2, 85, "wall", side_window=0.45), frame(dict(o, depth_cm=0), 0.12, 90), band("string at floor level", 0, 0.0, 2.45, 0.18, 95, "string"), part("ornament", "field under the window", 0, 0.28, 1.5, 0.45, 89, motif="scroll")],
    "Goes through two or three storeys, on brackets below, with a balcony or a small dome on top. Corner houses and Art Nouveau houses.", ["secession", "eclectic", "balcony", "oriel"], ["Belgrád rakpart 17", "Bartók Béla út 52"], priority=2)

# ---------------------------------------------------------------- courtyards
YARD = (3.0, 4.2)
G1, G2 = opening(0.95, 2.45, 0.05, x=-0.72, depth=12, fill="door", joinery=dict(kind="flat door, glazed upper half with a grille, transom light", sashes=1, transom=0.82, frame=0.07, post=0, rail=0.1, bar=0.03, panes=1)), opening(0.95, 1.55, 0.95, x=0.72, depth=12, joinery=dict(OLD, transom=0.72))
piece("yard_gallery", "Door and kitchen window of a flat on the access gallery", "upper", YARD, [G1, G2], [part("grille", "bars before the kitchen window", 0.72, 0.95, 0.95, 1.55, 3, "iron", pitch=0.12, d=0.014), part("box", "meter box", 0.02, 1.35, 0.30, 0.45, 5, "iron")],
      "The inner side of the typical Budapest house: a gallery on every floor on two to four sides of the yard. All flats are entered from it. Plaster dull yellow or grey, darker under the slabs; plants, bicycles, gas pipes, "
      "electric meters on the wall. The gallery itself (slab 1.1 m deep, 0.12-0.16 thick, iron brackets every 3 m, railing 1.0 m high) is drawn by the engine, see courtyard.", ["yard"], ["Courtyards: contact sheet x_ground 38-63"], special="iron", depths="typical")
o = opening(0.90, 1.60, 0.95, depth=12, joinery=OLD)
piece("yard_window", "Courtyard wall without gallery", "upper", YARD, [o], [sill(o, 0.05, 0.06, 6)], "Rear wall of side wings, stair windows, bathrooms. No ornament.", ["yard"], priority=1)
o = opening(0.60, 0.90, 1.60, depth=10, joinery=SINGLE)
piece("yard_shaft", "Light shaft window", "upper", (2.0, 4.2), [o], [], "Small window of a pantry or bathroom.", ["yard"], priority=3)

# ---------------------------------------------------------------- gates
def gate(name, title, cell, o, parts, note, tags, houses, **more):
    piece(name, title, "gate", cell, [o], parts, note, [*tags, "gate"], houses, special="wood", **more)


o = opening(2.05, 4.15, 0.0, "arched", depth=35, fill="door", joinery=dict(kind="two oak leaves with three panels each, glazed fanlight with iron scrolls", sashes=2, transom=0.68, frame=0.12, post=0.14, rail=0.22, bar=0, panes=2))
gate("gate_arch", "Arched gate of an apartment house", (3.2, 5.2), o, [
    pair("pilaster", "pilasters", 1.36, 0.0, 0.34, 3.15, 14, cap=0.24, base=0.35), frame(o, 0.24, 9), part("console", "key stone, often a head", 0, 3.92, 0.34, 0.62, 24, foot=12), band("cornice, may carry the balcony", 0, 4.72, 3.10, 0.30, 34)],
    "One for each house, in the middle axis or at one end. Oak, dark brown or green. The gate leads through a vaulted passage to the courtyard. House number 2.2 to 3.4 m above the pavement beside it.", ["eclectic", "palace"],
    ["Andrássy út 9", "Teréz körút 27", "13 gates measured: 1.96 x 4.21"], depths="size measured, relief typical")
o = opening(1.90, 4.00, 0.0, depth=30, fill="door", joinery=dict(kind="two leaves, glazed upper half behind iron, transom light", sashes=2, transom=0.75, frame=0.12, post=0.14, rail=0.18, bar=0, panes=2))
gate("gate_rect", "Straight gate with a transom light", (2.9, 5.0), o, [frame(o, 0.26, 8), pair("console", "brackets", 1.12, 4.00, 0.24, 0.46, 24, foot=8), band("cornice", 0, 4.46, 2.80, 0.24, 30)], "Plainer apartment houses.", ["eclectic", "secession", "socreal"], ["Ferenc körút 32", "Ferenc körút 34"], depths="size measured, relief typical")
o = opening(2.45, 3.10, 0.0, "segmental", 0.45, depth=20, fill="door", joinery=dict(kind="two leaves of nailed boards or raised panels, small door in one leaf", sashes=2, transom=0, frame=0.10, post=0.10, rail=0, bar=0, panes=3))
gate("gate_baroque", "Carriage gate with a basket arch", (3.4, 3.9), o, [frame(o, 0.28, 6, "flat", "stone"), part("console", "key stone", 0, 2.98, 0.34, 0.46, 12, "stone", foot=8), pair("box", "guard stones", 1.42, 0.0, 0.30, 0.60, 25, "stone", round=True)], "Castle, Víziváros, Óbuda. Wood brown, dark green or grey.", ["baroque"],
     ["Fortuna utca 5", "8 gates measured: 2.47 x 3.11"], depths="size measured, relief typical")
o = opening(2.00, 3.60, 0.0, "arched", depth=30, fill="door", joinery=dict(kind="iron and glass, leaves with curved bars", sashes=2, transom=0.68, frame=0.08, post=0.10, rail=0.12, bar=0.03, panes=3))
gate("gate_secession", "Art Nouveau gate of iron and glass", (3.4, 4.8), o, [part("frame", "broad ring with tiles or leaves", 0, 0, 2.00, 3.60, 10, b=0.50, shape="arched", rise=1.0, profile="moulded", bottom=False), pair("ornament", "stucco beside the head", 1.25, 2.9, 0.5, 0.9, 12, motif="flower")], "", ["secession"], ["Belgrád rakpart 22, 26"], priority=2)
o = opening(2.70, 3.30, 0.0, depth=45, fill="door", joinery=dict(kind="steel or chrome frames, large panes, fixed side lights", sashes=4, transom=0.78, frame=0.06, post=0.07, rail=0.08, bar=0, panes=0))
gate("gate_modern", "Entrance of the 1930s: steel and glass in a stone frame", (3.8, 4.5), o, [frame(o, 0.30, 4, "flat", "stone"), part("slab", "thin canopy", 0, 3.45, 3.4, 0.14, 70, "trim", profile="plain")], "Limestone or marble plates around, house name or number in metal figures.", ["modern30", "socreal", "slab60"], ["Belgrád rakpart 2", "Attila út 57"], depths="size measured, relief typical")
o = opening(2.60, 2.30, 0.0, depth=60, fill="door", joinery=dict(kind="steel or plastic frame with wired glass", sashes=3, transom=0, frame=0.07, post=0.08, rail=0, bar=0, panes=1))
gate("gate_panel", "Stair entrance of an estate block", (3.6, 2.9), o, [part("slab", "concrete canopy", 0, 2.45, 3.2, 0.18, 150, "stone", profile="plain"), part("box", "letter boxes and bells", 1.55, 1.1, 0.35, 0.55, 5, "iron")], "One for each stair, every 15 to 25 m, two to four steps up.", ["panel", "slab60"], ["Békásmegyer", "Lajos utca"])
o = opening(1.30, 2.45, 0.15, depth=15, fill="door", joinery=dict(kind="panelled leaf with a small pane, narrow side light", sashes=2, split=0.7, transom=0.84, frame=0.08, post=0.08, rail=0.08, bar=0, panes=2))
gate("door_house", "Front door of a villa or family house", (3.4, 3.2), o, [frame(o, 0.12, 4, "flat"), part("box", "two steps", 0, 0, 1.8, 0.15, 60, "stone"), part("slab", "small roof", 0, 2.75, 1.9, 0.12, 80, "wood", profile="plain")], "", ["villa", "house", "new_res"], ["Rippl-Rónai utca 1"])
o = opening(3.60, 3.00, 0.0, depth=80, fill="door", joinery=dict(kind="revolving or sliding glass door with side lights", sashes=4, transom=0.78, frame=0.05, post=0.06, rail=0.08, bar=0, panes=0))
gate("door_office", "Glass entrance of an office or a new block", (4.5, 4.0), o, [part("slab", "steel and glass canopy", 0, 3.10, 4.2, 0.12, 160, "iron", profile="plain")], "", ["new_office", "new_res", "slab60"], ["Váci út"])

# ---------------------------------------------------------------- shops
def shop(name, title, cell, openings, parts, note, tags, houses, **more):
    piece(name, title, "shop", cell, openings, parts, note, [*tags, "shop"], houses, special=more.pop("special", "sign"), **more)


FRONT = dict(kind="shop front: door and window in one frame", sashes=2, split=0.62, transom=0.76, frame=0.07, post=0.08, rail=0.10, bar=0, panes=0)
o = opening(2.05, 3.55, 0.0, "arched", depth=25, joinery=FRONT)
shop("shop_arch", "Shop in an arched opening of the ground floor", (3.0, 5.2), [o], [frame(o, 0.24, 7), part("console", "key stone", 0, 3.38, 0.28, 0.44, 16, foot=8), part("box", "sign across the arch at the springing", 0, 2.50, 2.0, 0.34, 4, "sign")],
     "The original form of the Great Boulevard and of Andrássy út. The opening goes into the mezzanine.", ["eclectic", "secession", "palace"], ["Ferenc körút 28", "Ferenc körút 32"], depths="size measured, relief typical")
o = opening(2.20, 3.30, 0.0, depth=20, joinery=FRONT)
shop("shop_rect", "Shop in a straight opening with a sign board", (3.0, 5.0), [o], [frame(o, 0.16, 4, "flat", "stone"), part("box", "sign board", 0, 3.36, 2.70, 0.55, 14, "sign"), part("box", "box of the roller shutter", 0, 3.02, 2.20, 0.28, 2, "iron")],
     "The usual shop: sign board between shop window and first floor, roller shutter box behind it.", ["eclectic", "secession", "modern30", "socreal"], ["József körút", "Rákóczi út"])
o = opening(1.90, 2.70, 0.0, depth=18, joinery=dict(FRONT, transom=0.80))
shop("shop_wood", "Wooden shop front of 1880-1930", (3.2, 5.0), [o], [part("box", "wooden cladding", 0, 0, 2.70, 3.60, 12, "wood"), pair("pilaster", "wooden pilasters", 1.18, 0, 0.26, 2.85, 17, "wood", cap=0.18, base=0.45), part("box", "sign field", 0, 2.90, 2.50, 0.45, 15, "sign"), band("wooden cornice", 0, 3.42, 2.85, 0.20, 26, "hood", "wood")],
     "Dark green, brown, black or wine red. The opening is cut through the cladding.", ["eclectic", "secession", "baroque"], ["Contact sheet x_ground, el_doors"], special="wood", priority=2)
o = opening(2.90, 2.85, 0.35, depth=12, joinery=dict(FRONT, sashes=1, split=None, transom=0))
shop("shop_wide", "Wide shop window of 1930-1990", (3.6, 4.4), [o], [part("box", "stone or metal base", 0, 0, 3.2, 0.35, 3, "stone"), part("box", "light box over the whole width", 0, 3.30, 3.6, 0.60, 18, "sign")], "Continuous glass between thin posts, travertine or black glass around, in ground floors of the 1930s and in rebuilt older houses.",
     ["modern30", "socreal", "slab60", "panel", "new_res", "new_office", "eclectic"], ["Pöttyös utca 11: shop window 3.5 x 2.0"])
o = opening(2.20, 3.20, 0.0, depth=14, fill="blind")
shop("shop_shutter", "Closed shop: roller shutter down", (3.0, 4.8), [o], [part("slats", "corrugated steel shutter", 0, 0, 2.20, 3.20, -10, "iron", pitch=0.075), part("box", "shutter box", 0, 3.20, 2.30, 0.30, 6, "iron"), part("box", "old sign", 0, 3.55, 2.40, 0.45, 10, "sign")],
     "Grey or painted; covered with graffiti up to 2 m. One shop of four in Józsefváros and outer Rákóczi út, one of ten on the boulevards.", ["eclectic", "secession", "modern30", "socreal"], ["Contact sheet el_shutters"], special="iron")

# ---------------------------------------------------------------- ground floors without shops, garages
o = opening(1.30, 2.70, 1.30, "arched", depth=18, joinery=OLD)
piece("grd_arch", "Arched ground floor window in rustication", "ground", (2.8, 5.2), [o], [part("frame", "wedge stones", 0, 1.30, 1.30, 2.70, 5, b=0.42, shape="arched", rise=0.65, profile="blocks", bottom=False, blocks=0.36), sill(o, 0.2, 0.16, 12), part("panel", "basement window", 0, 0.35, 0.90, 0.50, -20, "iron")],
      "The house stands on a plinth of 0.8 to 1.1 m with basement windows in it.", ["eclectic", "palace", "ground", "rich"], ["Andrássy út 17"])
o = opening(1.10, 2.20, 1.45, depth=16, joinery=OLD)
piece("grd_rect", "Ground floor window of an apartment house", "ground", (2.8, 5.0), [o], [frame(o, 0.16, 3, "flat"), sill(o, 0.14, 0.14, 11), part("grille", "straight bars", 0, 1.48, 1.06, 1.30, 2, "iron", pitch=0.14, d=0.016), part("panel", "basement window with a sheet cover", 0, 0.30, 0.85, 0.50, -18, "iron")],
      "Raised ground floor of side streets. Bars on every third window, basement windows under two of three.", ["eclectic", "secession", "ground"], ["Ferenc körút 18", "Belgrád rakpart 19"], special="iron")
o = opening(1.60, 1.60, 1.35, depth=16, joinery=MODERN3)
piece("grd_modern", "Ground floor window of 1930-1960 with a stone base", "ground", (3.3, 4.3), [o], [part("box", "stone cladding of the base", 0, 0, 3.3, 1.10, 4, "stone"), part("grille", "horizontal bars", 0, 1.35, 1.60, 1.60, 1, "iron", pitch=0.16, d=0.016, vertical=False), part("panel", "basement window", 0, 0.40, 1.10, 0.45, -15, "iron")],
      "Travertine, grey limestone or washed terrazzo up to 1.1 m or over the whole ground floor.", ["modern30", "socreal", "slab60", "ground"], ["Attila út 53", "Belgrád rakpart 2: basement window 2.76 x 0.75"], special="iron")
o = opening(2.45, 2.15, 0.0, depth=15, fill="door")
piece("grd_garage", "Garage door", "gate", (3.0, 2.8), [o], [part("slats", "leaf: boards, ribbed sheet or sectional", 0, 0, 2.45, 2.15, -12, "wood", pitch=0.12, vertical=True)], "Rows of garages on estates; under villas and new blocks. Brown, green, grey, white.", ["shed", "house", "villa", "new_res", "gate", "ground"],
      ["Madzsar József utca", "Árnyas út 15"], special="wood")
piece("grd_blank", "Blank base with vents and pipes", "blind", (2.8, 4.0), [], [part("panel", "vent grille", -0.6, 0.45, 0.40, 0.25, -5, "iron"), part("box", "meter box", 0.55, 0.9, 0.60, 0.85, 3, "iron"), part("box", "gas pipe", 0.95, 0.3, 0.06, 3.2, 6, "iron")],
      "Between shops, at the foot of fire walls and of panel blocks. Graffiti up to 2 m.", ["all", "ground", "blind"], ["Contact sheet x_ground"], special="iron", priority=2)

D2 = [opening(0.95, 2.95, 0.05, x=s * 0.64, joinery=dict(WHITE, transom=0.74)) for s in (-1, 1)]
FD = opening(2.23, 2.95, 0.05)
piece("bal_iron_pair", "Wide balcony before a pair of doors", "balcony", (4.2, 4.4), D2, [
    frame(FD, 0.18), part("pilaster", "pier between the doors", 0, 0.05, 0.24, 2.95, 6, cap=0.18, base=0.0), pair("console", "brackets of the hood", 1.26, 3.05, 0.20, 0.42, 22, foot=6),
    band("common hood", 0, 3.47, 2.95, 0.24, 30), pair("console", "stone brackets", 1.45, -0.62, 0.24, 0.48, 78, foot=8), pair("console", "stone brackets", 0.50, -0.62, 0.24, 0.48, 78, foot=8), part("slab", "slab", 0, -0.14, 3.80, 0.14, 95, "stone", profile="slab"),
    rail("railing on three sides, with scrolls in the middle", 3.70, 0.98, 90, pitch=0.12, scrolls=True), part("box", "handrail", 0, 0.98, 3.75, 0.04, 92, "iron")],
    "For houses with paired windows. Real ones are 4.5 to 5.2 m long and reach a little over the axis; 3.8 m fits the cell. Four or five brackets. The parapet with balusters is as common as the iron railing.",
    ["eclectic", "secession", "balcony", "pair"], ["Ferenc körút 18: 4.65 m", "Ferenc körút 12: 4.5 m", "Ferenc körút 28: 5.2 m"], special="iron", depths="size measured, depth typical")

# ---------------------------------------------------------------- offices, schools and other public buildings of 1957-1990 (photographs: docs/sources/houses_kinds.md)
PUBLIC = ["slab60", "upper", "main", "top", "office"]
o = opening(3.10, 1.55, 1.0, depth=8, joinery=dict(MODERN4, sashes=4, post=0.09))
piece("pub_band", "Window band between smooth parapets", "upper", (3.2, 3.3), [o], [part("box", "parapet in the stuff and colour of the wall", 0, 0.0, 3.20, 0.97, 10, "wall")],
    "By far the most common front of these years: 51 of 134 houses read from photographs. Parapets of plaster, washed concrete, brick or tiles.", PUBLIC, ["Gyáli út 36", "II. János Pál pápa tér 7", "Távíró utca 5"])
o = opening(2.94, 1.74, 0.98, depth=6, joinery=dict(MODERN4, sashes=4, post=0.06))
piece("pub_panel", "Curtain of aluminium posts with coloured sheets", "upper", (3.0, 3.3), [o], [part("box", "coloured sheet below the window", 0, 0.06, 2.88, 0.87, 3, "trim"), part("box", "post", 0, 0.0, 0.06, 3.3, 9, "frame")],
    "Light blue, green, yellow, orange, lilac grey or dark brown sheets.", PUBLIC, ["Dankó utca 4-8", "Bláthy Ottó utca 3", "Ifjúmunkás utca 1"])
o = opening(3.30, 2.25, 1.0, depth=-2, joinery=dict(MODERN4, sashes=4, post=0.08))
piece("pub_grid", "Field of a concrete grid", "upper", (3.6, 3.3), [o], [part("box", "slab", 0, 0.0, 3.6, 0.30, 32, "wall"), pair("box", "half a pillar", 1.725, 0.0, 0.15, 3.3, 32, "wall"), part("box", "panel below the window", 0, 0.3, 3.3, 0.7, 2, "trim")],
    "The grid stands out of the front by 0.3 m and carries loggias on some houses.", PUBLIC, ["Alsó erdősor 14-16", "Ungvár utca 36", "Mogyoródi út 59-63"])
o = [opening(1.26, 1.65, 0.95, x=s * 0.75, depth=-2, joinery=dict(WHITE, transom=0)) for s in (-1, 1)]
piece("pub_ribs", "Narrow windows between upright ribs", "upper", (3.0, 3.3), o, [part("box", "rib", 0, 0.0, 0.16, 3.3, 30, "wall"), part("box", "dark field below the windows", 0, 0.0, 2.84, 0.92, 4, "trim")],
    "Ribs of concrete or pipes run over the whole height.", PUBLIC, ["Hungária körút 112-114", "Ond vezér park 5", "Losonci tér 2-4", "Haller utca 27"])
o = opening(2.10, 2.50, 0.05, depth=14, joinery=dict(MODERN3, post=0.07))
piece("bal_bars30", "Balcony of the 1930s with plain bars", "balcony", (3.3, 3.45), [o], [part("slab", "slab", 0, -0.14, 2.9, 0.14, 100, "trim"), rail("railing on three sides", 2.80, 0.95, 95)],
    "Thin straight slab, door of three leaves as wide as the windows beside it.", ["modern30", "socreal", "villa", "balcony"], ["Bajcsy-Zsilinszky út 19/a"], special="iron")
piece("ori_box30", "Closed box of the 1930s", "balcony", (3.4, 3.45), [], [part("box", "box", 0, 0.0, 2.7, 3.45, 75, "wall")],
    "Smooth box in front of the wall with a window of four leaves and a narrow one in each side; one above the other over all floors.", ["modern30", "socreal", "balcony", "oriel"], ["Attila út 133", "Belgrád rakpart 12"])

# where gates, shops, balconies and other pieces outside the house types are found
WHERE = {
    "bal_bars30": "Újlipótváros, Lipótváros, Attila út", "ori_box30": "Újlipótváros, Belgrád rakpart, Attila út",
    "bal_iron_pair": "Ferenc and József körút, Rákóczi út",
    "gate_arch": "Andrássy út, Great Boulevard, Lipótváros, inner Józsefváros", "gate_rect": "side streets of Pest, Ferenc and József körút", "gate_baroque": "Castle, Víziváros, old Óbuda", "gate_secession": "Belgrád rakpart, Bartók Béla út, Városliget",
    "gate_modern": "Újlipótváros, Bartók Béla út, Margit körút, Attila út", "gate_panel": "all housing estates", "door_house": "hills of Buda, Zugló, outer districts", "door_office": "Váci út, inner city, new blocks",
    "shop_arch": "Andrássy út, Great Boulevard", "shop_rect": "all shopping streets", "shop_wood": "Váci utca, Castle, Bartók Béla út, Erzsébetváros", "shop_wide": "Újlipótváros, Rákóczi út, estates, new blocks", "shop_shutter": "Rákóczi út, József körút, side streets of districts VII, VIII and IX",
    "bal_iron": "all old districts", "bal_baluster": "Andrássy út, Great Boulevard, Belgrád rakpart", "bal_bowed": "Art Nouveau houses, Ferenc körút 16", "bal_concrete": "Újlipótváros, Attila út, Margit körút, villas of the 1930s", "bal_steel60": "Kelenföld, Lágymányos, Óbuda, gaps in the inner districts",
    "bal_glass": "new blocks everywhere", "ori_old": "corner houses of the Great Boulevard, Belgrád rakpart 17, Bartók Béla út 52", "pan_loggia": "all housing estates", "pan_loggia_glazed": "all housing estates", "new_loggia": "Corvin sétány, Balázs Béla utca, Váci út",
    "yard_gallery": "courtyards of apartment houses in Pest, seldom in Buda", "yard_window": "courtyards", "yard_shaft": "light shafts", "grd_arch": "Andrássy út and side streets of Terézváros", "grd_rect": "side streets of all old districts", "grd_modern": "Újlipótváros, Bartók Béla út",
    "grd_garage": "estates, hills of Buda", "grd_blank": "everywhere", "bar_ground": "Castle, Víziváros, old Óbuda", "ecl_attic": "Andrássy út, Great Boulevard", "mod_small": "stairs and bathrooms of 1930-1985", "pan_stair": "housing estates", "pan_blank": "end walls of the estates",
    "ind_door": "Kőbánya, Ferencváros, Kelenföld", "box_entrance": "supermarkets", "blank": "everywhere"}

if __name__ == "__main__":
    for p in P:
        print(p["index"], p["name"], p["role"], p["cell"], "priority", p["priority"], len(p["parts"]))
