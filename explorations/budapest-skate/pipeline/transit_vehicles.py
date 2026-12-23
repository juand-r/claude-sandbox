"""Vehicle types of Budapest in the winter of 2026/27: size, bodies, paint, and which line runs what.

The facts were looked up on 23 December 2026. docs/sources/transit.md names the source of each number and says which ones
are estimates. Lengths are metres. Distances inside a vehicle are measured backwards from its front.

bodies: rigid parts in order, each with start, length and guides. The guides are two distances at which the middle line of
the body lies on the path (its bogies, axles or joints). A body without guides hangs between the ends of its neighbours.

colours: body = below the windows, and all of the wall if there is no `upper`; upper = around and above the windows;
band = stripe below the windows; windows, roof, skirt, doors. Paint with a RAL number is known; the others were measured on
the reference photographs, as the median of well lit pixels of the right hue.
"""
import zlib
from collections import Counter

from transit_base import MODE_BUS, MODE_CHILDREN, MODE_COG, MODE_FUNICULAR, MODE_HEV, MODE_TRAM, MODE_TROLLEY

LOW, HIGH = "low", "high"  # floor
MODE_TRAIN = "train"       # main-line trains: they only stand at the platforms

TRAM_YELLOW = "#e3a10e"      # CAF and Combino; measured, hue 37 to 44 degrees
OLD_TRAM_YELLOW = "#e88c00"  # RAL 1007; the pictures of the Tatra cars give #e28d05
BUS_BLUE = "#2271b3"      # RAL 5015; the pictures give about the same, hue 205 to 219 degrees
TROLLEY_RED = "#9b2321"   # RAL 3002
HEV_GREEN = "#45937f"     # measured, like the next four
HEV_CREAM = "#ece6d0"
COG_RED = "#9b1c24"
CHILDREN_RED = "#b02026"
TRAIN_BLUE = "#1757a6"
TRAIN_YELLOW = "#f2c400"
TAXI_YELLOW = "#f0ca00"   # RAL 1023
GLASS = "#15181a"
GREY = "#8a8d8f"
DARK = "#3b3e40"
WHITE = "#f1f0ea"         # RAL 9016


def _modules(lengths, bogies):
    """Bodies of a low-floor tram. bogies: distance of each body's own bogie from its front end, or None if it hangs.

    A body with one bogie follows the direction of the track there: its guides lie at the two axles.
    """
    out, at = [], 0.0
    for length, bogie in zip(lengths, bogies):
        guides = None if bogie is None else (round(at + bogie - 0.9, 2), round(at + bogie + 0.9, 2))
        out.append(dict(start=round(at, 2), length=length, guides=guides))
        at += length
    return out


def _train(cars, body, pitch, pivot):
    """Equal cars with two bogies each. pitch: from car to car, pivot: from bogie to bogie."""
    side = (body - pivot) / 2
    return [dict(start=round(i * pitch, 2), length=body, guides=(round(i * pitch + side, 2), round(i * pitch + body - side, 2)))
            for i in range(cars)]


def _jacobs(overhang, end, middle):
    """Three bodies on four bogies, the two inner bogies under the joints."""
    a, b, c, d = overhang, overhang + end, overhang + end + middle, overhang + 2 * end + middle
    return [dict(start=0.0, length=round(b, 2), guides=(a, round(b, 2))),
            dict(start=round(b, 2), length=middle, guides=(round(b, 2), round(c, 2))),
            dict(start=round(c, 2), length=round(b, 2), guides=(round(c, 2), round(d, 2)))]


def _linked(overhang, pivot, cars):
    """Equal cars that share the bogies between them."""
    cuts = [0.0] + [round(overhang + i * pivot, 2) for i in range(1, cars)] + [round(2 * overhang + cars * pivot, 2)]
    return [dict(start=a, length=round(b - a, 2), guides=(round(overhang + i * pivot, 2), round(overhang + (i + 1) * pivot, 2)))
            for i, (a, b) in enumerate(zip(cuts[:-1], cuts[1:]))]


