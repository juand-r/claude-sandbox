"""Checks that the photographs belong to the house (quarter in the title, place of the camera) and picks the best two of each house.   choose.py -> list.json"""
import collections, json, pickle, random, re, sys
import numpy as np, pyproj, shapely
B = '/tmp/claude-0/s/116568036333/scratchpad/v6/'; sys.argv = ['x']
g = pickle.load(open(B + 'read/geo.pkl', 'rb')); houses, Q = g['houses'], g['Q']; c = pickle.load(open(B + 'read/cand.pkl', 'rb')); cand, seen = c['cand'], c['seen']
exec(open(B + 'read/prepare.py').read().split("F = pickle.load")[0].split('FIRST = 2016')[1])             # DETAIL, FRONT, OLD
F = pickle.load(open(B + 'cc0/commons.pkl', 'rb')); cam = {e['title']: (e['lon'], e['lat']) for e in F.values() if e.get('lat')}
T = pyproj.Transformer.from_crs(4326, '+proj=tmerc +lat_0=47.4979 +lon_0=19.0402 +k=1 +x_0=0 +y_0=0 +ellps=WGS84', always_xy=True)
same = collections.defaultdict(list)
for h in houses.values():
    for s, n in h['addresses']: same[re.sub(r'\W', '', s.lower()), n.lower()].append(h['geom'].centroid)
names = sorted(Q, key=len, reverse=True); ALIAS = {'belváros-lipótváros': ['belváros', 'lipótváros'], 'várnegyed': ['vár', 'várnegyed', 'budai vár'], 'víziváros': ['víziváros']}
quarter = re.compile(r'\b(?:19|20)\d\d[ ,]+(' + '|'.join(re.escape(x) for x in names + list(ALIAS)) + r')\b', re.I)
why = collections.Counter()
def belongs(h, t, how):
    p = houses[h]['geom'].centroid
    if t in cam:
        d = np.hypot(*(np.array(T.transform(*cam[t])) - (p.x, p.y))); ok = d < 200; why['camera ' + ('near' if ok else 'far')] += 1; return ok
    m = quarter.search(t)
    if m:
        k = m[1].lower(); gs = [x for n in ALIAS.get(k, [k]) for x in Q.get(n, [])]
        if gs:
            d = min(shapely.distance(x, p) for x in gs); ok = d < 250; why['quarter ' + ('right' if ok else 'wrong')] += 1; return ok
    if how == 'category': why['category'] += 1; return True
    pts = [q for s, n in houses[h]['addresses'] for q in same[re.sub(r'\W', '', s.lower()), n.lower()]]
    ok = max((p.distance(q) for q in pts), default=0) < 200; why['only one such address' if ok else 'several such addresses'] += 1; return ok
def score(t, y):
    rest = re.sub(r'.*?\d+(?:[-–/]\d+)?\s?/?[A-Da-d]?\b', '', t, count=1); rest = re.sub(r'(19|20)\d\d|budapest|\.jpe?g|\d+|[^\w]', '', rest, flags=re.I)
    return 10 * bool(DETAIL.search(t)) - 2 * bool(FRONT.search(t)) - (1.5 if len(rest) < 16 else 0) + 0.3 * (2026 - y)
def best(h):
    ts = [(score(t, y), t, y) for t, (y, how) in cand[h].items() if belongs(h, t, how)]; ts.sort()
    front = [x for x in ts if x[0] < 8]; return front[:2] if front else ts[:1], bool(front)
out = []; parts = 0
for h in cand:
    if h in seen or h not in houses: continue
    ts, ok = best(h)
    if not ts: continue
    parts += not ok; out.append(dict(id=h, photos=[[t, y] for _, t, y in ts], front=ok))
print('unread houses with a photograph that belongs to them:', len(out), 'of which only details:', parts); print(why)
random.seed(5); old = [h for h in cand if h in seen and h in houses]; random.shuffle(old); n = 0
for h in old:
    ts, ok = best(h)
    if ts and ok and n < 110: out.append(dict(id=h, photos=[[t, y] for _, t, y in ts], front=True, check=True)); n += 1
for o in out:
    p = houses[o['id']]['geom'].centroid; o['xy'] = [round(p.x, 1), round(p.y, 1)]; a = houses[o['id']]['addresses']; o['address'] = ' '.join(a[0]) if a else '?'; o['levels'] = houses[o['id']]['tags'].get('building:levels'); o['name'] = houses[o['id']]['tags'].get('name')
print('with the hidden ones:', len(out), '; pictures:', sum(len(o['photos']) for o in out)); y = [o['photos'][0][1] for o in out]; print('year of the first picture:', sorted(collections.Counter(y).items()))
d = np.hypot(*(np.array([o['xy'] for o in out]) - (1060, -60)).T); print('within 1.6 km of Deák tér:', (d < 1600).sum(), '; 3 km:', (d < 3000).sum())
json.dump(out, open(B + 'read/list.json', 'w'), ensure_ascii=False)
for o in random.sample(out, 12): print(o['address'], o['photos'], o['front'])
