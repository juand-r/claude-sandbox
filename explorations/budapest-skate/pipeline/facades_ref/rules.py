"""The rules of every style: heights, axes, house types (which piece on which storey), cornices, balconies, ground floors, colours.

A number written as m(mean, sd, n) was measured on n facades (measures.py), e(mean, sd) is an estimate from the contact sheets or common
building practice.  Weights: [main streets, side streets, outer districts and low houses].
"""


def m(mean, sd, n, note=None):
    return dict(mean=mean, sd=sd, n=n, how="measured", **({"note": note} if note else {}))


def e(mean, sd, note=None):
    return dict(mean=mean, sd=sd, n=0, how="estimated", **({"note": note} if note else {}))


# numbers of web/src/world/facade/profiles.js
NONE, CLASSIC, SIMPLE, SLAB, EAVES = 0, 1, 2, 3, 4
FIRST, EVERY, LAST = 1, 2, 4

RUSTIC = [
    dict(index=0, name="none"),
    dict(index=1, name="bands", where="ground floor", course=0.45, course_range=[0.26, 0.53], block=None, joint_cm=4, depth_cm=3, note="horizontal joints only; pitch measured on five houses of the Castle: 0.26, 0.33, 0.44, 0.49, 0.53"),
    dict(index=2, name="blocks", where="ground floor", course=0.45, course_range=[0.38, 0.55], block=0.95, joint_cm=4, depth_cm=3, note="joints both ways, upright joints shifted by half a block"),
    dict(index=3, name="rough blocks", where="ground floor", course=0.50, course_range=[0.40, 0.60], block=0.90, joint_cm=5, depth_cm=8, note="faces left rough or cut as cushions, palaces and rich houses"),
    dict(index=4, name="ashlar lines", where="whole wall", course=0.36, course_range=[0.30, 0.45], block=0.85, joint_cm=2, depth_cm=1.5, note="thin joints in the render of the whole wall"),
]
QUOINS = [dict(index=0, name="none"), dict(index=1, name="alternating blocks", width=[0.60, 0.40], height=0.42, depth_cm=4), dict(index=2, name="flat strip", width=[0.65, 0.65], height=None, depth_cm=4)]
PARAPET = [dict(index=0, name="none"), dict(index=1, name="balustrade on the cornice", height=0.95, depth_cm=25), dict(index=2, name="solid parapet of a flat roof", height=0.90, depth_cm=20),
           dict(index=3, name="curved gable over the middle or the corner", height=3.0, width=6.0, depth_cm=30), dict(index=4, name="panel parapet with ventilation holes", height=0.90, hole=0.15, pitch=1.0, depth_cm=16)]

# colour classes: shares were counted by eye on 798 house fronts, see labels.py; the swatches come from palettes.py
FRAME = dict(white="#dedcd6", cream="#d9cfb8", brown="#5b4032", oxblood="#5a2f2a", oak="#8a6238", green="#33493c", grey="#6b6d6e", anthracite="#33373a", red="#8c3038", blue="#3f5a75", alu="#9ea2a4")


def t(name, weight, years, where, wall="plaster_weathered", rustic=((1, 1),), courses=((FIRST, 1),), cornice=None, note="", balcony=None, alternate=(), uses=(), storey=None, trim=(), **pieces):
    """uses: the type is for these uses of a building only, and they take no other type.  storey: its own height of the storeys.  trim: its own rule for the colour of trim, as in the colours of the style."""
    return dict(balcony=balcony, alternate=list(alternate), name=name, weight=dict(zip(("main", "side", "outer"), weight)), years=years, where=where, wall_surface=wall,
                rustic=[list(x) for x in rustic], courses=[list(x) for x in courses], cornice=cornice, note=note, **(dict(uses=list(uses)) if uses else {}), **(dict(storey=storey) if storey else {}), **(dict(trim_rule=[list(x) for x in trim]) if trim else {}),
                pieces={k: ([list(x) for x in v] if isinstance(v, (list, tuple)) else [[v, 1]]) for k, v in pieces.items()})