def _double_deck(end, middle, cars, overhang, front_overhang):
    """KISS: every car has its own two bogies, `overhang` from the joints."""
    out, at = [], 0.0
    for i in range(cars):
        length = middle if 0 < i < cars - 1 else end
        a = front_overhang if i == 0 else overhang
        b = front_overhang if i == cars - 1 else overhang
        out.append(dict(start=round(at, 2), length=length, guides=(round(at + a, 2), round(at + length - b, 2))))
        at += length
    return out


def _solo(length, front_axle, wheelbase):
    return [dict(start=0.0, length=length, guides=(front_axle, round(front_axle + wheelbase, 2)))]


def _artic(length, front_axle, wheelbase, second):
    """Articulated bus. second: distance from the second to the third axle; the joint is 1.9 m behind the second."""
    b = front_axle + wheelbase
    joint = round(b + 1.9, 2)
    return [dict(start=0.0, length=joint, guides=(front_axle, round(b, 2))),
            dict(start=joint, length=round(length - joint, 2), guides=(joint, round(b + second, 2)))]


def _type(name, mode, floor, length, width, height, bodies, doors, colours, fleet=None, built=None, cabs=1):
    return dict(name=name, mode=mode, floor=floor, length=length, width=width, height=height, bodies=bodies, doors=doors,
                colours=colours, fleet=fleet, built=built, cabs=cabs)


_TRAM = dict(body=TRAM_YELLOW, windows=GLASS, roof=GREY, skirt=DARK)
_TW6000 = dict(_TRAM, body=OLD_TRAM_YELLOW)
_OLD_TRAM = dict(_TW6000, upper=WHITE)
_BUS = dict(body=BUS_BLUE, windows=GLASS, roof=BUS_BLUE, skirt=BUS_BLUE)
_TROLLEY = dict(body=TROLLEY_RED, windows=GLASS, roof=TROLLEY_RED, skirt=TROLLEY_RED)

