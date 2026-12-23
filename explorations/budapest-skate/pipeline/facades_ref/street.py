"""The rest of facades.json: conventions, mouldings, roofs, courtyards, fire walls, plates, street things, cars and the list of real houses.

how: "measured" on rectified pictures, "counted" on contact sheets, "seen" on several pictures with the size estimated beside a known thing,
"typical" = building practice, not checked on a picture.
"""
import json
from collections import Counter

import commons as C
import features as F
import labels as L
import palettes as PAL

META = dict(
    version=1, date="2026-12-23", owner="facade research", text="docs/facades.md", sources="docs/sources/facades.md",
    units="metres; 'out' of a part and depth_cm are centimetres",
    honesty="how/n/depths_from tell what was measured. Weights of house types and all 'estimated' numbers were read from contact sheets by eye.",
    use="styles[style].types lists house types with weights for main streets, side streets and outer districts. Choose one type for each building (weight of its zone, years), then take the piece of each storey from type.pieces: main = first upper floor, upper = "
        "floors between, top = last floor; with two storeys only top. The weights inside a list choose one piece for the whole storey. If the storey is named in type.alternate, its two pieces take turns along the axes. Ground floor, gate and yard pieces are in styles[style]. "
        "type.balcony replaces balcony.pieces of the style, an empty list means no balcony. windows_as_above: the ground floor has the windows of the upper floors.",
    heights="eave = top of the cornice, where the gutter hangs. storey = (eave - cornice.height) / (levels - 1 + split.ground + split.frieze). Ground floor = split.ground x storey. Frieze = split.frieze x storey: bare wall between the last storey and the underside of the cornice.",
    zones="main: address on a main street and more than two storeys; outer: at most two storeys or more than 4.5 km from Deák tér; side: the rest")
FRAME = dict(x="0 is the middle of the axis", z="0 is the floor of the storey, on the ground floor the pavement", out="cm in front of the wall face, negative = behind it",
             parts=dict(box="flat slab standing out", band="moulding along x with ends that return to the wall", frame="band around an opening, b = its width", panel="sunk field", pediment="triangle, segment or bent gable, b = width of its frame, field = depth of the inner field",
                        console="bracket, out at the top, foot at the bottom", pilaster="flat strip with capital (cap) and base heights", column="round or half round shaft, w = diameter", balusters="turned balusters, pitch and thickness d", bars="upright (or level) bars, pitch and thickness d, belly = swelling in cm",
                        ornament="modelled relief, motif names its subject", slats="narrow boards or ribs", slab="balcony or canopy slab, out = depth", shell="solid parapet, t = thickness", glazing="sheet of glass", joints="grooves", grille="iron bars before an opening", oriel="body of a bay window", backwall="wall at the back of a loggia", disc="round medallion"),
             joinery="sashes side by side, transom = height of the cross bar as a share of the opening (0 none), frame/post/rail/bar = widths in m, panes = cross bars in each leaf, grid = pane size, split = share of the first leaf",
             opening="rise: height of the arch above the springing; depth_cm: reveal from the wall face to the window frame")
PROFILES = dict(
    cornice_rich=dict(note="eclectic main cornice from bottom to top, height 0.76, overhang 0.73 (measured means). Below it a frieze of 0.5 to 1.1 m, often with attic windows, brackets or garlands",
                      steps=[dict(part="lower moulding", h=.10, out=.08), dict(part="dentils", h=.10, out=.14, pitch=.18, width=.10), dict(part="brackets", h=.32, out=.55, pitch=.75, width=.20), dict(part="hanging plate", h=.16, out=.62), dict(part="gutter moulding", h=.18, out=.73)], how="overall size measured, steps typical"),
    string_course=dict(height=.24, out=.11, variants=[dict(name="moulded, also the sill of the windows", height=.16, out=.14), dict(name="flat band", height=.35, out=.03), dict(name="with dentils", height=.22, out=.13, pitch=.16)], how="seen"),
    plinth=dict(height="see style", out=.06, top="chamfer 4 cm", how="typical"),
    downpipe=dict(diameter=.12, material="zinc, or painted like the wall", foot="cast iron, 1.6 m high, dark", place="at the border of two houses, every 12 to 18 m on long fronts", how="seen"))
