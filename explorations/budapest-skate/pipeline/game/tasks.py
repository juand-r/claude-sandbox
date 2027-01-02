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
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parent))
import routes as R
from author import at, brink, collect, cut, enemy, find, free, go, on, on_paths, over, paint, race, ride, shore, slide, spot, tricks, weave

TASKS = {}


def task(id, district, title, place, fact, start, steps, par=None, **more):
    """start: (line, metres) or (e, n, toward).  par: seconds for a good run; None: worked out from the ways of the steps.  roof=True: parts of it are on top of a building."""
    if id in TASKS:
        raise ValueError(id)
    s = on(*start) if len(start) == 2 else spot(start[0], start[1], toward=start[2])
    TASKS[id] = {"id": id, "district": district, "title": title, "place": place, "fact": fact, "start": s, "par": par, "steps": steps, **more}


# ---- V. Belváros-Lipótváros --------------------------------------------------------------------------------------------
def v():
    walk = R.tidy([(755, -535), (744, -513), (730, -484), (663, -351), (640, -297), (622, -255), (608, -221), (575, -136), (541, -44), (535, -27), (529, -7), (529, 29), (527, 62), (524, 80), (508, 136), (504, 154)])
    begin = 24.5                                                       # metres from the first point: the start of the game
    first = [(744, -513), (719, -471)]                                 # towards the railing: whoever rolls straight on passes the low house beside the way
    # the railing towards the tram stands beside the promenade
    rail = [(e + 4.6, n + 2.0) for e, n in [(702, -463), (656, -366), (628, -302), (610, -258)]]
    task("v1", "V", "The Korzó", "Dunakorzó", "The grand hotels of this promenade once shared it with nine cafés, and all of them looked at the river.", (first, 0), [
        go("Hold {move} and roll along the river. What Pamacs touches gets its colour back.", first, gates=[48.5], r=7),
        tricks("Press {jump} and take off. The landing makes a splash of colour.", *at(walk, begin + 85)[0], 60, jumps=1),
        tricks("Now press {trick} while you fly. A trick makes the splash larger.", *at(walk, begin + 110)[0], 75, tidy=1),
        slide("Jump at the railing beside the tram and hold {grind}. Slide 12 metres.", [rail], 12),
    ], par=60)

    tram = R.rails(555642, (519, -2), (1230, -1190))
    way = R.tidy([(529, 20), (529, -7), (535, -27), (541, -44), (575, -136), (608, -221), (622, -255), (640, -297), (663, -351), (730, -484), (755, -535)] + list(R.route([(757, -540), (885, -790), (1235, -1180)])))
    task("v2", "V", "Tram 2", "Eötvös tér to Fővám tér", "In 2012 National Geographic put this line among the ten finest tram rides of the world.", (way, 0), [
        race("Race the yellow tram to Fővám tér. It has to stop. You do not.", tram, way, "The tram", "tram", stops=[(270, 9), (880, 9)], wait=3),
    ])

    vaci = R.route([(1290, -1105), (1160, -910), (1050, -730), (970, -550), (930, -420), (860, -280), (805, -205)])
    n = R.length(vaci)
    task("v3", "V", "Váci utca", "Fővám tér to Vörösmarty tér", "Two gates of the old town wall stood at the ends of this street. Their plans are laid out in the paving.", (vaci, 12), [
        collect("Ten blots of paint fell into Váci utca. Bring eight to Vörösmarty tér.", [at(vaci, n * (k + 0.6) / 10.4)[0] for k in range(10)], need=8, path=vaci),
        tricks("The whole square is watching: 1500 points in one combo.", 806, -196, 42, points=1500),
    ])