# height is without the current collector; doors = doorways per side and vehicle; fleet = number owned (cars for T5C5)
TYPES = {
    # ---- trams
    "combino": _type("Siemens Combino Supra NF12B", MODE_TRAM, LOW, 53.99, 2.40, 3.56,
                     _modules([9.80, 8.60, 8.60, 8.60, 8.59, 9.80], [5.50, 4.30, 4.30, 4.30, 4.30, 4.30]), 8, _TRAM,
                     39, "2006-2007", cabs=2),
    "caf5": _type("CAF Urbos 3, 5 modules", MODE_TRAM, LOW, 34.17, 2.40, 3.60,
                  _modules([8.22, 6.86, 4.01, 6.86, 8.22], [5.00, None, 2.00, None, 3.22]), 6, _TRAM,
                  102, "2015-2026", cabs=2),
    "caf9": _type("CAF Urbos 3, 9 modules", MODE_TRAM, LOW, 55.90, 2.40, 3.60,
                  _modules([8.22, 6.86, 4.01, 6.86, 4.00, 6.86, 4.01, 6.86, 8.22],
                           [5.00, None, 2.00, None, 2.00, None, 2.00, None, 3.22]), 10, _TRAM, 19, "2015-2026", cabs=2),
    "csmg": _type("Ganz CSMG-2", MODE_TRAM, HIGH, 26.90, 2.30, 3.10, _jacobs(3.00, 7.20, 6.50), 5, _OLD_TRAM,
                  36, "1967-1977", cabs=2),
    "kcsv7": _type("Ganz KCSV-7", MODE_TRAM, HIGH, 26.90, 2.30, 3.10, _jacobs(3.00, 7.20, 6.50), 5, _OLD_TRAM,
                   30, "1967-1971, rebuilt 1997-1999", cabs=2),
    "tw6000": _type("Duewag TW 6000", MODE_TRAM, HIGH, 28.28, 2.40, 3.31, _jacobs(2.94, 8.00, 6.40), 5, _TW6000,
                    71, "1975-1985", cabs=2),
    "t5c5_2": _type("CKD-BKV Tatra T5C5K2, 2 cars", MODE_TRAM, HIGH, 30.34, 2.50, 3.14, _train(2, 14.70, 15.64, 6.70), 6,
                    _OLD_TRAM, 314, "1978-1984, rebuilt 2002-2023", cabs=2),
    "t5c5_3": _type("CKD-BKV Tatra T5C5K2, 3 cars", MODE_TRAM, HIGH, 45.98, 2.50, 3.14, _train(3, 14.70, 15.64, 6.70), 9,
                    _OLD_TRAM, 314, "1978-1984, rebuilt 2002-2023", cabs=2),
    # ---- other railways
    "sgp": _type("SGP cogwheel train, motor car below and trailer above", MODE_COG, HIGH, 28.60, 2.60, 3.40,
                 _train(2, 13.90, 14.70, 7.50), 4, dict(body=COG_RED, upper=HEV_CREAM, windows=GLASS, roof=GREY, skirt=DARK),
                 7, "1973", cabs=2),
    "mxa": _type("LEW MXA, two 3-car units", MODE_HEV, HIGH, 106.60, 2.88, 3.30, _train(6, 17.55, 17.81, 9.80), 18,
                 dict(body=HEV_GREEN, windows=GLASS, roof=GREY, skirt=DARK, band=HEV_CREAM), 75, "1975-1983", cabs=2),
    "mx": _type("LEW MX, two 3-car units", MODE_HEV, HIGH, 106.60, 2.88, 3.30, _train(6, 17.55, 17.81, 9.80), 18,
                dict(body=HEV_GREEN, windows=GLASS, roof=GREY, skirt=DARK, band=HEV_CREAM), 16, "1971", cabs=2),
    "siklo": _type("Castle Hill funicular car", MODE_FUNICULAR, HIGH, 6.60, 2.40, 3.30, _solo(6.60, 1.6, 3.4), 3,
                   dict(body="#5a2a1c", windows=GLASS, roof="#c9bfa4", skirt=DARK, band="#d9c9a0"), 2, "1986", cabs=2),
    "children": _type("Mk45 diesel engine with four coaches, 760 mm gauge", MODE_CHILDREN, HIGH, 57.40, 2.30, 3.10,
                      _train(5, 10.80, 11.65, 6.60), 8, dict(body=CHILDREN_RED, upper=HEV_CREAM, windows=GLASS, roof=GREY, skirt=DARK, band="#3a78b5"),
                      6, "1973", cabs=1),
    "flirt": _type("Stadler FLIRT, MAV class 415", MODE_TRAIN, LOW, 74.08, 2.88, 4.28, _linked(6.29, 15.375, 4), 4,
                   dict(body=TRAIN_BLUE, upper=WHITE, windows=GLASS, roof=GREY, skirt=DARK, doors=TRAIN_YELLOW), None, "2006-2015", cabs=2),
    "kiss": _type("Stadler KISS, MAV class 815", MODE_TRAIN, LOW, 155.88, 2.80, 4.60, _double_deck(26.34, 25.80, 6, 3.20, 5.30), 6,
                  dict(body=TRAIN_BLUE, upper=WHITE, windows=GLASS, roof=GREY, skirt=DARK, doors=TRAIN_YELLOW), 40, "2020-2022", cabs=2),
    # ---- trolleybuses
    "trollino12": _type("Solaris Trollino 12", MODE_TROLLEY, LOW, 12.00, 2.55, 3.45, _solo(12.00, 2.70, 5.90), 3, _TROLLEY,
                        63, "2004-2023"),
    "trollino18": _type("Solaris Trollino 18", MODE_TROLLEY, LOW, 18.00, 2.55, 3.45, _artic(18.00, 2.70, 5.13, 6.77), 4,
                        _TROLLEY, 66, "2015-2023"),
    "ik280t": _type("Ikarus 280.94T", MODE_TROLLEY, HIGH, 16.50, 2.50, 3.46, _artic(16.50, 2.55, 5.40, 6.20), 4,
                    dict(_TROLLEY, roof=WHITE, doors="#b9bcc0"), 8, "1987-1989"),
    "ik412t": _type("Ikarus 412.81T", MODE_TROLLEY, LOW, 11.88, 2.50, 3.40, _solo(11.88, 2.65, 6.23), 3,
                    dict(_TROLLEY, roof=WHITE, upper=WHITE), 2, "2002"),
    # ---- buses
    "byd12": _type("BYD eBus B12", MODE_BUS, LOW, 12.20, 2.55, 3.30, _solo(12.20, 2.80, 5.90), 3, _BUS, 58, "2025-2026"),
    "byd19": _type("BYD eBus B19", MODE_BUS, LOW, 18.75, 2.55, 3.30, _artic(18.75, 2.80, 5.90, 6.60), 4, _BUS, 24, "2025-2026"),
    "citaro": _type("Mercedes-Benz Citaro O530", MODE_BUS, LOW, 11.95, 2.55, 3.08, _solo(11.95, 2.71, 5.85), 3, _BUS,
                    55, "2000-2009"),
    "citaro_g": _type("Mercedes-Benz Citaro G", MODE_BUS, LOW, 17.94, 2.55, 3.08, _artic(17.94, 2.71, 5.85, 5.99), 4, _BUS,
                      54, "2000-2014"),
    "c2": _type("Mercedes-Benz Citaro C2", MODE_BUS, LOW, 12.14, 2.55, 3.12, _solo(12.14, 2.81, 5.90), 3, _BUS, 12, "2013-2018"),
    "c2g": _type("Mercedes-Benz Citaro C2 G", MODE_BUS, LOW, 18.13, 2.55, 3.12, _artic(18.13, 2.81, 5.90, 5.99), 4, _BUS,
                 142, "2025-2026"),
    "c2k": _type("Mercedes-Benz Citaro C2 K", MODE_BUS, LOW, 10.63, 2.55, 3.12, _solo(10.63, 2.81, 4.40), 2, _BUS, 65, "2025-2026"),
    "conecto": _type("Mercedes-Benz Conecto", MODE_BUS, LOW, 12.10, 2.55, 3.10, _solo(12.10, 2.80, 5.90), 3, _BUS, 201, "2015-2022"),
    "conecto_g": _type("Mercedes-Benz Conecto G", MODE_BUS, LOW, 18.00, 2.55, 3.10, _artic(18.00, 2.80, 5.90, 5.99), 4, _BUS,
                       145, "2015-2022"),
    "man12": _type("MAN Lion's City 12", MODE_BUS, LOW, 12.19, 2.55, 3.10, _solo(12.19, 2.77, 6.01), 3, _BUS, 272, "2015-2026"),
    "man18": _type("MAN Lion's City 18", MODE_BUS, LOW, 18.06, 2.55, 3.10, _artic(18.06, 2.77, 5.20, 6.77), 4, _BUS,
                   107, "2023-2026"),
    "volvo12": _type("Volvo 7700", MODE_BUS, LOW, 12.00, 2.55, 3.10, _solo(12.00, 2.70, 5.95), 3, _BUS, 35, "2001-2006"),
    "volvo18": _type("Volvo 7700A", MODE_BUS, LOW, 17.94, 2.55, 3.10, _artic(17.94, 2.70, 5.20, 6.80), 4, _BUS, 81, "2004-2006"),
    "volvo7900a": _type("Volvo 7900A", MODE_BUS, LOW, 17.94, 2.55, 3.20, _artic(17.94, 2.70, 5.20, 6.80), 4, _BUS, 30, "2013-2014"),
    "vanhool": _type("Van Hool newA330 CNG", MODE_BUS, LOW, 12.00, 2.55, 3.38, _solo(12.00, 2.70, 5.79), 3, _BUS, 37, "2004-2008"),
    "vanhool_g": _type("Van Hool newAG300", MODE_BUS, LOW, 17.94, 2.55, 3.10, _artic(17.94, 2.70, 5.45, 6.70), 4, _BUS, 37, "2004-2007"),
    "modulo12": _type("Modulo M108d and Ikarus V127", MODE_BUS, LOW, 12.00, 2.55, 3.05, _solo(12.00, 2.70, 5.90), 3, _BUS, 64, "2014-2016"),
    "modulo18": _type("Modulo M168d", MODE_BUS, LOW, 18.09, 2.55, 3.20, _artic(18.09, 2.70, 5.85, 6.47), 4, _BUS, 21, "2017-2018"),
    "medio": _type("Modulo Medio Electric", MODE_BUS, LOW, 8.00, 2.40, 3.10, _solo(8.00, 2.10, 3.90), 2, _BUS, 6, "2015-2016"),
    "atak": _type("Karsan Atak", MODE_BUS, LOW, 8.15, 2.44, 3.01, _solo(8.15, 1.90, 4.58), 2, _BUS, 15, "2014-2015"),
}