WORK = ("office", "public", "hotel", "retail", "transport")              # uses of buildings (buildings_style.USE) that are no dwellings
STYLE = {}
STYLE["eclectic"] = dict(
    title="Apartment house of 1860-1914 (historicism)", years=[1860, 1914], levels=dict(main=[4, 5], side=[3, 4], outer=[1, 2]),
    ground=m(5.53, .55, 14, "main streets; the shop with its mezzanine. Side streets about 4.6, one or two storey houses 3.9"), main_storey=m(4.54, .44, 14), storey=m(4.39, .39, 29, "houses of up to four storeys"), storey_by_levels={"5": 3.8, "6": 3.8}, top_storey=m(4.24, .30, 12, "last full storey measured from its floor to the next line of floors"),
    frieze=m(1.14, .88, 14, "extra wall between the last storey and the cornice, holds the attic windows"), split=dict(ground=1.25, frieze=.26),
    bay=m(2.78, .25, 11, "pairs of windows: 4.2 to 4.8"), window=[m(1.07, .13, 42), m(2.22, .22, 42)], glass_share=.20, recess=m(.15, .02, 4), end_pier=e(1.0, .3), plinth=e(.80, .25, "0.8 to 1.1 with basement windows in side streets, 0.3 under shops"),
    cornice=dict(kinds=[[CLASSIC, .75], [SIMPLE, .25]], height=m(.76, .30, 13), out=m(.73, .27, 9), brackets=dict(share=.7, pitch=.75, width=.22, height=.45)),
    quoins=[[0, .6], [1, .15], [2, .25]], parapet=[[0, .88], [1, .10], [3, .02]],
    balcony=dict(houses=dict(main=.90, side=.55, outer=.05), axes=dict(mean=.20, sd=.12), floors={"1": .70, "2": .40, "3": .12, "4": .04}, place={"middle axis": .55, "middle and ends": .25, "ends": .20},
                 pieces=[["bal_iron", .55], ["bal_baluster", .35], ["ori_old", .10]], note="A house has one to three balconies, on one or two floors, not on every floor. 13 of 14 measured houses on main streets have one."),
    ground_floor=dict(shops=dict(main=.90, side=.40, outer=.15), shop_pieces=[["shop_rect", .34], ["shop_arch", .30], ["shop_wide", .12], ["shop_wood", .10], ["shop_shutter", .14]],
                      window_pieces=[["grd_rect", .40], ["grd_arch", .20], ["ecl_arch_ring", .10], ["ecl_bare", .10], ["ecl_frame", .12], ["bar_ground", .08]],          # by eye, second round of repairs: not one window for the whole city
                      gate_pieces=[["gate_arch", .50], ["gate_rect", .30], ["gate_baroque", .10], ["gate_modern", .05], ["gate_secession", .05]], gate_place={"middle": .60, "end": .40}),
    yard=dict(gallery=.90, pieces=[["yard_gallery", .75], ["yard_window", .25]]), dirt=e(.45, .25),
    colours=dict(wall=dict(B=73, C=52, G=38, W=25, Y=18, K=16, P=15, O=14, T=12, D=9, R=8, N=2, L=1), trim={"lighter than the wall": .55, "as the wall": .30, "stone grey": .15},
                 frame=dict(white=.54, brown=.24, oxblood=.08, oak=.06, green=.04, grey=.04), base={"as the wall": .45, "darker, stone grey": .40, "painted by the shop": .15}),
    types=[
        t("hoods", (26, 24, 6), [1865, 1905], "everywhere inside and along the Great Boulevard", courses=((FIRST, .4), (FIRST | LAST, .4), (EVERY, .2)), rustic=((1, .5), (2, .4), (0, .1)),
          main=(("ecl_pediment", .45), ("ecl_hood", .55)), upper="ecl_hood", top=(("ecl_frame", .8), ("ecl_attic", 0), ("ecl_segment", .2))),
        t("segments", (14, 14, 3), [1870, 1905], "Teréz and Erzsébet körút, Belgrád rakpart, Józsefváros", courses=((FIRST, .4), (EVERY, .6)), rustic=((1, .6), (2, .4)),
          main=(("ecl_pediment", .6), ("ecl_segment", .4)), upper=(("ecl_arch_hood", .5), ("ecl_segment", .5)), top=(("ecl_segment", .4), ("ecl_frame", .6)), alternate=("main",), note="Triangular and segmental pediments in turn on the first floor, as on Teréz körút 27."),
        t("round arches in ashlar", (7, 4, 1), [1875, 1890], "Andrássy út, Bajcsy-Zsilinszky út, Teréz körút", "plaster_smooth", ((4, 1),), ((EVERY, 1),), main="ecl_arch_ring", upper="ecl_arch_ring", top="ecl_arch_ring"),
        t("Florentine twin lights", (3, 1, 0), [1880, 1895], "Teréz körút 13, Andrássy út", "plaster_smooth", ((4, 1),), ((EVERY, 1),), main="ecl_bifora", upper="ecl_bifora", top="ecl_bifora"),
        t("pairs of windows", (17, 9, 1), [1885, 1910], "Ferenc and József körút, Rákóczi út", courses=((FIRST | LAST, .5), (EVERY, .5)), rustic=((1, .7), (2, .3)),
          main=(("ecl_pair_segment", .5), ("ecl_pair_hood", .5)), upper=(("ecl_pair_hood", .6), ("ecl_pair_segment", .4)), top="ecl_pair_hood", note="Uses axes of 4.2 to 4.8 m. The gate axis has a single window.", balcony=[["bal_iron_pair", 1]]),
        t("brick and render", (9, 10, 4), [1880, 1908], "Ferenc körút, Belgrád rakpart 3-4, Ferencváros, schools", "brick_red", ((1, .8), (2, .2)), ((EVERY, .7), (FIRST, .3)),
          main="ecl_brick_window", upper="ecl_brick_window", top=(("ecl_brick_window", .6), ("ecl_arch_hood", .4)), note="Brick red-brown 7 of 10, orange 2, yellow 1; ground floor always rendered."),
        t("brick with blind arches", (3, 1, 0), [1880, 1895], "Ferenc körút 12", "brick_old", ((2, 1),), ((LAST, .5), (EVERY, .5)), main="ecl_arcade_blind", upper="ecl_arcade_blind", top="ecl_arcade_blind"),
        t("neo-Baroque cartouches", (13, 9, 1), [1888, 1912], "Great Boulevard, Lipótváros, Bartók Béla út", courses=((FIRST, .5), (FIRST | LAST, .5)), rustic=((1, .9), (0, .1)),
          main=(("ecl_cartouche", .6), ("ecl_pediment", .4)), upper="ecl_cartouche", top=(("ecl_cartouche", .4), ("ecl_frame", .6))),
        t("plain", (3, 18, 62), [1860, 1914], "outer Józsefváros, Ferencváros, Angyalföld, Óbuda, Kőbánya; all houses of one or two storeys", rustic=((0, .6), (1, .4)), courses=((FIRST, .6), (0, .4)), cornice=SIMPLE,
          main="ecl_plain", upper="ecl_plain", top="ecl_plain"),
        t("ornament lost", (5, 10, 22), [1860, 1914], "houses repaired after 1945 with smooth render, all districts", "plaster_rough", ((0, 1),), ((0, .6), (FIRST, .4)), SIMPLE, main="ecl_bare", upper="ecl_bare", top="ecl_bare"),
    ])
STYLE["secession"] = dict(
    title="Art Nouveau apartment house", years=[1898, 1914], levels=dict(main=[5, 6], side=[4, 5], outer=[2, 3]),
    ground=m(5.17, .52, 5), main_storey=m(3.98, .12, 6), storey=m(3.97, .21, 22), top_storey=m(3.78, .57, 6, "last floor to the eave"), frieze=m(-.2, .57, 6, "none; the last storey ends at the eave, often a further storey stands in the roof"), split=dict(ground=1.30, frieze=0),
    bay=m(4.26, 1.02, 3, "only three houses, from 2.9 to 5.3; the cell of the pieces, 3.4, is the better choice"), window=[m(1.89, .37, 28), m(2.09, .28, 28)], glass_share=.24, recess=m(.15, .03, 2), end_pier=e(.9, .3), plinth=e(.70, .2),
    cornice=dict(kinds=[[SIMPLE, .45], [EAVES, .30], [CLASSIC, .25]], height=e(.45, .2), out=e(.6, .25)), quoins=[[0, 1]], parapet=[[0, .55], [3, .40], [1, .05]],
    balcony=dict(houses=dict(main=.95, side=.85, outer=.4), axes=dict(mean=.35, sd=.15), floors={"1": .8, "2": .9, "3": .9, "4": .8, "5": .5}, place={"middle axis": .35, "ends": .45, "middle and ends": .20},
                 pieces=[["bal_bowed", .45], ["ori_old", .30], ["bal_iron", .25]], note="Balconies stand above each other on several floors. Every second house has a bay window through three storeys."),
    ground_floor=dict(shops=dict(main=.75, side=.35, outer=.1), shop_pieces=[["shop_rect", .5], ["shop_arch", .2], ["shop_wood", .15], ["shop_shutter", .15]], window_pieces=[["grd_rect", .45], ["grd_arch", .15], ["sec_tall", .20], ["sec_segment", .20]], gate_pieces=[["gate_secession", .6], ["gate_rect", .25], ["gate_arch", .15]], gate_place={"middle": .65, "end": .35}),
    yard=dict(gallery=.75, pieces=[["yard_gallery", .6], ["yard_window", .4]]), dirt=e(.35, .2),
    colours=dict(wall=dict(B=17, G=14, W=14, C=12, O=6, P=3, T=2, Y=2, D=2), trim={"as the wall": .55, "lighter than the wall": .35, "ceramic accents": .10}, frame=dict(white=.62, brown=.16, cream=.10, red=.06, green=.06), base={"as the wall": .5, "darker, stone grey": .5}),
    types=[
        t("wide windows", (40, 40, 60), [1902, 1914], "Belgrád rakpart, Bartók Béla út, Városliget", "plaster_rough", ((0, .7), (1, .3)), ((0, .6), (FIRST, .4)), main="sec_triple", upper=(("sec_segment", .6), ("sec_triple", .4)), top=(("sec_triple", .6), ("sec_arch", .4))),
        t("tall windows with flower fields", (25, 30, 30), [1898, 1908], "Teréz- and Erzsébetváros, Lipótváros", "plaster_smooth", ((1, .5), (0, .5)), ((FIRST, .7), (0, .3)), main="sec_tall", upper="sec_tall", top=(("sec_arch", .5), ("sec_tall", .5))),
        t("bent gables", (20, 20, 10), [1905, 1914], "Belgrád rakpart, Újlipótváros, Bartók Béla út", "plaster_rough", ((0, 1),), ((0, 1),), main="sec_gable_hood", upper="sec_triple", top="sec_gable_hood"),
        t("columns through the floors", (15, 10, 0), [1905, 1914], "Belgrád rakpart 13-15", "plaster_rough", ((0, 1),), ((LAST, .5), (0, .5)), main="sec_pair_columns", upper="sec_pair_columns", top="sec_triple"),
    ])
