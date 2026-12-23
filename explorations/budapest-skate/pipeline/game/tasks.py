"""The 39 tasks and the last run, written with the small words of author.py.

    python game/tasks.py                 list with length and times
    python game/tasks.py --draw v1 i2    pictures of these tasks on the map (needs a directory: --out)

Points are (e, n) in metres on the plane of the game; they were read from OpenStreetMap (names in the comments).
Facts: docs/sources/game.md says for each task where they come from.
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import routes as R
from author import at, collect, cut, enemy, find, free, go, on, paint, race, ride, slide, spot, tricks

TASKS = {}


def task(id, district, title, place, fact, start, steps, par=None, arrive=None):
    """start: (line, metres) or (e, n, toward).  par: seconds for a good run; None: worked out from the ways of the steps."""
    if id in TASKS:
        raise ValueError(id)
    s = on(*start) if len(start) == 2 else spot(start[0], start[1], toward=start[2])
    TASKS[id] = {"id": id, "district": district, "title": title, "place": place, "fact": fact, "start": s, "par": par, "steps": steps}
    if arrive is not None:
        TASKS[id]["arrive"] = arrive


# ---- V. Belváros-Lipótváros --------------------------------------------------------------------------------------------
def v():
    walk = R.tidy([(755, -535), (744, -513), (730, -484), (663, -351), (640, -297), (622, -255), (608, -221), (575, -136), (541, -44), (535, -27), (529, -7), (529, 29), (527, 62), (524, 80), (508, 136), (504, 154)])
    begin = 24.5                                                       # metres from the first point: the start of the game
    rail = [(702, -441), (656, -347), (628, -283), (610, -240)]        # the railing towards the tram, along the promenade
    rail = [(e + 4.6, n + 2.0) for e, n in [(702, -463), (656, -366), (628, -302), (610, -258)]]
    task("v1", "V", "The Korzó", "Dunakorzó", "The grand hotels of this promenade once shared it with nine cafés, and all of them looked at the river.", (walk, begin), [
        go("Hold {move} and roll along the river. What Pamacs touches gets its colour back.", cut(walk, begin, begin + 48), gates=[48], r=7),
        tricks("Jump with {jump}. The landing makes a splash of colour.", *at(walk, begin + 85)[0], 60, jumps=1),
        slide("Jump at the railing beside the tram and hold {grind}: slide 12 metres.", [rail], 12),
        tricks("Two different tricks in one go: jump, then {trick} or {grab}.", *at(walk, begin + 330)[0], 130, moves=2),
        go("On along the river, to the lions of the Chain Bridge.", cut(walk, begin + 260, R.length(walk)), every=90, r=8),
    ], par=75)

    tram = R.rails(555642, (519, -2), (1230, -1190))
    way = R.tidy([(529, 20), (529, -7), (535, -27), (541, -44), (575, -136), (608, -221), (622, -255), (640, -297), (663, -351), (730, -484), (755, -535)] + list(R.route([(757, -540), (885, -790), (1235, -1180)])))
    task("v2", "V", "Tram 2", "Eötvös tér to Fővám tér", "In 2012 National Geographic put this line among the ten finest tram rides of the world.", (way, 0), [
        race("Race the yellow tram to Fővám tér. It has to stop. You do not.", tram, way, "The tram", "tram", stops=[(270, 9), (880, 9)], wait=3),
    ])

    vaci = R.tidy([(1290, -1105), (1250, -1040), (1160, -910), (1100, -820), (1050, -730), (1020, -650), (990, -595), (970, -550), (950, -490), (930, -420), (900, -350), (860, -280), (800, -205)])
    vaci = R.route([(1290, -1105), (1160, -910), (1050, -730), (970, -550), (930, -420), (860, -280), (805, -205)])
    n = R.length(vaci)
    task("v3", "V", "Váci utca", "Fővám tér to Vörösmarty tér", "Two gates of the old town wall stood at the ends of this street. Their plans are laid out in the paving.", (vaci, 12), [
        collect("Ten blots of paint fell into Váci utca. Bring eight to Vörösmarty tér.", [at(vaci, n * (k + 0.6) / 10.4)[0] for k in range(10)], need=8, path=vaci),
        tricks("The whole square is watching: 500 points in one combo.", 806, -196, 42, points=500),
    ])


# ---- I. Budavár --------------------------------------------------------------------------------------------------------
def i():
    walk = R.tidy([(-364, 103), (-453, 147), (-496, 190), (-562, 261), (-605, 300), (-644, 331), (-712, 392), (-805, 482), (-859, 540), (-976, 699)])
    n = R.length(walk)
    task("i1", "I", "The western wall", "Tóth Árpád sétány", "In 2006 and 2009 the outer row of trees was changed to Japanese cherries. Since then people come in spring for the trees, not for the view.", (walk, 0), [
        go("Skate along the western wall of the castle hill.", cut(walk, 0, 330), every=80),
        slide("Slide 30 metres on the parapet, in as many goes as you like.", [[(-476, 153), (-587, 278), (-617, 300), (-676, 343)], [(-703, 366), (-827, 482), (-846, 493), (-906, 595), (-985, 693)]], 30, edge="ledge", up=1.0),
        go("On to the end of the wall. The hills are yours.", cut(walk, 440, n), every=90),
    ])

    town = R.route([(-740, 764), (-690, 690), (-566, 556), (-520, 518), (-457, 480), (-411, 458), (-426, 425)])
    task("i2", "I", "Seven towers", "Halászbástya", "The seven stone towers stand for the seven chieftains who led the Hungarians here. The bastion never saw a battle: it was built from 1899 for the view.", (-722, 757, (-690, 690)), [
        collect("Seven towers, seven chieftains, seven blots of paint. Gather them in the old streets.", [(-690, 690), (-628, 622), (-572, 558), (-520, 518), (-452, 500), (-418, 476), (-408, 440)], path=town),
        tricks("A greeting to the river: four different moves in one combo.", -430, 505, 60, moves=4),
    ])

    rail = [(-122, -28), (-31, -1)]
    way = R.route([(-150, -50), (-249, 111), (-243, 166), (0, 40)])
    task("i3", "I", "Faster than the Sikló", "Szent György tér to Clark Ádám tér", "The Sikló opened in 1870, the second of its kind in Europe. It climbs 50 metres and takes two minutes for it.", (way, 0), [
        race("Be down at the Chain Bridge before the Sikló. Any way is allowed, also stairs.", rail, way, "The Sikló", "funicular", wait=4),
    ])


# ---- II. ---------------------------------------------------------------------------------------------------------------
def ii():
    hill = R.route([(-1240, 2560), (-858, 2472), (-597, 2379), (-90, 1870)])
    task("ii1", "II", "Down the hill of roses", "Vérhalom tér to Margit híd", "Gül Baba, the father of roses, a dervish, died here in 1541. They say the hill has its flowers and its name from him.", (hill, 0), [
        go("Down Rózsadomb to Margit híd, before the time is up. Whoever does not brake is right.", hill, every=130, clock=True, r=8),
    ])

    park = R.route([(-868, 1353), (-1066, 1376), (-1190, 1466), (-1221, 1489)])
    task("ii2", "II", "The current of Ganz", "Millenáris park", "The Ganz works stood here. In 1885 their engineers Déri, Bláthy and Zipernowsky built the first transformer.", (park, 0), [
        go("Through the park to the old factory halls.", park, every=90),
        tricks("The machines stand still, so somebody has to make sparks: three clean landings.", -1180, 1490, 55, tidy=3),
        tricks("Now with full voltage: 700 points in one combo.", -1180, 1490, 70, points=700),
    ])

    street = R.route([(-4093, 3335), (-3973, 3151)])
    task("ii3", "II", "Sunflower street", "Napraforgó utca", "Twenty-two houses by eighteen architects, built in 1931 to show how a modern family could live.", (street, 2), [
        paint("The builders' street has gone white. Give Napraforgó utca its colour back, from end to end.", street, 8),
    ])


# ---- III. Óbuda-Békásmegyer --------------------------------------------------------------------------------------------
def iii():
    slalom = R.tidy([(566, 7140), (569, 7155), (584, 7182), (574, 7200), (590, 7231), (594, 7232), (610, 7268), (603, 7270), (609, 7304), (617, 7304), (629, 7357), (618, 7358), (632, 7392), (640, 7393)])
    task("iii1", "III", "Between the pillars", "Szentendrei út", "This aqueduct brought spring water five kilometres to the Roman camp, in clay pipes on top of its arches.", (572, 7120, (574, 7160)), [
        go("Slalom through the pillars of the aqueduct: right, left, right.", slalom, gates=[20, 40, 60], strict=True, r=4),
    ])

    task("iii2", "III", "The courtyard of the Zichys", "Fő tér, Óbuda", "Count Zichy's mansion was finished in 1757. Now two museums, a theatre and a beer garden share it.", (330, 4842, (370, 4842)), [
        find("Somewhere behind this square is a courtyard with a mansion. Find it.", 457, 4742, (400, 4830, 120), r=8),
        tricks("The count is not at home. Three different moves in one combo.", 457, 4742, 45, moves=3),
    ])

    front = R.route([(-160, 4640), (-235, 5005)])
    task("iii3", "III", "The house as long as a village", "Faluház", "Faluház means village house: 315 metres, 15 staircases, 886 flats, some three thousand people.", (front, 10), [
        enemy("The Meszelő wants the whole house white. Paint it full of colour until it turns.", front),
    ])


# ---- VI. Terézváros ----------------------------------------------------------------------------------------------------
def vi():
    show = R.route([(1455, 694), (1525, 617)])
    task("vi1", "VI", "A show in three acts", "Nagymező utca", "So many theatres stand here that people call the street the Broadway of Pest.", (1461, 689, (1523, 619)), [
        tricks("Act one: two clean landings.", 1492, 654, 42, tidy=2),
        tricks("Act two: four different moves in one combo.", 1492, 654, 42, moves=4),
        tricks("Act three: 900 points in one combo. Then bow.", 1492, 654, 42, points=900),
    ])

    m1 = R.rails(1771521, (1401, 481), (2747, 1809))
    way = R.route([(1412, 480), (1701, 776), (1961, 1032), (2186, 1256), (2426, 1493), (2735, 1800)])
    task("vi2", "VI", "The small underground", "Opera to Hősök tere", "It opened in 1896, the first electric underground on the continent. The city wanted no rails on its finest avenue.", (way, 0), [
        race("For once the small underground runs above ground. Be first at Hősök tere.", m1, way, "The small underground", "metro", stops=[(420, 8), (790, 8), (1100, 8), (1440, 8)], wait=3),
    ])

    c, r = np.array([2246, 1310]), 52
    ring = lambda a0, a1, k: [(c[0] + r * np.sin(a), c[1] + r * np.cos(a)) for a in np.radians(np.linspace(a0, a1, k))]
    half = np.array(ring(225, 45, 19))
    task("vi3", "VI", "Half a circus", "Kodály körönd", "The plane tree in front of the Hübner house is about 150 years old and 30 metres high. The rest of its row along the avenue is gone.", (ring(235, 225, 2)[0][0], ring(235, 225, 2)[0][1], ring(225, 215, 2)[1]), [
        go("Once round the four palaces, to get to know the curve.", np.array(ring(225, -135, 37)), every=54),
        go("And now half the round in one single combo. Hop, turn, hop.", half, every=40, combo=True, r=8),
    ])


# ---- VII. Erzsébetváros ------------------------------------------------------------------------------------------------
def vii():
    walls = [(1407, -69), (1456, -56), (1601, 115), (1680, 176), (1905, 98), (2018, 137), (2035, 118), (2113, 31), (1944, 223)]
    spots = [free(*p) for p in walls]
    task("vii1", "VII", "Painted walls", "Erzsébetváros", "Where houses are missing, bare fire walls stay behind. This district began to paint them.", (1395, -40, (1407, -69)), [
        collect("Bare walls with pictures on them: somebody here has the right idea. Visit seven.", spots, need=7),
    ])

    street = R.route([(1822, -250), (1727, -44)])
    task("vii2", "VII", "Ruin bars by day", "Kazinczy utca", "The ruin bars of this street opened in houses that were waiting to be pulled down.", (street, 2), [
        paint("Paint Kazinczy utca before the evening guests come.", street, 7),
    ])

    tram = R.rails(1102939, (2295, -128), (1674, 901))
    way = R.route([(2280, -90), (2160, 277), (1928, 599), (1690, 880)])
    task("vii3", "VII", "The busiest tram", "Blaha Lujza tér to Oktogon", "Trams 4 and 6 are the busiest pair of tram lines in Europe. The ring road they follow was once an arm of the Danube.", (way, 0), [
        race("Race the tram along the Körút, from Blaha to Oktogon.", tram, way, "The tram", "tram", stops=[(430, 8), (830, 8)], wait=3),
    ])


# ---- VIII. Józsefváros -------------------------------------------------------------------------------------------------
def viii():
    task("viii1", "VIII", "A garden made of music", "Múzeumkert", "The museum had no money for a garden, so there were concerts for it. Liszt was among those who played.", (1645, -760, (1660, -700)), [
        collect("Eight blots of paint among the trees of the museum garden.", [free(*p) for p in [(1640, -700), (1660, -660), (1715, -650), (1770, -670), (1785, -720), (1780, -790), (1735, -830), (1660, -820)]]),
        tricks("In front of the steps: 600 points in one combo.", 1640, -760, 40, points=600),
    ])

    walk = R.route([(2590, -1395), (2800, -1275)])
    task("viii2", "VIII", "The new promenade", "Corvin sétány", "Twenty-two hectares of the old quarter were built anew here from 2004. Every stone is smooth. That helps.", (walk, 3), [
        tricks("Four clean landings. The paving leaves no excuse.", 2690, -1338, 95, tidy=4),
        go("Back and through to the end in one combo.", walk, every=40, combo=True, r=8),
    ])

    street = R.route([(3110, 230), (3010, 170), (2880, 110)])
    task("viii3", "VIII", "The eastern station", "Baross tér", "Keleti opened in 1884. James Watt and George Stephenson stand beside its gate, in stone.", (3150, 240, (3194, 264)), [
        enemy("The Meszelő has taken the wrong train. Send it back.", street),
    ])


# ---- IX. Ferencváros ---------------------------------------------------------------------------------------------------
def ix():
    quay = R.tidy([(1375, -1440), (1455, -1530), (1633, -1694)])
    task("ix1", "IX", "The whale on the bank", "Bálna", "Two old warehouses with a whale of glass between them. The Dutch architect Kas Oosterhuis put it there in 2013.", (1380, -1430, (1455, -1530)), [
        go("Along the water to the whale.", quay, every=80),
        slide("Slide 50 metres on the edge of the quay. Left is stone, right is the Danube.", [quay], 50, edge="quay", up=0.3),
        go("Once along its other side, back to the head.", R.route([(1660, -1690), (1600, -1590), (1500, -1480)]), every=80),
    ])

    street = R.route([(1638, -988), (1687, -1084), (1742, -1197), (1791, -1292)])
    task("ix2", "IX", "Tables on the street", "Ráday utca", "This was once the road to Kecskemét. Today it is known for its restaurants.", (street, 3), [
        paint("Ráday utca lost its colour overnight. Paint it from Kálvin tér to the corner.", street, 7),
    ])

    task("ix3", "IX", "The sunken theatre", "Bajor Gizi park", "The front of the old National Theatre lies in the pool. The house itself was blown up in 1965, for the metro.", (2230, -2760, (2280, -2900)), [
        collect("Paint for the stage: gather seven blots in the garden of the National Theatre.", [free(*p) for p in [(2240, -2800), (2290, -2820), (2330, -2880), (2300, -2930), (2250, -2960), (2240, -3040), (2290, -3070)]]),
        go("Up the winding road of the tower, to the top.", R.tidy([(2290, -3070), (2276, -3089)]), gates=[18], r=6),
    ])


# ---- X. Kőbánya --------------------------------------------------------------------------------------------------------
def x():
    lap = R.route([(4879, -1865), (4815, -1826), (4932, -1700), (4932, -1647), (5027, -1510), (5069, -1432), (5375, -1590), (5597, -1658), (5607, -1784), (5512, -1883), (5480, -2073), (5449, -2206), (5375, -2301),
                   (5364, -2396), (5290, -2544), (5143, -2660), (4974, -2667), (4763, -2555), (4583, -2470), (4562, -2354), (4647, -2206), (4773, -2101), (4720, -1995), (4763, -1879), (4872, -1865)])
    way = R.route([(5143, -2655), (5170, -2280), (4980, -2150), (4872, -1865)])
    task("x1", "X", "Against Nuvolari", "Népliget", "In 1936 the first Hungarian Grand Prix was run on the roads of this park. Tazio Nuvolari won. His best lap of five kilometres took 2 minutes 36.", (way, 0), [
        race("Nuvolari takes one lap of the whole park. You cut straight through. Who is at the line first?", lap, way, "Nuvolari", "car", seconds=155.7, wait=2, grip=9, push=5),
    ])

    task("x2", "X", "Hollow hill", "Óhegy park", "Under this district run some thirty kilometres of cellars, cut for limestone and then used for beer.", (7750, -1950, (7850, -1960)), [
        tricks("The hill is hollow. Knock on it: five landings.", 7850, -1960, 90, jumps=5),
        tricks("Somebody below knocked back: five different moves in one combo.", 7850, -1960, 90, moves=5),
    ])

    street = R.route([(6680, -1560), (6802, -1482), (6900, -1290)])
    task("x3", "X", "The old main road", "Kőrösi Csoma sétány", "Mail coaches and herds of cattle came to Pest on this road. Since the main road was moved it belongs to walkers.", (street, 0), [
        enemy("The Meszelő whitewashes the middle of Kőbánya. Stop it.", street),
    ])


# ---- XI. Újbuda --------------------------------------------------------------------------------------------------------
def xi():
    bridge = R.route([(935, -1480), (1262, -1240)])
    task("xi1", "XI", "The silver rivet", "Szabadság híd", "Franz Joseph drove in the last rivet himself in 1896. It was made of silver.", (bridge, 0), [
        go("Over the green bridge in one combo, from Gellért tér to Fővám tér.", bridge, every=52, combo=True, r=8),
    ])

    lake = R.route([(60, -2300), (110, -2230), (155, -2330), (110, -2445), (60, -2350)])
    n = R.length(lake)
    task("xi2", "XI", "The bottomless lake", "Feneketlen-tó", "Diggers of a brickworks hit water here in 1877. The lake is called bottomless. It is five metres deep.", (lake, 0), [
        collect("Ten blots of paint round the bottomless lake. Eight are enough.", [at(lake, n * (k + 0.7) / 10.2)[0] for k in range(10)], need=8, path=lake),
    ])

    dam = R.route([(1790, -3440), (1746, -3629), (1609, -3878), (1521, -4034)])
    task("xi3", "XI", "To the end of the dam", "Kopaszi-gát", "The river built this bank out of its own gravel. A dam closed it off, and the bay behind it became a park.", (dam, 0), [
        go("To the tip of the dam, and fast: 11 metres per second at every hoop. Sprint with {sprint}.", dam, every=95, speed=11, r=7),
        tricks("Turn round at the end of the land: three different moves in one combo.", 1530, -4015, 60, moves=3),
    ])


# ---- XII. Hegyvidék ----------------------------------------------------------------------------------------------------
def xii():
    rail = R.rails(899386, (-3778, 608), (-2091, 1287))
    way = R.route([(-3778, 608), (-2091, 1287)])
    task("xii1", "XII", "The cogwheel railway", "Adonis utca to Városmajor", "It opened in 1874, five years after the first cogwheel railway of the world.", (way, 0), [
        race("Be at Városmajor before the cogwheel train. It is downhill all the way.", rail, way, "The cogwheel train", "cog", stops=[(470, 8), (780, 6), (1130, 6), (1650, 6)], wait=3),
    ])

    up = R.route([(-5995, 1990), (-6029, 2079), (-6112, 2200), (-6093, 2240)])
    down = R.route([(-6093, 2240), (-6040, 1969), (-6160, 1732), (-6280, 1324), (-6020, 975), (-5692, 651)])
    task("xii2", "XII", "The highest point", "Erzsébet-kilátó", "527 metres, the highest place in Budapest. The lookout is by Frigyes Schulek, who also built the Fisherman's Bastion.", (up, 0), [
        go("Up to the lookout tower. It gets steep, sprint with {sprint}.", up, every=90),
        go("And now down to Normafa, against the clock.", down, every=170, clock=True, r=8),
    ])

    slope = R.route([(-5570, 540), (-5350, 800), (-5150, 1000)])
    task("xii3", "XII", "Casta diva", "Normafa", "In 1840 the singer Rozália Schodel stood under a beech here and sang the great aria from Norma. The tree has had its name ever since.", (-5590, 545, (-5540, 600)), [
        collect("The notes of an aria have rolled down the meadow. Catch seven.", [at(slope, 60 + k * 60)[0] for k in range(7)], path=slope),
    ])


# ---- XIII. -------------------------------------------------------------------------------------------------------------
def xiii():
    island = R.route([(290, 2120), (356, 2716), (480, 3143), (573, 3384), (735, 3565)])
    task("xiii1", "XIII", "The island of hares", "Margitsziget", "It was called the island of hares before it got its name from Margaret, a king's daughter who lived here as a nun. The water tower is from 1911.", (island, 0), [
        go("From the bridge to the water tower, in the time that a runner is proud of.", island, every=140, clock=True, r=7),
    ])

    task("xiii2", "XIII", "Modern times", "Szent István park", "The park was laid out in 1934 where a parquet factory had stood. The houses round it had to be modern, by decree.", (870, 2250, (820, 2290)), [
        tricks("Five landings between the flower beds and the river.", 805, 2290, 75, jumps=5),
        tricks("Straight lines, no ornament, 800 points in one combo.", 805, 2290, 75, points=800),
    ])

    street = R.route([(1545, 2160), (1650, 2400)])
    task("xiii3", "XIII", "The market ship", "Lehel Csarnok", "László Rajk drew this market in every colour there is. The city calls it the ship of the market women.", (street, 0), [
        enemy("Red, blue, yellow and green in one place: the Meszelő cannot bear it. Defend the market.", street),
    ])


# ---- XIV. Zugló --------------------------------------------------------------------------------------------------------
def xiv():
    a, b = [(3101, 1510), (3125, 1485), (3185, 1409)], [(3185, 1409), (3125, 1485), (3080, 1545), (3018, 1625)]
    task("xiv1", "XIV", "The bent roof", "Néprajzi Múzeum", "The museum of ethnography is a garden bent like a skateboard, and more than half of it lies under the ground.", (3090, 1500, (3125, 1485)), [
        go("Up one wing of the roof.", R.tidy(a), every=45, r=9, up=12),
        go("Down again, through the hollow and up the other wing.", R.tidy(b), every=60, r=9, up=12),
    ])

    lake = R.route([(2860, 1830), (2950, 2050), (3150, 2200), (3280, 2050), (3250, 1900)])
    n = R.length(lake)
    task("xiv2", "XIV", "Boats and skates", "Városligeti-tó", "Rowing boats in summer, a skating rink in winter. The water is hardly deeper than your knees.", (lake, 0), [
        collect("Nine blots along the shore of the lake. Seven are enough.", [at(lake, n * (k + 0.7) / 9.2)[0] for k in range(9)], need=7, path=lake),
    ])

    lap = R.route([(4323, 758), (4218, 661), (4213, 484), (4437, 447), (4504, 586), (4366, 761), (4323, 758)])
    task("xiv3", "XIV", "A lap of honour", "Puskás Aréna", "The kick-off spot of the new stadium lies exactly where it lay in the old one. The rest was built around it.", (lap, 0), [
        go("One lap of honour round the stadium, before the final whistle.", lap, every=130, clock=True, r=8),
    ])


# ---- the end -----------------------------------------------------------------------------------------------------------
def last():
    down = R.route([(500, -1250), (800, -1300), (930, -1460)])
    task("last", None, "Last run", "Citadella to the Danube", "All thirteen districts are real. The city is yours, for as long as you like.", (down, 0), [
        go("The lamps go on. Roll down to the river, there is no hurry.", down, every=130, r=9),
    ])


DISTRICTS = [v, i, ii, iii, vi, vii, viii, ix, x, xi, xii, xiii, xiv, last]


def build():
    TASKS.clear()
    for f in DISTRICTS:
        f()
    for t in TASKS.values():
        if t["par"] is None:
            t["par"] = round(sum(easy(s, 13.0) for s in t["steps"]) * 1.12 + 3)
    return list(TASKS.values())


def easy(step, base):
    """Seconds for a step on its line, or a guess where there is none."""
    line = [(p[0], -p[2]) for p in step["path"]] if step.get("path") else None
    k = step["kind"]
    if k in ("go", "race"):
        return ride(line, base)
    if k == "collect":
        p = [(q[0], -q[2]) for q in step["spots"]]
        return ride(line if line else p, base * 0.85)
    if k == "slide":
        return 8 + step["metres"] / 7
    if k == "paint":
        return ride(line, base) * (1.5 if step["width"] > 9 else 1.2) + 6
    if k == "enemy":
        return 75
    if k == "find":
        return 30
    return 15


COLOUR = {"go": "#d02020", "tricks": "#8030c0", "slide": "#e07000", "collect": "#0070d0", "race": "#d02020", "paint": "#c0208a", "enemy": "#000000", "find": "#008040"}


def draw(t, out):
    import look
    flat = lambda ps: np.array([(p[0], -p[2]) for p in ps])
    lines, dots, pts = [], [(t["start"][0], -t["start"][2], 4.5, "#00a000", t["id"])], [flat([t["start"]])]
    for i, s in enumerate(t["steps"], 1):
        c = COLOUR[s["kind"]]
        if s["kind"] == "race":
            lines.append((flat(s["rival"]["path"]), "#808000", 4))
            pts.append(flat(s["rival"]["path"]))
        for key in ("path", "enemy"):
            if s.get(key):
                lines.append((flat(s[key]), c, 2))
                pts.append(flat(s[key]))
        for l in s.get("lines", []):
            lines.append((flat(l), c, 4))
            pts.append(flat(l))
        for k, g in enumerate(s.get("gates", []) + s.get("spots", [])):
            dots.append((g[0], -g[2], s.get("r", 3), c, f"{i}.{k + 1}"))
        if s.get("area"):
            a = s["area"]
            dots.append((a[0], -a[2], a[3], c, f"{i}"))
        if s.get("at"):
            dots.append((s["at"][0], -s["at"][2], 6, c, f"{i} here"))
        pts += [np.array([[d[0], d[1]] for d in dots])]
    p = np.vstack(pts)
    lo, hi = p.min(0), p.max(0)
    size = max((hi - lo).max() * 1.12, 160)
    look.draw(f"{out}/{t['id']}.png", tuple((lo + hi) / 2), float(size), lines, dots, px=1000)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--draw", nargs="*")
    ap.add_argument("--out", default=".")
    a = ap.parse_args()
    all_ = build()
    for t in all_:
        w = sum(R.length([(p[0], -p[2]) for p in s["path"]]) for s in t["steps"] if s.get("path"))
        limits = [s.get("time") or (f"rival {s['rival']['speed']} m/s" if s["kind"] == "race" else "-") for s in t["steps"]]
        print(f"{t['id']:6}{t['title']:28}{'+'.join(s['kind'] for s in t['steps']):34}{w:6.0f} m  par {t['par']:4} s  slow {sum(easy(s, 8.5) for s in t['steps']):4.0f} s  limits {limits}")
    if a.draw is not None:
        for t in all_:
            if not a.draw or t["id"] in a.draw:
                draw(t, a.out)