# Yellow by law since 2013. No timetable: taxis are left to the traffic part of the game. The models are examples.
TAXI = dict(paint=TAXI_YELLOW, length=(4.4, 4.9), width=1.80, height=(1.45, 1.65),
            examples=["Toyota Prius+", "Toyota Corolla", "Skoda Octavia", "Volkswagen Touran", "Volkswagen Passat"])

# (mode, line) -> types in use on a weekday, the most common first
_T2, _T3 = "t5c5_2", "t5c5_3"
LINES = {MODE_TRAM: {
    "1": ["caf9", "combino", _T3], "1A": [_T3], "2": ["kcsv7", "csmg"], "2B": ["kcsv7"], "3": ["caf5"], "4": ["combino"],
    "6": ["combino"], "12": [_T2], "12A": [_T2], "14": [_T2, "caf5"], "17": ["caf5", _T2], "19": ["caf5", _T2],
    "23": ["kcsv7"], "24": ["tw6000", "kcsv7"], "28": ["tw6000", _T2], "28A": ["tw6000", _T2], "37": ["tw6000", _T2],
    "37A": ["tw6000", _T2], "41": [_T2, "csmg", "caf5"], "42": ["caf5"], "47": ["csmg"], "48": ["csmg"], "49": ["csmg"],
    "50": ["caf5"], "51": ["tw6000"], "51A": ["tw6000", "caf5"], "52": ["tw6000"], "56": [_T2, "caf5"], "56A": [_T2, "caf5"],
    "59": [_T2], "59A": [_T2], "59B": [_T2], "61": [_T2, "caf5"], "62": ["tw6000"], "62A": ["tw6000"], "69": ["tw6000", "caf5"],
}, MODE_COG: {"60": ["sgp"]}, MODE_HEV: {
    "H5": ["mxa"], "H6": ["mx", "mxa"], "H7": ["mxa"], "H8": ["mxa"], "H9": ["mxa"],
}, MODE_FUNICULAR: {"Sikló": ["siklo"]}, MODE_CHILDREN: {"Gyermekvasút": ["children"]}, MODE_TROLLEY: {
    "70": ["trollino12"], "72": ["trollino18"], "73": ["trollino12"], "74": ["trollino12"], "75": ["trollino18", "ik280t"],
    "76": ["trollino12", "trollino18"], "77": ["trollino12", "trollino18"], "78": ["trollino12", "ik412t"],
    "79": ["trollino12"], "80": ["trollino18", "ik280t"], "81": ["trollino12"], "82": ["trollino12", "trollino18"],
    "83": ["trollino12"], "972": ["trollino12"], "980": ["trollino12", "trollino18"],
}, MODE_BUS: {
    "5": ["citaro_g", "conecto_g"], "7": ["volvo18", "modulo18", "conecto_g"], "7E": ["volvo18", "modulo18", "conecto_g"],
    "8E": ["byd19", "c2g"], "9": ["volvo18", "modulo18", "conecto_g"], "11": ["citaro", "conecto"], "15": ["c2k"],
    "16": ["atak", "medio"], "16A": ["atak", "medio"], "20E": ["man18"], "21": ["modulo12", "conecto"], "22A": ["man12"],
    "26": ["citaro", "conecto"], "27": ["c2k"], "29": ["citaro", "conecto"], "32": ["volvo18", "citaro_g", "conecto_g"], "34": ["citaro_g", "conecto_g"],
    "53": ["byd12", "man12"], "67": ["conecto"], "85": ["volvo18", "vanhool_g", "conecto_g"], "91": ["citaro", "conecto"],
    "95": ["volvo12", "conecto", "vanhool"], "99": ["vanhool", "conecto", "c2"], "100E": ["man18"], "105": ["byd12", "man12"],
    "110": ["byd19", "c2g"], "111": ["citaro", "conecto"], "112": ["byd19", "c2g"], "114": ["man12", "modulo12"],
    "133E": ["c2g", "byd19", "modulo18"], "134": ["man12"], "139": ["byd19", "c2g"], "155": ["modulo12", "citaro", "conecto"],
    "168E": ["conecto_g", "volvo18"], "169E": ["volvo7900a", "conecto_g"], "210": ["byd12", "man12"], "212": ["byd12", "man12"],
    "216": ["conecto"], "221": ["modulo12", "conecto"], "223E": ["citaro_g", "conecto_g"], "291": ["citaro", "conecto"],
    "901": ["modulo12", "volvo12", "citaro", "conecto"], "905": ["citaro", "conecto"], "907": ["man18", "citaro_g", "modulo18"],
    "909": ["citaro", "conecto", "conecto_g"], "914": ["conecto_g", "vanhool_g"], "917": ["citaro", "modulo12"],
    "923": ["conecto"], "934": ["conecto", "conecto_g"],
}}
UNSOURCED_LINES = {"905", "917"}  # the source names no type; filled with the usual types of their garages