ROOFS = dict(
    colours=dict(tile_red=[["#8f4f3c", .35], ["#a3614a", .30], ["#7a4437", .20], ["#b57659", .15]], tile_brown=[["#5f463c", .6], ["#74584a", .4]], tile_grey=[["#6d6a65", .5], ["#7f7b74", .5]], slate=[["#55585c", .5], ["#686b6e", .3], ["#7b7670", .2]],
                 metal_green=[["#7d9f8b", .5], ["#93b3a0", .3], ["#5f7f6e", .2]], metal_grey=[["#83888b", .5], ["#9a9ea0", .3], ["#63686b", .2]], metal_red=[["#7f4238", .6], ["#93554a", .4]], bitumen=[["#4b4b4e", .6], ["#66645f", .4]], gravel=[["#8b867c", 1]], concrete=[["#94908a", 1]], how="estimated from contact sheets"),
    slope_deg=dict(eclectic="30 to 35 to the street, single slope of 20 to 25 to the courtyard over the side wings", secession="35 to 60, broken forms, small towers at corners", baroque="42 to 48, continuous ridge along the street", modern30="flat or 5 to 25 behind a parapet", socreal="30 to 35, hipped",
                   villa="35 to 50 with broken outline", house="35 to 45; cube houses pyramid of 25 to 30", church="45 to 60", how="typical, seen on roof pictures"),
    dormers=dict(baroque="small eyebrow dormers 0.9 x 0.35 m, two to four on each street slope (Fortuna utca, Tárnok utca)", eclectic="loft windows flat in the roof on every fourth house, in groups of 4 to 8, 0.78 x 1.18 m; few real dormers", secession="tall dormers 1.6 m wide", how="seen"),
    chimneys=dict(eclectic="6 to 12 stacks for each house, brick, 0.5 x 1.2 to 3.0 m, 1.0 to 2.5 m above the ridge, along fire walls and on the ridge of the side wings, with 3 to 6 clay or steel pipes", bartok_50="three brick stacks 0.75, 0.85 and 1.25 wide just behind the eaves (measured)", baroque="2 to 4 rendered stacks 0.6 x 0.9",
                  modern30="2 to 4 rendered blocks 0.6 x 2.0 and a lift head 3 x 3 x 2.5", how="seen"),
    things=dict(aerials="2 to 5 television aerials 2 to 4 m high for each old house", panel="lift heads 3 x 4 x 2.8, vents every 6 m, mobile phone masts of 5 m on every fifth block", dishes="one dish of 0.8 m for every ten flats, on balconies and beside windows", conditioners="one box 0.8 x 0.55 x 0.3 for every eight flats, on facades, more on south fronts", how="seen"))
COURTYARD = dict(
    note="The most typical inner view of Budapest: a yard with open access galleries on every floor.", share="nine of ten eclectic houses with three or more storeys",
    gallery=dict(depth=[1.0, 1.2], slab=.14, brackets=dict(pitch=[1.5, 3.0], out=.95, height=.40, material="wrought iron or stone"), rail_height=[.95, 1.05], bar_pitch=.13, bar=.014, handrail=.035, pattern="straight bars, every second or third with a ring or scroll in the upper quarter", sides="on two sides in narrow yards, on three or four in wide ones", colours=PAL.IRON),
    floor="yellow ceramic bricks (keramit) 0.20 x 0.10, concrete slabs or asphalt; one drain, bins, a carpet beating frame, a tree or potted plants", stairs="open stair hall with stone steps, windows 1.2 x 2.2 between floors, later a lift shaft of steel and glass",
    walls="render dull yellow, beige or grey, darker under the slabs, patches of missing render at the foot", wall_colours=[["#c2b389", .35], ["#b5a88f", .30], ["#a39b8c", .20], ["#d2c6a6", .15]], passage="vaulted passage 2.5 to 3.5 m wide and 5 m high from the gate to the yard, lamps on the walls, letter boxes", how="seen on 17 courtyard pictures, sizes typical")
FIRE_WALLS = dict(note="Blind walls that a lower neighbour or a gap leaves bare. Up to 25 m high, without cornice or window.", surface=dict(bare_brick=.30, rough_render=.55, insulated_and_painted=.10, mural=.05), colours=[["#a69c8c", .4], ["#b8ad9a", .25], ["#94867a", .15], ["#9a6a55", .20]],
                  marks="dark strips of old chimneys 0.4 m wide every 3 to 5 m, outline of a lost lower house, patches of new mortar, one to four small windows that were broken in later", murals="about 60, mostly in Erzsébetváros and Terézváros, over the whole wall", how="seen, shares estimated")
