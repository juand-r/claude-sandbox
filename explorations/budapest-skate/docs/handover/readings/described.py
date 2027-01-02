"""Puts the readings of the houses into one table for the repository: pipeline/facades_ref/houses_described.txt.
  described.py <out file>      reads v6/read (batches 0 to 5) and v6/read26 (batch 6: houses that were read last week from old photographs, read again from newer ones); batch 6 wins
Makers and licences come from the lists of Wikimedia Commons in v6/cc0 (files.tsv, author.tsv, lic.tsv); where these do not know a title (no place in the photograph), the fields stay empty and are counted."""
import collections, csv, json, pathlib, re, sys
from urllib.parse import unquote
S = pathlib.Path('/tmp/claude-0/s/116568036333/scratchpad/v6'); sys.path.insert(0, str(S / 'read'))
import orders
LIC = {'Q18199165': 'CC BY-SA 4.0', 'Q14946043': 'CC BY-SA 3.0', 'Q42716613': 'CC BY-SA 3.0 DE', 'Q6938433': 'CC0', 'Q20007257': 'CC BY 4.0', 'Q14947546': 'CC BY 3.0', 'Q19125117': 'CC BY 2.0', 'Q19068220': 'CC BY-SA 2.0', 'Q50829104': 'GFDL', 'Q19113751': 'CC BY-SA 2.5',
       'Q47001652': 'CC BY-SA 1.0', 'Q98592850': 'public domain', 'Q18810333': 'CC BY 2.5', 'Q26921686': 'GFDL 1.2'}
# Houses that read26/README.md asks for although list.json does not hold them: number of the line -> the house
EXTRA = {999: {'id': 'w385408527', 'address': 'Kossuth Lajos utca 2', 'photos': [['Budapest, Paris Passage and house 2 Kossuth Lajos utca.jpg', 2024]]}}
BEST = ['CC0', 'public domain', 'CC BY 4.0', 'CC BY 3.0', 'CC BY 2.5', 'CC BY 2.0', 'CC BY-SA 4.0', 'CC BY-SA 3.0', 'CC BY-SA 3.0 DE', 'CC BY-SA 2.5', 'CC BY-SA 2.0', 'CC BY-SA 1.0', 'GFDL', 'GFDL 1.2']


def rows(name):
    with open(S / 'cc0' / name, encoding='utf8', newline='') as f:
        r = csv.reader(f, delimiter='\t'); next(r); yield from r


def commons():
    title = {m: unquote(u.strip('<>').split('Special:FilePath/')[1]).replace('_', ' ') for m, u, *_ in rows('files.tsv')}
    maker, lic = {}, collections.defaultdict(set)
    for m, n in rows('author.tsv'): maker.setdefault(title.get(m), n.strip('"'))
    for m, q in rows('lic.tsv'): lic[title.get(m)].add(LIC.get(q.rstrip('>').split('/')[-1], '?'))
    for f in sorted((S / 'cc0' / 'more').glob('*.tsv')):              # licences.py: the ones without a place
        with open(f, encoding='utf8', newline='') as g:
            r = csv.reader(g, delimiter='\t'); next(r)
            for u, n, q in r: k = unquote(u.strip('<>').split('Special:FilePath/')[1]).replace('_', ' '); maker.setdefault(k, n.strip('"')); lic[k] |= {LIC.get(q.rstrip('>').split('/')[-1], '?')} if q else set()
    return maker, {t: min(v, key=lambda x: BEST.index(x) if x in BEST else 99) for t, v in lic.items() if v}


def main(out):
    maker, lic = commons(); table, unknown, none = {}, [], 0
    for folder, batches in ((S / 'read', range(6)), (S / 'read26', [6])):
        houses = json.load(open(folder / 'list.json'))
        for k in batches:
            rows_, bad = orders.read(folder / f'out_{k}.tsv')
            if bad: raise SystemExit(f'{folder.name}/out_{k}.tsv: {bad[:5]}')
            for i, (label, storeys, sure, words) in rows_.items():
                if label == 'x': none += 1; continue
                if i >= len(houses) and i not in EXTRA: raise SystemExit(f'{folder.name}: there is no house {i}')
                h = houses[i] if i < len(houses) else EXTRA[i]; t, year = max(h['photos'], key=lambda p: p[1]); t = t.replace('_', ' ')
                if t not in lic: unknown.append(t)
                table[h['id']] = '|'.join(str(v).replace('|', '/') for v in (h['id'], label, storeys, sure, year, h['address'], words, t, maker.get(t, ''), lic.get(t, '')))
    head = '# building of OSM|style and colour letter, accent (docs/sources/facades.md)|storeys, - : not counted|3 sure, 2 probable, 1 a guess|year of the photograph|address|what the eye saw, in words|title of the photograph on Wikimedia Commons|its maker|its licence.   The photographs were looked at; nothing of them is in the game.'
    pathlib.Path(out).write_text('\n'.join([head, *(table[k] for k in sorted(table, key=lambda k: table[k].split('|')[5]))]) + '\n', encoding='utf8')
    print(f'{len(table)} houses, {none} without a front; {len(unknown)} titles without a known licence', unknown[:5]); print(collections.Counter(v.split('|')[-1] for v in table.values()).most_common()); print('years', sorted(collections.Counter(v.split('|')[4] for v in table.values()).items()))


if __name__ == '__main__': main(sys.argv[1])