# ---- I. Budavár --------------------------------------------------------------------------------------------------------
def i():
    walk = R.tidy([(-364, 103), (-453, 147), (-494, 192), (-558, 265), (-603, 302), (-644, 331), (-712, 392), (-805, 482), (-859, 540), (-976, 699)])
    n = R.length(walk)
    task("i1", "I", "The western wall", "Tóth Árpád sétány", "In 2006 and 2009 the outer row of trees was changed to Japanese cherries. Since then people come in spring for the trees, not for the view.", (walk, 0), [
        go("Skate along the western wall of the castle hill.", cut(walk, 0, 330), every=80),
        slide("Slide 30 metres on the parapet, in as many goes as you like.", brink(walk, 9), 30, edge="ledge", up=1.0),
        go("On to the end of the wall. The hills are yours.", cut(walk, 440, n), every=90),
    ])

    town = R.route([(-740, 764), (-690, 690), (-566, 556), (-520, 518), (-457, 480), (-411, 458), (-426, 425)])
    task("i2", "I", "Seven towers", "Halászbástya", "The seven stone towers stand for the seven chieftains who led the Hungarians here. The bastion never saw a battle: it was built from 1899 for the view.", (-722, 757, (-690, 690)), [
        collect("Seven towers, seven chieftains, seven blots of paint. Gather them in the old streets.", [(-692.5, 688), (-628, 622), (-569.5, 559.5), (-520, 518), (-494, 440), (-418, 476), (-408, 440)], path=town),
        tricks("A greeting to the river: four different moves in one combo.", -430, 505, 60, moves=4),
    ])

    rail = [(-122, -28), (-31, -1)]
    way = R.route([(-150, -50), (-249, 111), (-243, 166), (0, 40)])
    task("i3", "I", "Faster than the Sikló", "Szent György tér to Clark Ádám tér", "The Sikló opened in 1870, the second of its kind in Europe. It climbs 50 metres and takes two minutes for it.", (way, 0), [
        race("Be down at the Chain Bridge before the Sikló. Any way is allowed, also stairs.", rail, way, "The Sikló", "funicular", wait=4),
        tricks("Its passengers have just arrived. Greet them: three different moves in one combo.", 18, 40, 45, moves=3),
    ])


# ---- II. ---------------------------------------------------------------------------------------------------------------
def ii():
    hill = R.route([(-1240, 2560), (-858, 2472), (-597, 2379), (-90, 1870)])
    task("ii1", "II", "Down the hill of roses", "Vérhalom tér to Margit híd", "Gül Baba, the father of roses, a dervish, died here in 1541. They say the hill has its flowers and its name from him.", (hill, 0), [
        go("Down Rózsadomb to Margit híd, before the time is up. Whoever does not brake is right.", hill, every=130, clock=True, r=8),
    ])

    # by hand: the park is dotted with halls, and the mapped paths lead through two of them
    park = [(-868, 1353), (-874, 1349), (-924, 1349), (-955, 1380), (-967, 1387), (-1048, 1468), (-1094, 1468), (-1170, 1466), (-1202, 1479), (-1221, 1489)]
    task("ii2", "II", "The current of Ganz", "Millenáris park", "The Ganz works stood here. In 1885 their engineers Déri, Bláthy and Zipernowsky built the first transformer.", (-864, 1353.5, (-874, 1349)), [
        go("Through the park to the old factory halls.", park, every=90, first=96),          # a low wall crosses the way at 90 m
        tricks("The machines stand still, so somebody has to make sparks: three clean landings.", -1180, 1490, 55, tidy=3),
        tricks("Now with full voltage: 2500 points in one combo.", -1180, 1490, 70, points=2500),
    ])

    street = R.route([(-4093, 3335), (-3973, 3151)])
    task("ii3", "II", "Sunflower street", "Napraforgó utca", "Twenty-two homes by twenty-two architects, built in 1931 to show that a small plot is enough for a house with a garden.", (street, 2), [
        paint("The builders' street has gone white. Give Napraforgó utca its colour back, from end to end.", street, 8),
        tricks("Twenty-two architects had their own ideas here. Show four of yours: different moves in one combo.", *at(street, 110)[0], 60, moves=4),
    ])