STYLE["baroque"] = dict(
    title="Town house of the 18th and early 19th century", years=[1700, 1850], levels=dict(main=[2, 3], side=[2, 2], outer=[1, 1]),
    ground=m(4.03, .54, 9), main_storey=m(3.58, .55, 9, "to the underside of the cornice"), storey=e(3.6, .5), top_storey=m(3.58, .55, 9), frieze=e(0, .1), split=dict(ground=1.12, frieze=0),
    bay=m(3.06, .54, 9), window=[m(1.07, .11, 10), m(1.92, .24, 10)], glass_share=.17, recess=m(.045, .015, 5), end_pier=e(1.2, .4), plinth=e(.55, .2, "grey stone or darker paint"),
    cornice=dict(kinds=[[CLASSIC, .35], [SIMPLE, .65]], height=m(.69, .27, 8, "with an assumed projection of 0.45"), out=e(.45, .12)), quoins=[[0, .6], [1, .15], [2, .25]], parapet=[[0, 1]],
    balcony=dict(houses=dict(main=.12, side=.05, outer=0), axes=dict(mean=.15, sd=.05), floors={"1": 1}, place={"middle axis": 1}, pieces=[["bal_iron", 1]]),
    ground_floor=dict(shops=dict(main=.30, side=.08, outer=.05), shop_pieces=[["shop_wood", .5], ["shop_rect", .3], ["shop_arch", .2]], window_pieces=[["bar_ground", .65], ["bar_stone", .20], ["hou_old", .15]], gate_pieces=[["gate_baroque", .85], ["gate_arch", .15]], gate_place={"middle": .55, "end": .45}),
    yard=dict(gallery=.15, pieces=[["yard_window", 1]]), dirt=e(.15, .12),
    colours=dict(wall=dict(W=19, C=15, Y=14, R=10, P=8, G=6, N=5, O=5, U=2), trim={"white": .35, "stone grey": .50, "as the wall": .15}, frame=dict(brown=.45, white=.30, green=.20, grey=.05), base={"as the wall": .6, "darker, stone grey": .4}),
    types=[
        t("stone frames", (55, 62, 80), [1700, 1850], "Castle: Fortuna, Országház, Úri utca; Víziváros; old Óbuda", "plaster_smooth", ((0, .5), (1, .5)), ((FIRST, .7), (0, .3)), main="bar_stone", upper="bar_stone", top="bar_stone"),
        t("crowned windows", (22, 18, 5), [1720, 1800], "Castle, Batthyány tér", "plaster_smooth", ((1, .6), (0, .4)), ((FIRST, 1),), main="bar_crown", upper="bar_crown", top="bar_crown"),
        t("coupled windows", (12, 12, 10), [1790, 1850], "Úri utca 18, Víziváros", "plaster_smooth", ((1, .7), (0, .3)), ((FIRST, 1),), main="bar_pair", upper="bar_pair", top="bar_pair"),
        t("windows and niches in turn", (11, 8, 5), [1780, 1830], "Fortuna utca 13", "plaster_smooth", ((0, 1),), ((0, 1),), main=(("bar_stone", .5), ("bar_niche", .5)), upper="bar_stone", top=(("bar_stone", .5), ("bar_niche", .5)), note="Every second axis of the upper floor is a niche. With three storeys only the first upper floor has them.", alternate=("main", "top")),
    ])
STYLE["modern30"] = dict(
    title="Apartment house of 1920-1945", years=[1920, 1948], levels=dict(main=[6, 8], side=[5, 7], outer=[2, 4]),
    ground=m(4.53, .49, 5), main_storey=m(3.54, .15, 5), storey=m(3.49, .11, 16), top_storey=m(3.25, .53, 2), frieze=e(.3, .2), split=dict(ground=1.30, frieze=.1),
    bay=m(3.03, 1.10, 3, "1.9 for groups of narrow windows, 4.5 for windows of four leaves"), window=[m(2.15, .75, 22), m(1.79, .35, 22)], glass_share=.30, recess=m(.17, .03, 4), end_pier=e(.6, .3), plinth=e(.90, .3, "stone slabs"),
    cornice=dict(kinds=[[SLAB, .55], [SIMPLE, .30], [NONE, .15]], height=e(.22, .1), out=e(.35, .15)), quoins=[[0, 1]], parapet=[[2, .7], [0, .3]],
    balcony=dict(houses=dict(main=.90, side=.80, outer=.5), axes=dict(mean=.35, sd=.15), floors={"1": .95, "2": 1, "3": 1, "4": 1, "5": 1, "6": .9}, place={"ends": .6, "middle axis": .25, "all": .15},
                 pieces=[["bal_concrete", .60], ["bal_bars30", .20], ["ori_box30", .10], ["mod_french", .10]], note="Same axis on every floor. Bays that stand out by 0.8 to 1.0 m and carry the balconies between them are common."),
    ground_floor=dict(shops=dict(main=.85, side=.45, outer=.1), shop_pieces=[["shop_wide", .6], ["shop_rect", .3], ["shop_shutter", .1]], window_pieces=[["grd_modern", .65], ["mod_three", .20], ["mod_two", .15]], gate_pieces=[["gate_modern", .8], ["gate_rect", .2]], gate_place={"middle": .7, "end": .3}),
    yard=dict(gallery=.10, pieces=[["yard_window", .5], ["mod_two", .5]]), dirt=e(.35, .2),
    colours=dict(wall=dict(B=19, G=10, C=7, W=4, Y=2, K=1, P=1, O=1), trim={"as the wall": .9, "stone grey": .1}, frame=dict(white=.55, brown=.30, oak=.10, grey=.05), base={"darker, stone grey": .75, "as the wall": .25}),
    types=[
        t("three-leaf windows", (38, 36, 25), [1930, 1945], "Újlipótváros: Pozsonyi út, Szent István park; Bartók Béla út", "plaster_rough", ((0, 1),), ((0, 1),), main="mod_three", upper="mod_three", top="mod_three"),
        t("four-leaf windows", (30, 20, 10), [1932, 1942], "Belgrád rakpart 2, Attila út 69, Újlipótváros", "plaster_smooth", ((0, 1),), ((0, 1),), main="mod_four", upper="mod_four", top="mod_four", note="A third of them clad with limestone slabs."),
        t("two-leaf windows", (25, 36, 60), [1920, 1948], "Bartók Béla út, Attila út, Margit körút, Zugló", "plaster_rough", ((0, 1),), ((0, .8), (FIRST, .2)), main="mod_two", upper="mod_two", top="mod_two"),
        t("French windows", (7, 8, 5), [1936, 1948], "Attila út 57", "plaster_smooth", ((0, 1),), ((LAST, .5), (0, .5)), main="mod_french", upper="mod_french", top="mod_two"),
    ])
