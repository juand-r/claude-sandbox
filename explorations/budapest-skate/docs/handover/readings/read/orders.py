"""Checks a file of readings and shows what the game makes of the words.
orders.py "<words>"            what the game understands in this description
orders.py <k>                  checks out_<k>.tsv (reader k): every house of the finished sheets once, letters, storeys, sureness; lists words that contradict themselves"""
import collections, json, pathlib, re, sys
sys.path.insert(0, '/home/user/claude-sandbox/explorations/budapest-skate/pipeline')
import facade_rules as R
B = pathlib.Path('/tmp/claude-0/s/116568036333/scratchpad/v6/read')
def orders(words):
    o, hits = {}, []
    for p, w in R.WORDS:
        if p.search(words): o.update(w); hits.append(p.pattern[:40])
    return o, hits
STYLES, COLOURS, ACCENTS = set('esbmcfgprovhiklqz'), set('WGDCBYOTPRKLNU'), set('ORYNUG')
def read(path):
    rows, bad = {}, []
    for n, l in enumerate(open(path, encoding='utf8'), 1):
        l = l.rstrip('\n')
        if not l.strip() or l[0] == '#': continue
        q = l.split('\t')
        if len(q) != 5: bad.append(f'line {n}: {len(q)} columns instead of 5: {l[:70]}'); continue
        i, lab, st, sure, words = q
        if not i.isdigit(): bad.append(f'line {n}: number {i}'); continue
        if lab != 'x' and not (len(lab) in (2, 3) and lab[0] in STYLES and lab[1] in COLOURS and (len(lab) == 2 or lab[0] in 'pfg' and lab[2] in ACCENTS)): bad.append(f'line {n}: label {lab}')
        if not (st == '-' or st.isdigit() and 0 < int(st) < 40): bad.append(f'line {n}: storeys {st}')
        if sure not in '123' or not sure: bad.append(f'line {n}: sure {sure}')
        if lab != 'x' and len(words) < 12: bad.append(f'line {n}: hardly any words')
        if re.search(r'\b(no|not|without|none)\b', words, re.I): bad.append(f'line {n}: says what is NOT there (the program would read it as there): {words[:80]}')
        if int(i) in rows: bad.append(f'line {n}: house {i} twice')
        rows[int(i)] = (lab, st, sure, words)
    return rows, bad
if __name__ == '__main__':
    a = sys.argv[1]
    if a.isdigit() and (B / f'out_{a}.tsv').exists() or a.isdigit():
        plan = [(s, sh) for k, s, sh in json.load(open(B / 'plan.json')) if k == int(a)]; rows, bad = read(B / f'out_{a}.tsv')
        want = {c[0]: s for s, sh in plan for c in sh}; done = {want[i] for i in rows if i in want}; last = max(done, default=-1)
        miss = [f'{i} (sheet {s})' for i, s in want.items() if s <= last and i not in rows]; extra = [i for i in rows if i not in want]
        print(f'{len(rows)} houses read of {len(want)}, sheets 0 to {last} of {len(plan) - 1}'); print('missing on these sheets:', miss[:30] or 'none'); print('not in this batch:', extra or 'none'); print('\n'.join(bad) or 'all lines are well formed')
        print('styles', dict(collections.Counter(r[0][0] for r in rows.values()).most_common())); n = [len(orders(r[3])[1]) for r in rows.values() if r[0] != 'x']; print('phrases understood per house: %.1f' % (sum(n) / max(1, len(n))))
    else:
        o, h = orders(a); print('understood:', h); print('orders:', o)