def options(mode, line, low_floor=None):
    """Types that run on a line. low_floor: True or False as the timetable says for a trip, None if it does not matter."""
    found = LINES[mode][line]
    if low_floor is not None:
        fits = [k for k in found if TYPES[k]["floor"] == (LOW if low_floor else HIGH)]
        if not fits:
            raise KeyError(f"no {'low' if low_floor else 'high'}-floor type for {mode} {line}")
        found = fits
    return found


STOCK = {"t5c5_2": ("t5c5", 2), "t5c5_3": ("t5c5", 3)}  # these are counted in single cars


def choose(duties):
    """Type of every vehicle of the day. duties: {run: (mode, lines, low_floor)}. Returns {run: type}.

    No type is used more often than the companies own it. So vehicles that can be of one type only choose first. If all types
    of a line are used up, the one with the smallest excess is taken; the caller can see that in the check of the fleet.
    """
    common = {}
    for run, (mode, lines, low_floor) in duties.items():
        sets = [options(mode, line, low_floor) for line in lines]
        common[run] = [k for k in sets[0] if all(k in s for s in sets)] or sets[0]
    out, used = {}, Counter()

    def share(kind):
        stock, cars = STOCK.get(kind, (kind, 1))
        fleet = TYPES[kind]["fleet"]
        return (used[stock] + cars) / fleet if fleet else 0.0

    for run in sorted(duties, key=lambda r: (len(common[r]), r)):
        kinds = common[run]
        turn = zlib.crc32(run.encode()) % len(kinds)
        order = kinds[turn:] + kinds[:turn]
        out[run] = next((k for k in order if share(k) <= 1.0), min(order, key=share))
        stock, cars = STOCK.get(out[run], (out[run], 1))
        used[stock] += cars
    return out


class _Longest(dict):
    def __missing__(self, key):
        self[key] = max(TYPES[k]["length"] for k in LINES[key[0]][key[1]])
        return self[key]


def longest_by_line():
    """Lookup (mode, line) -> length of the longest vehicle on it."""
    return _Longest()


def test():
    for key, t in TYPES.items():
        end = t["bodies"][-1]["start"] + t["bodies"][-1]["length"]
        assert abs(end - t["length"]) < 0.06, (key, end, t["length"])
        for a, b in zip(t["bodies"][:-1], t["bodies"][1:]):
            assert b["start"] >= a["start"] + a["length"] - 0.02, key
    for mode, lines in LINES.items():
        for line, keys in lines.items():
            assert all(TYPES[k]["mode"] == mode for k in keys), (mode, line)
    print(f"transit_vehicles: {len(TYPES)} types, {sum(map(len, LINES.values()))} lines, tests passed")


if __name__ == "__main__":
    test()