STYLE["socreal"] = dict(
    title="Housing and public buildings of 1945-1960", years=[1945, 1960], levels=dict(main=[4, 5], side=[3, 4], outer=[2, 4]),
    ground=e(3.6, .4), main_storey=e(3.2, .2), storey=e(3.1, .2), top_storey=e(3.1, .2), frieze=e(.4, .2), split=dict(ground=1.15, frieze=.12), bay=e(3.35, .3, "ratio of bay to storey measured on Üllői út 124/A"),
    window=[e(1.2, .15), e(1.56, .1)], glass_share=.17, recess=e(.14, .03), end_pier=e(1.0, .4), plinth=e(.80, .3),
    cornice=dict(kinds=[[SIMPLE, .75], [SLAB, .25]], height=e(.35, .1), out=e(.45, .15)), quoins=[[0, .8], [2, .2]], parapet=[[0, .95], [1, .05]],
    balcony=dict(houses=dict(main=.7, side=.6, outer=.5), axes=dict(mean=.15, sd=.08), floors={"1": .9, "2": 1, "3": 1, "4": .8}, place={"ends": .4, "middle axis": .3, "middle and ends": .3}, pieces=[["bal_concrete", .5], ["bal_bars30", .5]]),
    ground_floor=dict(shops=dict(main=.6, side=.15, outer=.05), shop_pieces=[["shop_wide", .6], ["shop_rect", .3], ["shop_shutter", .1]], window_pieces=[["soc_window", .7], ["grd_modern", .3]], gate_pieces=[["gate_modern", .6], ["gate_rect", .4]], gate_place={"middle": .8, "end": .2}),
    yard=dict(gallery=0, pieces=[["soc_window", 1]]), dirt=e(.45, .2),
    colours=dict(wall=dict(B=6, Y=6, C=4, O=3, G=3, P=1), trim={"lighter than the wall": .5, "as the wall": .5}, frame=dict(white=.60, brown=.25, oak=.15), base={"darker, stone grey": .6, "as the wall": .4}),
    types=[t("plain rows", (45, 65, 80), [1948, 1960], "Üllői út, Kerepesi út, Lágymányos, József Attila lakótelep", "plaster_rough", ((0, .7), (1, .3)), ((FIRST, .6), (0, .4)), main="soc_window", upper="soc_window", top="soc_window"),
           t("accents on the first floor", (55, 35, 20), [1950, 1958], "main streets", "plaster_rough", ((1, .7), (0, .3)), ((FIRST, .7), (FIRST | LAST, .3)), main="soc_hood", upper="soc_window", top="soc_window")])
# Offices, schools, clinics and other public buildings of 1957-1990.  Shares: 134 such houses read from photographs, of which 51 have window bands (11 of them of brick, 13 of washed concrete), 40 single windows, 15 a
# curtain with coloured sheets, 8 a grid, 7 upright ribs and 13 something else.  Hardly one has a balcony.
COLOURED, PLAIN_WALL = (("panel_parapet", .8), ("white", .2)), (("panel_parapet", .35), ("as the wall", .45), ("white", .2))
office = lambda name, share, where, wall, piece, trim=(): t(name, (share,) * 3, [1957, 1990], where, wall, ((0, 1),), ((0, 1),), uses=WORK, storey=3.3, main=piece, upper=piece, top=piece, balcony=[], trim=trim)
OFFICES_1957 = [
    office("window bands", 5, "Belgrád rakpart 5, Sas utca 23", "limestone_ashlar", "s60_ribbon"),
    office("window bands, smooth", 42, "Gyáli út 36, Távíró utca 5, Örs vezér tere 23, Salgótarjáni utca 20, Kruspér utca 2", "plaster_smooth", "pub_band"),
    office("window grid", 16, "Etele út 59-61, Lajos utca, Margit körút 43", "concrete_washed", "off_punched"),
    office("wide windows over coloured panels", 18, "Kaffka Margit köz 2-6, Ifjúmunkás utca 1", "plaster_rough", "s60_three", COLOURED),
    office("posts and coloured sheets", 12, "Dankó utca 4-8, Bláthy Ottó utca 3, Kunigunda útja 35", "metal_painted", "pub_panel", COLOURED),
    office("concrete grid", 7, "Alsó erdősor 14-16, Ungvár utca 36", "concrete_washed", "pub_grid", PLAIN_WALL),
    office("upright ribs", 5, "Hungária körút 112-114, Ond vezér park 5, Losonci tér 2-4", "concrete_washed", "pub_ribs", PLAIN_WALL)]
STYLE["slab60"] = dict(
    title="Flats and offices of 1957-1990, not prefabricated", years=[1957, 1990], levels=dict(main=[6, 8], side=[4, 6], outer=[2, 5]),
    ground=m(4.75, .99, 2, "two houses with shops"), main_storey=m(2.91, .11, 6), ground_without_shops=3.3, storey=m(2.91, .11, 6), top_storey=e(2.9, .1), frieze=e(.5, .3, "parapet"), split=dict(ground=1.25, frieze=.17),
    bay=e(3.3, .4), window=[e(1.9, .4), e(1.45, .1)], glass_share=.30, recess=e(.10, .03), end_pier=e(.4, .2), plinth=e(.70, .3),
    cornice=dict(kinds=[[NONE, .7], [SLAB, .3]], height=e(.18, .05), out=e(.15, .1)), quoins=[[0, 1]], parapet=[[2, 1]],
    balcony=dict(houses=dict(main=.5, side=.8, outer=.8), axes=dict(mean=.4, sd=.15), floors={"1": 1, "2": 1, "3": 1, "4": 1, "5": 1, "6": 1}, place={"ends": .4, "all": .3, "middle axis": .3}, pieces=[["bal_steel60", .6], ["bal_concrete", .25], ["pan_loggia_glazed", .15]]),
    ground_floor=dict(shops=dict(main=.8, side=.3, outer=.1), shop_pieces=[["shop_wide", .9], ["shop_shutter", .1]], window_pieces=[["s60_two", .6], ["grd_modern", .4]], gate_pieces=[["gate_panel", .6], ["gate_modern", .4]], gate_place={"middle": .5, "end": .5}),
    yard=dict(gallery=.1, pieces=[["s60_two", 1]]), dirt=e(.35, .2),
    colours=dict(wall=dict(G=4, U=3, W=3, B=2, O=2, Y=2, C=1, N=1, P=1), trim={"as the wall": .5, "white": .3, "panel_parapet": .2}, frame=dict(white=.60, brown=.20, oak=.10, alu=.10), base={"darker, stone grey": .7, "as the wall": .3}),
    types=[t("three-part windows", (25, 40, 45), [1958, 1985], "Etele út, Kelenföld, Óbuda, gaps in the inner districts", "plaster_rough", ((0, 1),), ((0, 1),), main="s60_three", upper="s60_three", top="s60_three"),
           t("two-leaf windows", (25, 45, 50), [1957, 1985], "Bimbó út, Németvölgyi út, side streets", "plaster_rough", ((0, 1),), ((0, 1),), main="s60_two", upper="s60_two", top="s60_two"),
           *OFFICES_1957])
