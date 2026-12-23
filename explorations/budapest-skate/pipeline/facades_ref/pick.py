"""Chooses, for a house category, the pictures that most likely show the whole street front."""
import re

GOOD = re.compile(r"fassade|facade|façade|homlokzat|front view|lakóépület|street view|street side|utcafront", re.I)
# words of details, inner views, plaques, people, old photographs, long views
BAD = re.compile(
    r"eingang|entrance|bejárat|kapu|gate|tor\b|\btür|\bdoor|ajtó|portal|fenster|window|ablak|balkon|balcon|erkély|balust|relief|"
    r"dombor|stuck|stuk|detail|részlet|kopf|\bhead|fej\b|giebel|gable|orom|hof\b|court|udvar|treppe|stair|lépcs|innen|interior|"
    r"belső|inside|tafel|plaque|tábla|commemorat|emlék|memorial|statue|szobor|skulpt|sculpt|figur|dach|roof|tető|laube|"
    r"access|körfolyos|corridor|folyos|lampe|lamp|lift|aufzug|elevator|mosaik|mosaic|mozaik|fries|frieze|kapitell|capital|"
    r"säule|column|oszlop|logo|sign\b|schild|cégér|laden|shop|bolt|üzlet|erdgeschoss|ground floor|földszint|\d ?st\.|stock|emelet|"
    r"floor|fortepan|postcard|képeslap|19[0-7]\d|18\d\d|gitter|zaun|fence|kerítés|geländer|railing|keller|cellar|pince|"
    r"wappen|címer|coat of arms|inschrift|felirat|kachel|tile|csempe|decke|ceiling|mennyezet|flur|foyer|nacht|night|éjjel|éjszaka|"
    r"budapest ?100|konzert|concert|ausstellung|exhib|kiállít|blick von|view from|kilátás|lünette|konsole|sims|párkány|"
    r"urne|vase|maske|mask|adler|löwe|lion|oroszl|engel|angel|putt|wand\b|wall\b|graffit|mural|motor|bicyc|fahrr|demolit|bont|"
    r"construct|építés|umbau|felújít|renov|gerüst|scaff|erker|eckturm|tower|torony|kuppel|dome|kupola|büste|bust|garland|sgraffito", re.I)
ECKE = re.compile(r"ecke|corner|sarok", re.I)


def score(name):
    s = 0.0
    if not name.lower().endswith((".jpg", ".jpeg")):
        return -99.0
    if GOOD.search(name):
        s += 3
    s -= 2.5 * len(set(m.lower() for m in BAD.findall(name)))
    if ECKE.search(name):
        s -= 0.5
    if re.search(r"20[12]\d", name):
        s += 0.7
    s -= len(name) / 150
    return s


def best(files, n=1):
    return sorted((f for f in files if score(f) > -4), key=score, reverse=True)[:n]
