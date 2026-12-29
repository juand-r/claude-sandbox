# Which of our houses are named (street, number, quarter) in the titles of the pictures of one Commons photographer who writes the address into every title?
import collections, pickle, re, sys, unicodedata, urllib.parse
sys.path.insert(0, '/home/user/claude-sandbox/explorations/budapest-skate/pipeline/facades_ref')
import commons as C
C.CACHE = __import__('pathlib').Path('/home/user/budapest-raw/ref/facades/cache')
import houses as H
T = []
for l in open('g19.tsv', encoding='utf8').read().split('\n')[1:]:
    if l: f, u = l.split('\t'); T.append((f, urllib.parse.unquote(u.strip('<>').split('Special:FilePath/')[-1]).replace('_', ' ')))
index = H.osm_index(); TYPE = r'(utca|út|útja|tér|tere|körút|rakpart|sor|köz|fasor|park|sétány|lépcső|körönd|udvar|dűlő|sugárút)$'
stem = lambda s: re.sub(r'[^a-záéíóöőúüű0-9]', '', re.sub(TYPE, '', s.lower().strip()))
by = collections.defaultdict(dict)
for (s, n), hs in index.items():
    for h in hs: by[stem(s), n][h['id']] = h
PLACES = 'Lipótváros Belváros Belváros-Lipótváros Terézváros Erzsébetváros Józsefváros Ferencváros Kőbánya Újbuda Zugló Angyalföld Újlipótváros Vizafogó Óbuda Víziváros Várnegyed Tabán Krisztinaváros Gellérthegy Lágymányos Kelenföld Rózsadomb Pasarét Törökvész Zugliget Svábhegy Hegyvidék Németvölgy Orbánhegy Farkasrét Sasad Sashegy Őrmező Albertfalva Budafok Kelenvölgy Istvánmező Törökőr Alsórákos Rákosfalva Herminamező Nagyzugló Kiszugló Városliget Népliget Laposdűlő Békásmegyer Csillaghegy Rómaifürdő Aquincum Budapest Margit-sziget Országút Felhévíz Rézmál Vérhalom Szemlőhegy Ferenchegy Kurucles Budakeszierdő Hűvösvölgy Pesthidegkút Csatárka Szépvölgy Remetehegy Testvérhegy Mátyáshegy Táborhegy Kaszásdűlő Újlak Filatorigát Kővár Mocsáros Budaújlak Széphalom Spanyolrét Gazdagrét Hosszúrét Madárhegy Kamaraerdő Dobogó Kelenföldi Infopark Nádorkert Szentimreváros Kissvábhegy Istenhegy Virányos Kútvölgy Jánoshegy Széchenyihegy Csillebérc Mártonhegy Magasút Krisztinaváros Ókerület Kispest'.split()
place = re.compile(r'(?:19|20)\d\d[ ,]+(?:' + '|'.join(sorted(set(PLACES), key=len, reverse=True)) + r')\b|Budapest')
STREET = [r'(?P<s>[A-ZÁÉÍÓÖŐÚÜŰ][\w.\- ]*?)[ -]?(?:Straße|straße|Strasse|strasse|Street|Platz|platz|Square|Road|Boulevard|boulevard|Ring|ring|Avenue|Allee|allee|Gasse|gasse|Kai|kai|Weg|weg|Quay|Treppe|Reihe|utca|út|tér|tere|körút|rakpart|sor|köz|fasor|útja)\s+(?P<n>\d+(?:[-–/]\d+)?(?: ?/?[A-Da-d](?![\wáéíóöőúüű]))?)',
          r'(?P<n>\d+(?:[-–/]\d+)?(?: ?/?[A-D](?![\wáéíóöőúüű]))?)\s+(?P<s>[A-ZÁÉÍÓÖŐÚÜŰ][\w.\- ]*?)\s(?:Street|street|Square|Road|Boulevard|Avenue|utca|út|tér|körút)']
got, named, seen = collections.defaultdict(list), 0, 0
for f, t in T:
    if not place.search(t): continue
    seen += 1; m = next((x for x in (re.search(p, t) for p in STREET) if x), None)
    if not m: continue
    named += 1; k = stem(m['s'].split(',')[-1]); hs = {}
    for n in H.numbers(m['n'].replace('–', '-').replace(' ', '')): hs.update(by.get((k, n), {}))
    if hs: got[max(hs.values(), key=lambda h: h['geom'].area)['id']].append(t)
print(len(T), 'pictures,', seen, 'in Budapest by their title,', named, 'with street and number,', sum(map(len, got.values())), 'matched ->', len(got), 'different houses of ours')
pickle.dump(dict(got), open('g19.pkl', 'wb')); old = pickle.load(open('titles.pkl', 'rb'))[1]; print('new against the pictures counted before:', len(set(got) - set(old)))
import random; random.seed(2)
for k in random.sample(sorted(got), 30): print(k, len(got[k]), got[k][0])