STYLE["panel"] = dict(
    title="Prefabricated housing estate", years=[1965, 1990], levels=dict(main=[10, 11], side=[10, 11], outer=[5, 11]),
    ground=e(2.8, .2, "entrance level, flats or stores"), main_storey=m(2.75, .05, 1, "design height 2.80"), storey=m(2.75, .05, 1, "design height 2.80"), top_storey=e(2.8, .05), frieze=e(.9, .1, "parapet"), split=dict(ground=1.0, frieze=.32),
    bay=m(3.03, .10, 1, "3.0 and 3.6 in turn, 2.4 for kitchens"), window=[m(1.68, .1, 1), m(1.29, .05, 1)], glass_share=.27, recess=e(.08, .02, "0.16 after insulation"), end_pier=e(.1, .05), plinth=e(.90, .2),
    cornice=dict(kinds=[[NONE, 1]], height=e(0, 0), out=e(0, 0)), quoins=[[0, 1]], parapet=[[4, 1]],
    balcony=dict(houses=dict(main=1, side=1, outer=1), axes=dict(mean=.35, sd=.10), floors={"all": 1}, place={"in pairs, every third and fourth axis": 1}, pieces=[["pan_loggia", .62], ["pan_loggia_glazed", .38]]),
    ground_floor=dict(shops=dict(main=.35, side=.10, outer=.05), shop_pieces=[["shop_wide", .8], ["shop_shutter", .2]], window_pieces=[["pan_two", .5], ["pan_blank", .5]], gate_pieces=[["gate_panel", 1]], gate_place={"every 18 m": 1}),
    yard=dict(gallery=0, pieces=[["pan_two", 1]]), dirt=e(.40, .25),
    colours=dict(wall=dict(PANEL=1), trim={"panel_parapet": 1}, frame=dict(white=.70, brown=.20, oak=.05, alu=.05), base={"darker, stone grey": 1}),
    types=[t("two-part windows", (45, 45, 45), [1965, 1990], "Óbuda, Kelenföld, Gazdagrét, Őrmező, Újpalota", "concrete_washed", ((0, 1),), ((0, 1),), main="pan_two", upper="pan_two", top="pan_two"),
           t("three-part windows", (40, 40, 40), [1965, 1990], "Békásmegyer, Füredi utca, Havanna", "concrete_washed", ((0, 1),), ((0, 1),), main="pan_three", upper="pan_three", top="pan_three"),
           t("kitchen side", (15, 15, 15), [1965, 1990], "rear fronts", "concrete_washed", ((0, 1),), ((0, 1),), main="pan_small", upper="pan_small", top="pan_small", balcony=[])],
    note="45 % of the blocks are insulated and painted (smooth render, no joints), 55 % still show the panels.")
STYLE["new_res"] = dict(
    title="Flats after 1990", years=[1990, 2026], levels=dict(main=[7, 9], side=[5, 7], outer=[3, 5]),
    ground=e(3.8, .4), main_storey=e(2.95, .1), storey=e(2.95, .1), top_storey=e(3.0, .1, "set back by 2 m on every second house"), frieze=e(.5, .2, "parapet"), split=dict(ground=1.29, frieze=.17), bay=e(3.4, .5), window=[e(1.6, .4), e(1.6, .4)], glass_share=.35, recess=e(.15, .03),
    end_pier=e(.5, .3), plinth=e(.40, .2), cornice=dict(kinds=[[NONE, .85], [SLAB, .15]], height=e(.12, .05), out=e(.08, .05)), quoins=[[0, 1]], parapet=[[2, 1]],
    balcony=dict(houses=dict(main=.95, side=.95, outer=.9), axes=dict(mean=.5, sd=.2), floors={"all": 1}, place={"all": .5, "ends": .5}, pieces=[["new_loggia", .5], ["bal_glass", .5]]),
    ground_floor=dict(shops=dict(main=.8, side=.4, outer=.1), shop_pieces=[["shop_wide", 1]], window_pieces=[["new_two", .6], ["grd_garage", .4]], gate_pieces=[["door_office", .6], ["door_house", .4]], gate_place={"middle": .5, "end": .5}),
    yard=dict(gallery=.2, pieces=[["new_two", 1]]), dirt=e(.08, .06),
    colours=dict(wall=dict(W=10, G=4, C=3, K=3, O=2, B=2), trim={"as the wall": .5, "white": .5}, frame=dict(anthracite=.45, white=.30, brown=.20, alu=.05), base={"darker, stone grey": .8, "as the wall": .2}),
    types=[t("plain windows", (35, 45, 60), [1990, 2026], "Angyalföld, Ferencváros, Józsefváros", "plaster_smooth", ((0, 1),), ((0, 1),), main="new_two", upper="new_two", top="new_two"),
           t("coloured panels", (35, 35, 25), [2003, 2026], "Váci út, Balázs Béla utca, Corvin sétány", "plaster_smooth", ((0, 1),), ((0, 1),), main="new_colour", upper="new_colour", top="new_french"),
           t("tall windows", (30, 20, 15), [2008, 2026], "Corvin sétány, Kopaszi-gát, inner districts", "plaster_smooth", ((0, 1),), ((0, 1),), main="new_french", upper="new_french", top="new_french")])