# ---- III. Óbuda-Békásmegyer --------------------------------------------------------------------------------------------
def iii():
    # groups of pillars stand in a row that leans a little to the east; the way changes the side in every second gap
    slalom = np.array([(570, 7122), (564, 7160), (579, 7182), (594, 7206), (591.5, 7230), (588, 7250), (600.7, 7268), (613, 7285), (609.5, 7303), (607, 7330), (622.7, 7357), (636, 7376), (632, 7392), (630, 7412)])
    stops = [R.length(slalom[:k + 1]) for k in (2, 4, 6, 8, 10, 12)]
    task("iii1", "III", "Between the pillars", "Szentendrei út", "This aqueduct brought spring water five kilometres to the Roman camp, in clay pipes on top of its arches.", (slalom, 0), [
        go("Slalom through the pillars of the aqueduct: right, left, right.", slalom, gates=stops, strict=True, r=4.5),
        go("They have stood for nineteen centuries. So once more, back and faster.", slalom[::-1], gates=[R.length(slalom) - x for x in stops[::-1]], strict=True, r=4.5, clock=True, slack=1.3),
    ])

    task("iii2", "III", "Under umbrellas", "Fő tér, Óbuda", "They are called the waiting ones. Imre Varga made them of bronze, and his museum is round the corner.", (366, 4849, (395, 4860)), [
        find("Some women with umbrellas are waiting near this square, whatever the weather. Find them.", 415, 4866, (380, 4840, 110), r=7),
        tricks("They have waited long for something to look at. Three different moves in one combo.", 410, 4860, 40, moves=3),
        tricks("And now for the whole square: 2000 points in one combo.", 368, 4848, 45, points=2000),
    ])

    front = R.route([(-160, 4640), (-235, 5005)])
    task("iii3", "III", "The house as long as a village", "Faluház", "Faluház means village house: 315 metres long, 15 staircases, ten floors, about three thousand people.", (front, 10), [
        enemy("The Meszelő wants the whole house white. Paint him full of colour until he turns.", front),
    ])


# ---- VI. Terézváros ----------------------------------------------------------------------------------------------------
def vi():
    show = R.route([(1455, 694), (1525, 617)])
    task("vi1", "VI", "A show in three acts", "Nagymező utca", "So many theatres stand here that people call the street the Broadway of Pest.", (1461, 689, (1523, 619)), [
        tricks("Act one: two clean landings.", 1492, 654, 42, tidy=2),
        tricks("Act two: four different moves in one combo.", 1492, 654, 42, moves=4),
        tricks("Act three: 4000 points in one combo. Then bow.", 1492, 654, 42, points=4000),
    ])

    m1 = R.rails(1771521, (1401, 481), (2747, 1809))
    way = R.route([(1412, 480), (1701, 776), (1961, 1032), (2186, 1256), (2426, 1493), (2735, 1800)])
    way = cut(way, 8, R.length(way))                                # beside the stairs to the station, not in them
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
    walls = [(1456, -56), (1601, 115), (1680, 176), (1905, 98), (2018, 137), (2035, 118), (2113, 31), (1944, 223)]
    spots = [free(*p) for p in walls]
    task("vii1", "VII", "Painted walls", "Erzsébetváros", "Where a house is missing, a bare fire wall stays behind. In 2009 painters began with one on Károly körút, and did not stop.", (1430, -62, (1470, -90)), [
        collect("Bare walls with pictures on them: somebody here has the right idea. Visit seven.", spots, need=7),
    ])

    street = R.route([(1822, -250), (1727, -44)])
    task("vii2", "VII", "Ruin bars by day", "Kazinczy utca", "Ruin bars moved into houses that nobody wanted any more. The first one, Szimpla Kert, opened in 2004. It stands in this street.", (street, 2), [
        paint("Paint Kazinczy utca before the evening guests come.", street, 7),
        tricks("The first guests are early. Entertain them: 2500 points in one combo.", *at(street, 113)[0], 60, points=2500),
    ])

    tram = R.rails(1102939, (2295, -128), (1674, 901))
    way = R.route([(2280, -90), (2160, 277), (1928, 599), (1690, 880)])
    task("vii3", "VII", "The busiest tram", "Blaha Lujza tér to Oktogon", "Trams 4 and 6 are the busiest pair of tram lines in Europe. The ring road they follow was once an arm of the Danube.", (way, 0), [
        race("Race the tram along the Körút, from Blaha to Oktogon.", tram, way, "The tram", "long", stops=[(430, 8), (830, 8)], wait=3),
    ])


