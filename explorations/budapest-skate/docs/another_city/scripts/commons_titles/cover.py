# Which houses of the city stand in the titles (street and number) of the free pictures, and in those of all pictures with coordinates?
import collections, pickle, re, sys
sys.path.insert(0, '/home/user/claude-sandbox/explorations/budapest-skate/pipeline/facades_ref')
import commons as C
C.CACHE = __import__('pathlib').Path('/home/user/budapest-raw/ref/facades/cache')
import houses as H
F = pickle.load(open('/tmp/claude-0/s/116568036333/scratchpad/v6/cc0/commons.pkl', 'rb')); FREE = {'Q6938433', 'Q98592850'}
index = H.osm_index(); print(len({h['id'] for v in index.values() for h in v}), 'houses with an address')
KIND = r'(?:utca|út|tér|tere|körút|rakpart|sor|köz|fasor|park|sétány|lépcső|körönd|udvar|útja|u\.|krt\.?)'
A = re.compile(r'(?P<s>[A-ZÁÉÍÓÖŐÚÜŰ][\wáéíóöőúüűÁÉÍÓÖŐÚÜŰ. -]*?\b' + KIND + r')\s+(?P<n>\d+(?:[-–/]\d+)?(?: ?/?[A-Da-d](?![a-zé-ű]))?)\b')
def addr(t):
    for m in A.finditer(t.replace(',', ', ')):
        s = re.sub(r'\bu\.$', 'utca', re.sub(r'\bkrt\.?$', 'körút', m['s'])).strip(); s = re.sub(r'^Budapest\s+', '', s)
        yield s, m['n'].replace('–', '-').replace(' ', '')
def match(t):
    for a in addr(t):
        h = H.match(a, index)
        if h: return h
free, every = collections.defaultdict(list), collections.defaultdict(list)
for f, e in F.items():
    h = match(e['title'])
    if h:
        every[h['id']].append(f)
        if e['lic'] & FREE: free[h['id']].append(f)
print('free pictures whose title names a house of ours:', sum(map(len, free.values())), '->', len(free), 'houses'); print('all licences (with coordinates, or free):', sum(map(len, every.values())), '->', len(every), 'houses')
pickle.dump((dict(free), dict(every)), open('/tmp/claude-0/s/116568036333/scratchpad/v6/cc0/titles.pkl', 'wb'))
print(collections.Counter(min(len(v), 6) for v in free.values()))