STYLE["new_office"] = dict(
    title="Offices, hotels and public buildings after 1990", years=[1990, 2026], levels=dict(main=[7, 9], side=[5, 7], outer=[3, 5]),
    ground=e(4.5, .5), main_storey=e(3.5, .2), storey=e(3.5, .2), top_storey=e(3.6, .3), frieze=e(1.0, .5, "parapet and screens before the machines"), split=dict(ground=1.29, frieze=.29), bay=e(3.0, .4, "module 1.35 or 1.5"), window=[e(2.6, .6), e(2.4, .6)], glass_share=.62,
    recess=e(.12, .1), end_pier=e(.2, .1), plinth=e(.20, .1), cornice=dict(kinds=[[NONE, .9], [SLAB, .1]], height=e(.15, .05), out=e(.1, .05)), quoins=[[0, 1]], parapet=[[2, 1]],
    balcony=dict(houses=dict(main=.1, side=.1, outer=.1), axes=dict(mean=.2, sd=.1), floors={"top": 1}, place={"all": 1}, pieces=[["bal_glass", 1]]),
    ground_floor=dict(shops=dict(main=.6, side=.3, outer=.1), shop_pieces=[["shop_wide", 1]], window_pieces=[["off_curtain", 1]], gate_pieces=[["door_office", 1]], gate_place={"middle": .7, "end": .3}),
    yard=dict(gallery=0, pieces=[["off_punched", 1]]), dirt=e(.05, .05),
    colours=dict(wall=dict(G=8, B=5, W=4, K=2, C=2, D=2), trim={"as the wall": .6, "white": .4}, frame=dict(alu=.40, anthracite=.40, white=.10, blue=.10), base={"darker, stone grey": .6, "as the wall": .4}, glass=[["#4d5d66", .5], ["#566a5f", .25], ["#3b4349", .25]]),
    types=[t("curtain wall", (45, 35, 30), [1995, 2026], "Váci út, Hungária körút, Millennium quarter", "metal_painted", ((0, 1),), ((0, 1),), main="off_curtain", upper="off_curtain", top="off_curtain"),
           t("grid of stone or render", (35, 45, 40), [1990, 2026], "inner districts, Váci út", "limestone_ashlar", ((0, 1),), ((0, 1),), main="off_punched", upper="off_punched", top="off_punched"),
           t("window bands", (20, 20, 30), [1990, 2010], "Váci út 191, Budaörsi út", "plaster_smooth", ((0, 1),), ((0, 1),), main="s60_ribbon", upper="s60_ribbon", top="s60_ribbon", balcony=[])])
STYLE["villa"] = dict(
    title="Old detached villa", years=[1870, 1945], levels=dict(main=[2, 3], side=[2, 3], outer=[2, 2]),
    ground=e(4.0, .5, "raised floor on a basement of 1 to 2 m"), main_storey=m(3.64, .53, 5), storey=m(3.64, .53, 5), storey_by_levels={"3": 3.0}, top_storey=e(3.4, .3), frieze=e(.3, .2), split=dict(ground=1.10, frieze=.08), bay=e(3.2, .5), window=[m(1.35, .27, 7), m(1.99, .43, 7)], glass_share=.17, recess=e(.13, .03),
    end_pier=e(.9, .4), plinth=e(1.0, .4, "rubble or rusticated stone"), cornice=dict(kinds=[[SIMPLE, .40], [EAVES, .40], [CLASSIC, .20]], height=e(.45, .15), out=e(.6, .2)), quoins=[[0, .7], [1, .2], [2, .1]], parapet=[[0, .92], [1, .08]],
    balcony=dict(houses=dict(main=.7, side=.7, outer=.5), axes=dict(mean=.3, sd=.1), floors={"1": 1}, place={"middle axis": .7, "ends": .3}, pieces=[["bal_iron", .4], ["bal_concrete", .4], ["bal_baluster", .2]]),
    ground_floor=dict(shops=dict(main=.02, side=.01, outer=0), shop_pieces=[["shop_wood", 1]], window_pieces=[], windows_as_above=True, gate_pieces=[["door_house", 1]], gate_place={"middle": .5, "end": .5}),
    yard=dict(gallery=0, pieces=[["vil_shutter", .5], ["vil_wide", .5]]), dirt=e(.25, .2),
    colours=dict(wall=dict(W=17, Y=4, G=3, C=3, B=2, O=1), trim={"white": .6, "as the wall": .4}, frame=dict(white=.60, brown=.25, green=.10, grey=.05), base={"darker, stone grey": .8, "as the wall": .2}),
    types=[t("stucco", (60, 35, 15), [1870, 1914], "City Park: Benczúr utca, Városligeti fasor, Andrássy út 90-130; Rózsadomb", "plaster_smooth", ((0, .6), (1, .4)), ((FIRST, .7), (0, .3)), CLASSIC, main="vil_ornate", upper="vil_ornate", top="vil_ornate"),
           t("shutters", (20, 35, 50), [1890, 1940], "Svábhegy, Zugliget, Zugló, Hűvösvölgy", "plaster_rough", ((0, 1),), ((0, .7), (FIRST, .3)), EAVES, main="vil_shutter", upper="vil_shutter", top="vil_shutter"),
           t("1930s", (20, 30, 35), [1925, 1945], "Rózsadomb, Pasarét, Sashegy", "plaster_smooth", ((0, 1),), ((0, 1),), SLAB, main="vil_wide", upper="vil_wide", top="vil_wide", balcony=[["bal_concrete", 1]])])
STYLE["house"] = dict(
    title="Detached family house", years=[1850, 2026], levels=dict(main=[1, 2], side=[1, 2], outer=[1, 2]),
    ground=e(3.1, .3, "0.3 to 0.8 above the ground"), main_storey=e(2.9, .1), storey=e(2.9, .1), top_storey=e(2.9, .1), frieze=e(.2, .1), split=dict(ground=1.07, frieze=.07), bay=e(3.7, .5), window=[e(1.6, .4), e(1.4, .15)], glass_share=.13, recess=e(.12, .04), end_pier=e(1.0, .4), plinth=e(.50, .2),
    cornice=dict(kinds=[[EAVES, .85], [SLAB, .15]], height=e(.22, .05), out=e(.45, .15)), quoins=[[0, 1]], parapet=[[0, 1]],
    balcony=dict(houses=dict(main=.4, side=.4, outer=.3), axes=dict(mean=.4, sd=.1), floors={"1": 1}, place={"middle axis": .5, "ends": .5}, pieces=[["bal_concrete", .5], ["bal_steel60", .3], ["bal_iron", .2]]),
    ground_floor=dict(shops=dict(main=.03, side=.02, outer=.02), shop_pieces=[["shop_wide", 1]], window_pieces=[], windows_as_above=True, gate_pieces=[["door_house", .75], ["grd_garage", .25]], gate_place={"middle": .5, "end": .5}),
    yard=dict(gallery=0, pieces=[["hou_three", 1]]), dirt=e(.25, .2),
    colours=dict(wall=dict(W=8, C=8, B=7, Y=6, G=5, O=3, P=2, N=2, T=2), trim={"white": .4, "as the wall": .6}, frame=dict(white=.55, brown=.30, oak=.15), base={"darker, stone grey": .8, "as the wall": .2}),
    types=[t("cube and gable houses", (60, 60, 60), [1955, 1995], "Rákospalota, Csillaghegy, Pestszentlőrinc, Zugló, Kelenvölgy", "plaster_rough", ((0, 1),), ((0, 1),), main="hou_three", upper="hou_three", top="hou_three"),
           t("old low houses", (25, 25, 25), [1850, 1945], "Óbuda, Békásmegyer, Pesthidegkút, Budafok, Rákosfalva", "plaster_rough", ((0, 1),), ((0, 1),), main="hou_old", upper="hou_old", top="hou_old"),
           t("new houses", (15, 15, 15), [1995, 2026], "hills of Buda, outer districts", "plaster_smooth", ((0, 1),), ((0, 1),), main="new_two", upper="new_two", top="new_two")])