# ---- VIII. Józsefváros -------------------------------------------------------------------------------------------------
def viii():
    task("viii1", "VIII", "A garden made of music", "Múzeumkert", "The museum had no money for a garden, so there were concerts for it. Liszt was among those who played.", (1645, -760, (1660, -700)), [
        collect("Eight blots of paint among the trees of the museum garden.", on_paths("Múzeumkert", [(1637, -687), (1679, -659), (1714, -654), (1749, -714), (1758, -756), (1779, -780), (1733, -837), (1660, -820)])),
        tricks("In front of the steps: 2000 points in one combo.", 1640, -760, 40, points=2000),
    ])

    walk = R.route([(2596, -1345), (2660, -1345), (2706, -1328), (2800, -1327)])
    task("viii2", "VIII", "The new promenade", "Corvin sétány", "Twenty-two hectares of the old quarter are built anew here since 2005. Every stone is smooth. That helps.", (walk, 3), [
        go("Down the promenade to its end.", walk, every=68),
        tricks("Four clean landings. The paving leaves no excuse.", 2720, -1330, 95, tidy=4),
        go("And back to the beginning in one single combo.", walk[::-1], every=40, combo=True, r=8),
    ])

    street = R.route([(3060, 197), (2880, 110)])
    task("viii3", "VIII", "The eastern station", "Baross tér", "Keleti opened in 1884. James Watt and George Stephenson stand beside its gate, in stone.", (street, 0), [
        enemy("The Meszelő has taken the wrong train. Send him back.", street),
    ])


# ---- IX. Ferencváros ---------------------------------------------------------------------------------------------------
def ix():
    quay = R.tidy([(1375, -1440), (1455, -1530), (1633, -1694)])       # the edge of the quay
    inland = np.array([1.6, 1.7])                                      # towards the whale, which stands 4.6 m from the edge
    task("ix1", "IX", "The whale on the bank", "Bálna", "Two old warehouses with a whale of glass between them. The Dutch architect Kas Oosterhuis put it there in 2013.", (1380, -1430, (1455, -1530)), [
        go("Along the water to the whale.", quay + inland, every=80),
        slide("Slide 50 metres on the edge of the quay. Left is stone, right is the Danube.", [quay], 50, edge="quay", up=0.3),
        go("Once along its other side, back to the head.", R.route([(1660, -1690), (1600, -1590), (1500, -1480)]), every=80),
    ])

    street = R.route([(1638, -988), (1687, -1084), (1742, -1197), (1791, -1292)])
    between, sides = weave(street[::-1], 34, 2.2)
    task("ix2", "IX", "Tables on the street", "Ráday utca", "This was once the road to Kecskemét. Today it is known for its restaurants.", (street, 3), [
        paint("Ráday utca lost its colour overnight. Paint it from Kálvin tér to the corner.", street, 7),
        go("And back between the tables: left, right, left. Mind the soup.", between, gates=sides, strict=True, r=3.5),
    ])

    task("ix3", "IX", "The sunken theatre", "Bajor Gizi park", "The front of the old National Theatre lies in the pool. The house itself was blown up in 1965. They said it had to go because of the metro.", (2230, -2760, (2280, -2900)), [
        collect("Paint for the stage: gather seven blots in the garden of the National Theatre.", on_paths("Bajor Gizi park", [(2242, -2803), (2272, -2854), (2251, -2905)]) + [(2310, -2918)] + on_paths("Bajor Gizi park", [(2251, -2965), (2275, -3003), (2275, -3037)])),
        tricks("Applause, please. Four different moves in one combo beside the sunken house.", 2262, -2885, 42, moves=4),
        go("A curtain call: once round the pool, and quickly.", shore(["w469353070"], 6, (2246, -2947)), every=75, clock=True, strict=True, r=6),
    ])


