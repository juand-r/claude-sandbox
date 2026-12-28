"""Which houses are still to be read from photographs, and which photographs show them best: newest front view first, nothing before 2016.   prepare.py  ->  list.json"""
import collections, json, pickle, re, sys
import numpy as np, pyproj, shapely
sys.path.insert(0, '/home/user/claude-sandbox/explorations/budapest-skate/pipeline/facades_ref'); sys.path.insert(1, '/home/user/claude-sandbox/explorations/budapest-skate/pipeline')
import commons as C
RAWC = __import__('pathlib').Path('/home/user/budapest-raw/ref/facades/cache'); C.CACHE = RAWC
import houses as H
B = '/tmp/claude-0/s/116568036333/scratchpad/v6/'; FIRST = 2016
DETAIL = re.compile(r"\btor\b|tür|lamp|detail|részlet|relief|fenster|gate|door|court|stair|treppe|\bhof\b|interior|innen|belső|plaque|tafel|tábla|kapu|udvar|lépcső|statue|skulptur|szob|sculpt|balkon|balcon|erkély|erker|mosaic|mosaik|mozaik|sign|schild|logo|dach|roof|turm|kupol|kuppel|room|bar\b|hall|ceiling|window|ablak|portal|atlant|karyat|kariat|wappen|címer|giebel|capital|kapitell|"
                    r"inscription|felirat|shop|bolt|étter|restaurant|caf|kopf|mask|maszk|lünette|korridor|laubengang|laubengäng|durchgang|átjáró|aufzug|lift|uhr\b|óra|boden|stuck|gitter|geländer|rács|kron|leuchter|zaun|kerítés|spielplatz|sportplatz|parkplatz|baum|fa\b|brunnen|kút|wandgemälde|mural|freskó|fresco|sgraffit|zeichen|ausstellung|säule|oszlop|pfeiler|vase|löwe|\bst\. |stock|emelet|keller|pince|passage|passzázs|bejárat|eingang|entrance|garten|kert|ausgang|briefkasten|glocke|klingel|vitrin|kirakat|event|konzert|demonstr|tram|bus|villamos|metro|car\b|auto\b|decke|raum\b|saal\b|flora|garage|blume|pflanz|möbel|tisch|stuhl|sessel|gemälde|bücher|computer|küche|konyha|toilet|wc\b|kamin|kályha|ofen|plan\b|térkép|map\b|poster|plakat|büste|grab|sír\b|flag|zászló|fahne|pult|kasse|speise|essen|torte", re.I)
FRONT = re.compile(r"fassade|facade|façade|homlokzat|ecke|sarok|corner|gesamt|building|épület|\b[NOSW]{1,2}\b|mitte", re.I)
OLD = re.compile(r"fortepan|postcard|képeslap|klösz|archiv|1[89]\d\d (?!-)|old photo", re.I)
F = pickle.load(open(B + 'cc0/commons.pkl', 'rb')); by_title = {e['title']: e for e in F.values()}
DN = {l.split('\t')[0].strip('<>'): l.split('\t')[1][:4] for l in open(B + 'cc0/namedate.tsv').read().split('\n')[1:] if l}
date_of = {}
for k, e in F.items():
    d = e.get('date') or DN.get(k.strip('<>'));
    if d: date_of[e['title']] = int(d[:4])
def year(t):
    if t in date_of: return date_of[t]
    m = [int(v) for v in re.findall(r'(?<!\d)(20[012]\d)(?!\d)', t)]; return m[-1] if m else 0
index = H.osm_index(); houses = {h['id']: h for v in index.values() for h in v}; print(len(houses), 'houses with an address')
T = pyproj.Transformer.from_crs(4326, '+proj=tmerc +lat_0=47.4979 +lon_0=19.0402 +k=1 +x_0=0 +y_0=0 +ellps=WGS84', always_xy=True)
g0 = next(iter(houses.values())); print('entry:', {k: (v if not hasattr(v, 'area') else v.centroid.wkt) for k, v in g0.items()})
import buildings_shape
Q = collections.defaultdict(list)
for q in buildings_shape.quarters(): Q[q['name'].lower()].append(q['geom'])
print(len(Q), 'quarters', list(Q)[:60])
pickle.dump(dict(houses=houses, Q=dict(Q)), open(B + 'read/geo.pkl', 'wb'))
cand = collections.defaultdict(dict)
def add(h, t, how):
    y = year(t)
    if y >= FIRST and not OLD.search(t) and t not in cand[h]: cand[h][t] = (y, how)
for r in json.load(open(RAWC.parent / 'houses.json')):
    if r['osm']:
        for t in r['files']: add(r['osm'], t, 'category')
g19 = pickle.load(open(B + 'cc0/g19.pkl', 'rb'))
for h, ts in g19.items():
    for t in ts: add(h, t, 'title')
for h, ks in pickle.load(open(B + 'cc0/titles.pkl', 'rb'))[1].items():
    for k in ks: add(h, F[k]['title'], 'title')
seen = {l.split('|')[0] for l in open('/home/user/claude-sandbox/explorations/budapest-skate/pipeline/facades_ref/seen_colours.txt', encoding='utf8') if l[:1] in 'wr'}
print('houses with a photograph since 2016:', len(cand), '; not read yet:', sum(h not in seen for h in cand if cand[h]))
pickle.dump(dict(cand=dict(cand), seen=seen), open(B + 'read/cand.pkl', 'wb'))