STYLE["industrial_brick"] = dict(
    title="Brick factory, mill, engine shed, barracks", years=[1870, 1940], levels=dict(main=[1, 4], side=[1, 4], outer=[1, 3]),
    ground=e(5.2, .8), main_storey=e(4.6, .6), storey=e(4.4, .5), top_storey=e(4.4, .5), frieze=e(.7, .3), split=dict(ground=1.15, frieze=.16), bay=e(3.6, .5), window=[e(1.9, .3), e(3.0, .5)], glass_share=.26, recess=e(.22, .05), end_pier=e(1.2, .4), plinth=e(.60, .2),
    cornice=dict(kinds=[[SIMPLE, 1]], height=e(.55, .15), out=e(.25, .1), brackets=dict(share=.8, pitch=.40, width=.13, height=.30)), quoins=[[0, .5], [2, .5]], parapet=[[0, .8], [2, .2]],
    balcony=dict(houses=dict(main=0, side=0, outer=0), axes=dict(mean=0, sd=0), floors={}, place={}, pieces=[]),
    ground_floor=dict(shops=dict(main=.1, side=.05, outer=0), shop_pieces=[["shop_arch", 1]], window_pieces=[["ind_arch", 1]], gate_pieces=[["ind_door", .7], ["gate_arch", .3]], gate_place={"middle": .5, "end": .5}),
    yard=dict(gallery=0, pieces=[["ind_arch", 1]]), dirt=e(.55, .2),
    colours=dict(wall=dict(K=14, L=8, R=2, O=2), trim={"brick of the other colour": .5, "as the wall": .3, "lighter than the wall": .2}, frame=dict(grey=.35, green=.25, anthracite=.20, white=.20), base={"as the wall": .8, "darker, stone grey": .2}),
    types=[t("arched steel windows", (100, 100, 100), [1870, 1940], "Kőbánya, Ferencváros mills, Angyalföld, Óbuda gasworks, Eiffel Hall", "brick_old", ((0, 1),), ((EVERY, .5), (0, .5)), main="ind_arch", upper="ind_arch", top="ind_arch")])
STYLE["industrial_shed"] = dict(
    one_field=True, title="Factory hall and warehouse", years=[1950, 2026], levels=dict(main=[1, 2], side=[1, 2], outer=[1, 2]), ground=e(6.5, 1.5), main_storey=e(3.8, .4), storey=e(3.8, .4), top_storey=e(3.8, .4), frieze=e(.5, .2), split=dict(ground=1.6, frieze=.1), bay=e(5.0, .7), window=[e(4.4, .5), e(1.3, .3)],
    glass_share=.14, recess=e(.10, .03), end_pier=e(.5, .3), plinth=e(.40, .2), cornice=dict(kinds=[[NONE, 1]], height=e(0, 0), out=e(0, 0)), quoins=[[0, 1]], parapet=[[0, .5], [2, .5]],
    balcony=dict(houses=dict(main=0, side=0, outer=0), axes=dict(mean=0, sd=0), floors={}, place={}, pieces=[]),
    ground_floor=dict(shops=dict(main=0, side=0, outer=0), shop_pieces=[], window_pieces=[["ind_ribbon", .55], ["box_clad", .45]], gate_pieces=[["ind_door", 1]], gate_place={"every 15 m": 1}), yard=dict(gallery=0, pieces=[["ind_ribbon", 1]]), dirt=e(.35, .2),
    colours=dict(wall=dict(G=8, W=7, U=2, B=3, D=2, L=1), trim={"as the wall": 1}, frame=dict(grey=.5, alu=.3, blue=.2), base={"darker, stone grey": 1}),
    types=[t("concrete or masonry hall", (50, 50, 50), [1950, 1990], "Kőbánya, Kelenföld, Angyalföld, Csepel", "concrete_panels", ((0, 1),), ((0, 1),), main="ind_ribbon", upper="ind_ribbon", top="ind_ribbon"),
           t("sheet hall", (50, 50, 50), [1980, 2026], "Szerémi út, Budaörsi út, Kőbánya", "metal_corrugated", ((0, 1),), ((0, 1),), main="box_clad", upper="box_clad", top="box_clad")])
STYLE["shed"] = dict(
    title="Garage, hut, transformer house", years=[1920, 2026], levels=dict(main=[1, 1], side=[1, 1], outer=[1, 1]), ground=e(2.6, .3), main_storey=e(2.6, .2), storey=e(2.6, .2), top_storey=e(2.6, .2), frieze=e(.2, .1), split=dict(ground=1.0, frieze=.1), bay=e(3.0, .2), window=[e(.7, .2), e(.8, .2)], glass_share=.03,
    recess=e(.10, .03), end_pier=e(.3, .1), plinth=e(.10, .05), cornice=dict(kinds=[[SLAB, 1]], height=e(.15, .03), out=e(.15, .05)), quoins=[[0, 1]], parapet=[[0, 1]], balcony=dict(houses=dict(main=0, side=0, outer=0), axes=dict(mean=0, sd=0), floors={}, place={}, pieces=[]),
    ground_floor=dict(shops=dict(main=0, side=0, outer=0), shop_pieces=[], window_pieces=[["grd_garage", .6], ["blank", .4]], gate_pieces=[["grd_garage", 1]], gate_place={"every axis": 1}), yard=dict(gallery=0, pieces=[["blank", 1]]), dirt=e(.45, .25),
    colours=dict(wall=dict(G=6, W=3, B=4, C=2, D=3), trim={"as the wall": 1}, frame=dict(brown=.4, green=.3, grey=.3), base={"as the wall": 1}), types=[t("row of doors", (100, 100, 100), [1920, 2026], "housing estates, yards", "plaster_dirty", ((0, 1),), ((0, 1),), main="grd_garage", upper="blank", top="blank")])
STYLE["church"] = dict(
    one_field=True, title="Church and chapel", years=[1700, 2026], levels=dict(main=[1, 1], side=[1, 1], outer=[1, 1]), ground=e(12, 3, "one tall storey; the wall is as high as the building, use pieces stretched in height or repeated"), main_storey=e(8, 2), storey=e(8, 2), top_storey=e(8, 2), frieze=e(1.0, .3), split=dict(ground=1.0, frieze=.1), bay=e(4.8, .6),
    window=[e(1.5, .3), e(5.2, 1.0)], glass_share=.14, recess=e(.38, .08), end_pier=e(1.5, .5), plinth=e(.90, .3), cornice=dict(kinds=[[CLASSIC, .55], [SIMPLE, .45]], height=e(.90, .25), out=e(.7, .2)), quoins=[[0, .5], [2, .5]], parapet=[[0, 1]],
    balcony=dict(houses=dict(main=0, side=0, outer=0), axes=dict(mean=0, sd=0), floors={}, place={}, pieces=[]), ground_floor=dict(shops=dict(main=0, side=0, outer=0), shop_pieces=[], window_pieces=[["chu_arch", .55], ["chu_lancet", .45]], gate_pieces=[["gate_arch", 1]], gate_place={"middle of the west front": 1}),
    yard=dict(gallery=0, pieces=[["chu_arch", 1]]), dirt=e(.30, .2), colours=dict(wall=dict(Y=7, W=6, C=4, K=4, G=3, B=2, P=1), trim={"white": .6, "stone grey": .4}, frame=dict(grey=.6, brown=.4), base={"darker, stone grey": 1}),
    types=[t("Baroque and neoclassical", (55, 55, 50), [1700, 1870], "Víziváros, Krisztinaváros, Óbuda, Belváros", "plaster_smooth", ((0, 1),), ((0, 1),), CLASSIC, main="chu_arch", upper="chu_arch", top="chu_arch"),
           t("neo-Gothic and Romanesque", (45, 45, 50), [1880, 1940], "Szilágyi Dezső tér, Rózsadomb, Kőbánya", "brick_red", ((0, 1),), ((0, 1),), SIMPLE, main="chu_lancet", upper="chu_lancet", top="chu_lancet")])