# ---- X. Kőbánya --------------------------------------------------------------------------------------------------------
def x():
    lap = R.route([(4888, -1856), (4851, -1786), (4954, -1736), (4920, -1692), (4917, -1653), (4956, -1609), (4986, -1560), (4996, -1507), (5062, -1428), (5164, -1440), (5306, -1542), (5398, -1593), (5522, -1595),
                   (5606, -1696), (5614, -1734), (5591, -1804), (5548, -1867), (5512, -1900), (5461, -1954), (5469, -1995), (5501, -2072), (5502, -2111), (5461, -2176), (5390, -2295), (5371, -2306), (5327, -2486), (5259, -2583),
                   (5103, -2677), (4978, -2677), (4836, -2569), (4713, -2531), (4604, -2483), (4574, -2451), (4563, -2401), (4560, -2346), (4599, -2254), (4637, -2205), (4711, -2079), (4718, -1981), (4766, -1882), (4888, -1856)])
    way = R.route([(4888, -1856), (5101, -1964), (5253, -2088), (5265, -2173), (5236, -2254), (5108, -2257), (4992, -2256), (4980, -2150), (4872, -1865)])
    task("x1", "X", "Against Nuvolari", "Népliget", "In 1936 the first Hungarian Grand Prix was run on the roads of this park. Tazio Nuvolari won. His best lap of five kilometres took 2 minutes 36.", (way, 0), [
        race("Nuvolari takes the big round, in 2 minutes 36 as he did then. You take the small one. Who is back first?", lap, way, "Nuvolari", "car", seconds=155.7, wait=2, top=45, push=7),
    ])

    school = R.route([(7743, -1928), (7769, -1897), (7796, -1908), (7839, -1931), (7828, -1949), (7803, -1971), (7793, -1957), (7803, -1942)])
    task("x2", "X", "Traffic school", "KRESZ-park, Óhegy park", "This hill was vineyards, then quarries and brickworks, and brewers used the tunnels below. The park on top is from 1975.", (school, 0), [
        go("Children learn the rules of the road on these small streets. One lap, and in the right order.", school, every=42, strict=True, r=5),
        tricks("Now break a few of the rules: three clean landings.", 7800, -1938, 60, tidy=3),
        tricks("And the rest of them: five different moves in one combo.", 7800, -1938, 60, moves=5),
    ])

    street = R.route([(6690, -1636), (6784, -1513), (6883, -1368)])
    task("x3", "X", "The old main road", "Kőrösi Csoma sétány", "Mail coaches and herds of cattle came to Pest on this road. Since the main road was moved it belongs to walkers.", (street, 0), [
        enemy("The Meszelő whitewashes the middle of Kőbánya. Stop him.", street),
    ])