GROUND_THINGS = dict(
    graffiti=dict(up_to=2.1, houses=dict(main=.25, side=.55, outer=.25), marks_for_10_m=[1, 6], size=[.3, 1.4], colours=[["#1d1d20", .60], ["#c9cacb", .10], ["#31538f", .10], ["#8f2f2f", .08], ["#e8e6e0", .07], ["#4c7a4a", .05]], note="tags on shutters, plinths, meter boxes; large pictures on closed shops and fire walls. Repainted patches of slightly different wall colour at the same height", how="seen, shares estimated"),
    dirt="soot stays under cornices, hoods and sills and on every ledge; rain washes the free wall; splash zone 0.5 m high at the foot, damp stains up to 1.5 m in side streets", lost_render="one eclectic house of six shows bare brick, mostly at the foot, under balconies and at broken gutters; patches 0.2 to 3 m",
    meter_box=dict(size=[.60, .85, .03], z=.9, colour="#b9b6ae"), gas_box=dict(size=[.40, .40, .20], z=.5, colour="#d8b13a"), intercom=dict(size=[.20, .35, .03], z=1.4, colour="#8f9294"), conditioner=dict(size=[.80, .55, .30], z=3.2),
    bracket_signs=dict(size=[.7, .7, .12], z=[2.8, 3.6], houses=dict(main=.7, side=.3)), awnings=dict(share=dict(main=.15, side=.05), out=1.2, z=2.6, height=.9, colours=[["#8d3b32", .3], ["#2f4f3c", .2], ["#d9d2c0", .25], ["#2b3036", .25]]), pharmacy_cross="green cross 0.7 m, lit", tobacco="brown sign with a white T and a ring 18, on every third corner", how="seen")
PLATES = dict(
    street_name=dict(ratio=2.3, size=[.60, .26], z=[2.6, 3.4], place="on the corner house, on both streets, 0.3 to 1.0 m from the corner", ground="#f2f1ec", ink="#161616", border="black line 6 mm wide, 12 mm from the edge, rounded corners", screws="four, in the corners",
                     lines=[dict(text="III. kerület, Óbuda", font="serif, small", height=.030, place="top, centred; on some plates with the arms of the district at the left"), dict(text="Goldberger Leó utca", font="condensed serif, bold", height=.075, place="middle"), dict(text="7 → 6", font="serif", height=.035, place="bottom: numbers of the block with a feathered arrow; without numbers a thin line with a small diamond")],
                     old="in districts V, VIII and XIII older plates sit in a black cast iron frame 5 cm wide with knobs at the corners", how="ratio measured on two plates, layout read from twelve, size estimated"),
    house_number=dict(size=[.20, .20], z=[2.2, 3.4], place="beside or above the gate", ground="#f2f1ec", ink="#161616", kinds={"white enamel, black figures": .60, "blue enamel, white figures": .15, "metal figures": .15, "stone or glass lamp with the number": .10}, how="size measured on three houses (0.18 to 0.21), kinds estimated"),
    plaques="stone or bronze memorial plates 0.6 x 0.4 at 2.2 m on every tenth house of the inner districts")