STYLE["palace"] = dict(
    title="Historic public building and town palace", years=[1800, 1930], levels=dict(main=[3, 4], side=[3, 4], outer=[2, 3]), ground=e(5.8, .7), main_storey=e(5.4, .6), storey=e(5.0, .6), top_storey=e(4.6, .5), frieze=e(.9, .4), split=dict(ground=1.16, frieze=.18), bay=e(3.7, .5), window=[e(1.35, .2), e(2.7, .4)], glass_share=.20,
    recess=e(.22, .06), end_pier=e(1.6, .5), plinth=e(1.10, .3, "stone"), cornice=dict(kinds=[[CLASSIC, 1]], height=e(1.05, .25), out=e(1.0, .25), brackets=dict(share=.8, pitch=.9, width=.28, height=.5)), quoins=[[0, .4], [1, .4], [2, .2]], parapet=[[1, .5], [0, .5]],
    balcony=dict(houses=dict(main=.8, side=.7, outer=.5), axes=dict(mean=.18, sd=.08), floors={"1": 1}, place={"middle axis": .9, "middle and ends": .1}, pieces=[["bal_baluster", 1]]),
    ground_floor=dict(shops=dict(main=.15, side=.05, outer=0), shop_pieces=[["shop_arch", 1]], window_pieces=[["grd_arch", .75], ["grd_rect", .25]], gate_pieces=[["gate_arch", 1]], gate_place={"middle": 1}), yard=dict(gallery=.1, pieces=[["ecl_frame", 1]]), dirt=e(.35, .25),
    colours=dict(wall=dict(B=10, C=5, G=6, Y=4, W=3, K=2, T=1, P=1, O=1), trim={"as the wall": .6, "lighter than the wall": .4}, frame=dict(brown=.55, white=.25, green=.10, oxblood=.10), base={"darker, stone grey": .7, "as the wall": .3}),
    types=[t("giant order", (45, 40, 40), [1850, 1930], "ministries, banks, museums, theatres", "limestone_ashlar", ((3, .5), (2, .5)), ((FIRST | LAST, 1),), main="pal_order", upper="pal_order", top="ecl_frame"),
           t("pediments", (40, 40, 40), [1860, 1910], "Pollack Mihály tér, Andrássy út, Lipótváros", "plaster_smooth", ((3, .3), (2, .7)), ((EVERY, 1),), main="pal_pediment", upper="ecl_hood", top="ecl_frame"),
           t("round arches", (15, 20, 20), [1870, 1900], "Andrássy út, Bajcsy-Zsilinszky út", "limestone_ashlar", ((4, 1),), ((EVERY, 1),), main="ecl_arch_ring", upper="ecl_arch_ring", top="ecl_frame")])
STYLE["box"] = dict(
    one_field=True, title="Supermarket, shopping centre, hall", years=[1960, 2026], levels=dict(main=[1, 3], side=[1, 2], outer=[1, 2]), ground=e(6.0, 1.0), main_storey=e(4.5, .5), storey=e(4.5, .5), top_storey=e(4.5, .5), frieze=e(.8, .3), split=dict(ground=1.3, frieze=.15), bay=e(6.0, .5), window=[e(5.0, .5), e(2.8, .4)], glass_share=.20, recess=e(.15, .1), end_pier=e(.3, .2),
    plinth=e(.40, .1), cornice=dict(kinds=[[NONE, 1]], height=e(0, 0), out=e(0, 0)), quoins=[[0, 1]], parapet=[[2, 1]], balcony=dict(houses=dict(main=0, side=0, outer=0), axes=dict(mean=0, sd=0), floors={}, place={}, pieces=[]),
    ground_floor=dict(shops=dict(main=1, side=1, outer=1), shop_pieces=[["box_entrance", .35], ["box_clad", .65]], window_pieces=[["box_clad", 1]], gate_pieces=[["box_entrance", 1]], gate_place={"end": .6, "middle": .4}), yard=dict(gallery=0, pieces=[["box_clad", 1]]), dirt=e(.12, .1),
    colours=dict(wall=dict(G=9, W=7, B=4, D=3, R=2, O=1), trim={"as the wall": 1}, frame=dict(alu=.5, anthracite=.4, white=.1), base={"darker, stone grey": .5, "as the wall": .5}), types=[t("clad box", (100, 100, 100), [1960, 2026], "along Budaörsi út, Hungária körút, on every housing estate", "metal_painted", ((0, 1),), ((0, 1),), main="box_clad", upper="box_clad", top="box_clad")])
STYLE["glasshouse"] = dict(
    one_field=True, title="Glasshouse", years=[1870, 2026], levels=dict(main=[1, 1], side=[1, 1], outer=[1, 1]), ground=e(4.4, 1.0), main_storey=e(4, 1), storey=e(4, 1), top_storey=e(4, 1), frieze=e(0, 0), split=dict(ground=1.0, frieze=0), bay=e(2.4, .3), window=[e(2.3, .1), e(3.8, .8)], glass_share=.80, recess=e(0, 0), end_pier=e(.05, 0), plinth=e(.60, .1),
    cornice=dict(kinds=[[SIMPLE, .5], [NONE, .5]], height=e(.2, .05), out=e(.12, .04)), quoins=[[0, 1]], parapet=[[0, 1]], balcony=dict(houses=dict(main=0, side=0, outer=0), axes=dict(mean=0, sd=0), floors={}, place={}, pieces=[]),
    ground_floor=dict(shops=dict(main=0, side=0, outer=0), shop_pieces=[], window_pieces=[["gla_bay", 1]], gate_pieces=[["door_house", 1]], gate_place={"end": 1}), yard=dict(gallery=0, pieces=[["gla_bay", 1]]), dirt=e(.25, .1),
    colours=dict(wall=dict(W=1), trim={"white": 1}, frame=dict(white=.8, green=.2), base={"darker, stone grey": 1}), types=[t("iron and glass", (100, 100, 100), [1870, 2026], "Botanical Garden, Zoo", "metal_painted", ((0, 1),), ((0, 1),), main="gla_bay", upper="gla_bay", top="gla_bay")])


def eave(style, levels):
    """Eave height that the mean values give for a number of storeys (without shops where that is known)."""
    s = STYLE[style]
    storey = s.get("storey_by_levels", {}).get(str(levels), s["storey"]["mean"])          # fitted to the laser heights, not measured on fronts
    return s.get("ground_without_shops", s["ground"]["mean"]) + (levels - 1) * storey + max(0, s["frieze"]["mean"]) + s["cornice"]["height"]["mean"]