# ---- XI. Újbuda --------------------------------------------------------------------------------------------------------
def xi():
    bridge = R.route([(935, -1480), ("straight", (976, -1455)), ("straight", (1243, -1252)), ("straight", (1262, -1238))])          # the middle of the road, through both iron gates
    gates = [shapely.LineString(bridge).project(shapely.Point(p)) for p in ((1038.5, -1407), (1178, -1300))]                       # 175 m apart
    with over():
        task("xi1", "XI", "The silver rivet", "Szabadság híd", "In 1896 Franz Joseph pressed a button here, and a machine drove in the last rivet. It was made of silver.", (bridge, 0), [
            go("Onto the green bridge, to its first tower.", cut(bridge, 0, gates[0]), every=70, r=8),
            go("From tower to tower in one combo. The birds on top are turuls, and they are watching.", cut(bridge, *gates), every=44, combo=True, r=8),
            go("And off the bridge on the side of Pest, at 11 metres per second.", cut(bridge, gates[1], R.length(bridge)), every=60, speed=11, r=8),
        ])

    lake = shore(["w20828643"], 8, (90, -2240), past=2.5)                    # the water of the packed city reaches up to 7 m farther than on the map
    n = R.length(lake)
    task("xi2", "XI", "The bottomless lake", "Feneketlen-tó", "Diggers of a brickworks hit water here in 1877. The lake is called bottomless. It is about five metres deep.", (lake, 0), [
        collect("Ten blots of paint round the bottomless lake. Eight are enough.", [at(lake, n * (k + 0.7) / 10.2)[0] for k in range(10)], need=8, path=lake),
        go("And now all the way round, faster than a duck.", lake, every=82, clock=True, r=7),
    ])

    dam = R.route([(1790, -3440), (1746, -3629), (1609, -3878), (1521, -4034)])
    task("xi3", "XI", "To the end of the dam", "Kopaszi-gát", "The dam was built in the 1870s to keep the wide Danube narrow. It has its name from a bald sandbank that lay here.", (dam, 4), [
        go("To the tip of the dam, and fast: 11 metres per second at every hoop. Sprint with {sprint}.", dam, every=95, speed=11, r=7),
        tricks("Turn round at the end of the land: three different moves in one combo.", 1530, -4015, 60, moves=3),
    ])


# ---- XII. Hegyvidék ----------------------------------------------------------------------------------------------------
def xii():
    rail = R.rails(899386, (-3778, 608), (-2091, 1287))
    way = R.route([(-3778, 608), (-2091, 1287)])
    way = cut(way, 63, R.length(way))                               # from the street: the platform lies behind two fences
    task("xii1", "XII", "The cogwheel railway", "Adonis utca to Városmajor", "It opened in 1874, five years after the first cogwheel railway of the world.", (way, 0), [
        race("The cogwheel train is two stops ahead. Be at Városmajor before it. It is downhill all the way.", cut(rail, 780, R.length(rail)), way, "The cogwheel train", "cog", stops=[(350, 6), (870, 6)], wait=3, fair=1.1),
    ])

    up = R.route([(-5995, 1990), (-6029, 2079), (-6112, 2200), (-6093, 2240)])
    down = R.route([(-6093, 2240), (-6040, 1969), (-6160, 1732), (-6280, 1324), (-6020, 975), (-5692, 651)])
    task("xii2", "XII", "The highest point", "Erzsébet-kilátó", "527 metres, the highest place in Budapest. The lookout is by Frigyes Schulek, who also built the Fisherman's Bastion.", (up, 0), [
        go("Up to the lookout tower. It gets steep, sprint with {sprint}.", up, every=90),
        go("And now down to Normafa, against the clock.", down, every=170, clock=True, r=8),
    ])

    slope = R.route([(-5570, 540), (-5350, 800), (-5150, 1000)])
    task("xii3", "XII", "Casta diva", "Normafa", "In 1840 the singer Rozália Schodel stood under a beech here and sang the great aria from Norma. The tree has had its name ever since.", (-5590, 545, (-5540, 600)), [
        collect("The notes of an aria have rolled down the meadow. Catch seven.", [at(slope, 60 + k * 110)[0] for k in range(7)], path=cut(slope, 0, 740)),
    ])