STREET = dict(
    pavements=[dict(name="poured asphalt with patches", share=dict(main=.35, side=.70, outer=.60), colour="#77746f", note="patches 0.5 to 3 m, darker when new, edges sealed; cable trenches along the houses 0.6 m wide"), dict(name="concrete pavers (térkő)", share=dict(main=.30, side=.20, outer=.35), colour="#9a958c", size=[.20, .10]),
               dict(name="stone slabs, granite or andesite", share=dict(main=.35, side=.10, outer=.05), colour="#8f8c87", size=[.60, .40], note="Andrássy út, Váci utca, Károly körút; lines of dark small setts between")],
    kerb=dict(width=.25, height=[.08, .14], length=1.0, colour="#8b8882", note="granite or basalt; flush at crossings"), setts=[dict(name="large basalt cubes", size=.18, joint=.015, pattern="rows across the road or diagonal", colour="#5f5e5d", where="Castle, side streets of Józsefváros and Ferencváros, beside tram rails"), dict(name="small cubes", size=.10, joint=.010, pattern="fans or arcs", colour="#6a6866", where="Castle, squares"),
                                                                                                                                                                    dict(name="yellow ceramic bricks", size=[.20, .10], pattern="herringbone", colour="#a8905c", where="gate passages, courtyards, Bem rakpart")],
    lamps=[dict(name="old iron post with one or two lanterns", height=4.5, colour="#26302b", where="Castle, Andrássy út, Danube promenade"), dict(name="lamp on a wire over the road", height=7.5, where="most side streets of Pest"), dict(name="grey steel post with an arm", height=9.0, colour="#8f9294", where="boulevards, outer streets"), dict(name="wall lantern", height=4.2, where="Castle")],
    bins=dict(round_green=dict(diameter=.42, height=.75, colour="#8fae2f", note="lime green, on a post"), old=dict(diameter=.40, height=.70, colour="#3a3d3f")), bollards=[dict(name="dark green iron post with a ball", height=.95, diameter=.10, colour="#23382e"), dict(name="dark cube", height=.45, colour="#3a3b3c"), dict(name="white concrete stud beside tram rails", height=.35, colour="#d8d6d0")],
    advertising_column=dict(height=3.4, diameter=1.25, colour="#1f3a63", cap="ring and shallow dome", note="posters on a white ground"), kiosk=dict(size=[3.0, 2.2, 2.9], colour="#2f4b3c", note="news and flower stands, dark green or brown, flat projecting roof"),
    tram_stop=dict(platform_height=.25, width=[2.0, 3.5], shelter=dict(length=4.0, depth=1.5, height=2.5, note="steel and glass, dark grey, advert box at one end"), sign="dark green cast frame on a post with a tram pictogram, name of the stop and MEGÁLLÓ; new ones flat, blue and yellow", rails="yellow and grey steel hoops along the road side, 1.0 m high"),
    hydrant=dict(height=.80, colour="#a8322b"), phone_box=dict(size=[.95, .95, 2.2], note="few left, pink or grey"), glass_bank=dict(size=[1.6, 1.2, 1.5], colours=["#2f6b45", "#d9a21b", "#2d5c93"]), telecom_box=dict(size=[.8, .4, 1.2], colour="#8d9092"), manhole=dict(diameter=.62, colour="#55504b"), how="seen on the sheet x_street, sizes typical")
CARS = F.CARS


def houses():
    """The houses of the best known streets with colour, storeys and special features."""
    known = {(q["street"], q["number"]): q for q in json.loads((C.HERE / "land.json").read_text())}
    cls, out = PAL.classes(), []
    for street, no, label, storeys, text in F.seen():
        q, c = known[street, no], label[1]
        own = F.own_colour(street, no, c)
        middle = cls[c]["swatches"][len(cls[c]["swatches"]) // 2][0]
        out.append(dict(street=street, number=no, osm=q["osm"], style=L.STYLE[label[0]], storeys=storeys or (int(float(q["levels"])) if q["levels"] else None), storeys_from="counted on the picture" if storeys else "OpenStreetMap" if q["levels"] else None,
                        levels_osm=int(float(q["levels"])) if q["levels"] else None, colour=cls[c]["name"], wall=own or middle, wall_from="pixels of this house" if own else "middle swatch of the colour class", features=text, photo=q["photo"]))
    return out


def evidence():
    m = json.loads((C.HERE / "measures.json").read_text())
    p = C.HERE / "photos.json"
    photos = json.loads(p.read_text()) if p.exists() else []
    lab = [r for r in L.rows() if r["label"] != "x"]
    whole = lambda v: [whole(x) for x in v] if isinstance(v, list) else None if isinstance(v, float) and v != v else v     # JSON has no NaN
    laser = json.loads((C.HERE / "check_heights.json").read_text())
    return dict(measured_facades=[{k: (round(v, 2) if isinstance(v, float) else v) for k, v in f.items() if k in ("id", "style", "address", "front", "ground", "top", "wall", "bay", "cornice")} for f in m["facades"]], summary=m["summary"],
                colour_count=dict(fronts=len(lab), by_style=dict(Counter(L.STYLE[r["label"][0]] for r in lab))), laser_check=laser, photos_per_style=dict(Counter(q["style"] for q in photos)))