# ---- XIII. -------------------------------------------------------------------------------------------------------------
def xiii():
    island = R.route([(290, 2120), (356, 2716), (480, 3143), (573, 3384), (735, 3565)])
    task("xiii1", "XIII", "The island of hares", "Margitsziget", "It was called the island of hares before it got its name from Margaret, a king's daughter who lived here as a nun. The water tower is from 1911.", (island, 0), [
        go("From the bridge to the water tower, in the time that a runner is proud of.", island, every=140, clock=True, r=7),
    ])

    task("xiii2", "XIII", "Modern times", "Szent István park", "The park was laid out in 1934 where a parquet factory had stood. The houses round it had to be modern, by decree.", (870, 2250, (820, 2290)), [
        collect("Eight blots of paint between the flower beds. Straight lines are shortest.", on_paths("Szent István park", [(850, 2262), (866, 2318), (838, 2345), (800, 2350), (770, 2322), (756, 2288), (780, 2255), (812, 2290)])),
        tricks("Five landings between the flower beds and the river.", 805, 2290, 75, jumps=5),
        tricks("Straight lines, no ornament, 3500 points in one combo.", 805, 2290, 75, points=3500),
    ])

    street = R.route([(1545, 2160), (1650, 2400)])
    task("xiii3", "XIII", "The market ship", "Lehel Csarnok", "László Rajk drew this market in every colour there is. The city calls it the ship of the market women.", (1541, 2151, (1534, 2161)), [          # not in the shelter of the bus stop
        enemy("Red, blue, yellow and green in one place: the Meszelő cannot bear it. Defend the market.", street),
    ])


# ---- XIV. Zugló --------------------------------------------------------------------------------------------------------
def xiv():
    a, b = [(3101, 1510), (3125, 1485), (3185, 1409)], [(3185, 1409), (3125, 1485), (3080, 1545), (3018, 1625)]
    with over("ethnography_museum"):
        task("xiv1", "XIV", "The bent roof", "Néprajzi Múzeum", "The roof is a garden in two wings, bent along a circle of one kilometre. The exhibitions lie deep in the ground below it.", (3090, 1500, (3125, 1485)), [
            go("Up one wing of the roof.", R.tidy(a), every=45, r=9, up=12),
            tricks("The hollow in the middle is an invitation: 2500 points in one combo.", 3115, 1495, 55, points=2500),
            go("Down again, through the hollow and up the other wing.", R.tidy(b), every=60, r=9, up=12),
        ], roof=True)

    lake = shore(["r390317", "r14683628"], 4.5, (2897, 1996), end=(2966, 2030), clip=(2800, 1995, 2965, 2300))
    n = R.length(lake)
    task("xiv2", "XIV", "Warm water", "Városligeti-tó", "The used water of the Széchenyi bath feeds this lake. It stays warm in winter, and tropical fish live in it that somebody got tired of.", (lake, 0), [
        collect("Nine blots along the shore of the lake. Seven are enough.", [at(lake, n * (k + 0.7) / 9.2)[0] for k in range(9)], need=7, path=lake),
        tricks("The fish have never seen a puli. Four different moves in one combo.", 2975, 2060, 45, moves=4),
    ])

    lap = R.route([(4323, 758), (4218, 661), (4213, 484), (4437, 447), (4504, 586), (4366, 761), (4323, 758)])
    task("xiv3", "XIV", "A lap of honour", "Puskás Aréna", "The kick-off spot of the new stadium lies exactly where it lay in the old one. The rest was built around it.", (lap, 0), [
        go("One lap of honour round the stadium, before the final whistle.", lap, every=130, clock=True, r=8),
    ])


# ---- the end -----------------------------------------------------------------------------------------------------------
def last():
    down = R.route([(500, -1250), (612, -1417), (700, -1448), (755, -1469), (884, -1507), (945, -1481), ("straight", (976, -1455)), ("straight", (1108, -1354))])
    n = R.length(down)
    with over():
        task("last", None, "Last run", "Citadella to the Danube", "All thirteen districts are real. The city is yours, for as long as you like.", (down, 0), [
            go("The lamps go on. Roll down the hill to the river. There is no hurry.", cut(down, 0, n - 170), every=130, r=9),
            go("And to the middle of the bridge.", cut(down, n - 170, n), gates=[166], r=9),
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
        return 14 + step["metres"] / 2.5                          # finding the edge, jumping on it, more than one go
    if k == "paint":
        return ride(line, base) * (2.0 if step["width"] > 9 else 1.6) + 8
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
