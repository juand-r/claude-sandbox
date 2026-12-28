"""Orders the houses into batches of neighbours, loads the small pictures (one at a time, with pauses) and draws the sheets as soon as a batch has the next eight.   fetch.py <batches>"""
import json, math, pathlib, re, sys, time
import numpy as np
sys.path.insert(0, '/home/user/claude-sandbox/explorations/budapest-skate/pipeline/facades_ref'); import commons as C
from PIL import Image, ImageDraw, ImageFont
B = pathlib.Path('/tmp/claude-0/s/116568036333/scratchpad/v6/read'); C.CACHE = B / 'pics'; K = int(sys.argv[1]); W = 480; TOP = 20
L = json.load(open(B / 'list.json'))
xy = np.array([o['xy'] for o in L]) - (1060, -60); r = np.hypot(*xy.T); ang = np.arctan2(xy[:, 1], xy[:, 0])
ring = np.digitize(r, [1000, 1700, 3000]); order = sorted(range(len(L)), key=lambda i: (ang[i] // (2 * math.pi / K)))
batch = [[] for _ in range(K)]                                    # sectors of the city with equally many pictures, each from the centre outwards, street by street
n = sum(len(o['photos']) for o in L); k = got = 0
for i in sorted(range(len(L)), key=lambda i: ang[i]):
    if got >= n / K and k < K - 1: k += 1; got = 0
    batch[k].append(i); got += len(L[i]['photos'])
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 14)
plan = []
for k, b in enumerate(batch):
    b.sort(key=lambda i: (ring[i], re.sub(r'\s*\d.*', '', L[i]['address']), int((re.findall(r'\d+', L[i]['address']) or [0])[0]))); sheet, s = [], 0
    for i in b:
        if len(sheet) + len(L[i]['photos']) > 8: plan.append((k, s, sheet)); sheet, s = [], s + 1
        sheet += [(i, j) for j in range(len(L[i]['photos']))]
    if sheet: plan.append((k, s, sheet))
plan.sort(key=lambda q: (q[1], q[0])); (B / 'sheets').mkdir(exist_ok=True)
json.dump([[k, s, [list(c) for c in sh]] for k, s, sh in plan], open(B / 'plan.json', 'w')); print(K, 'batches', [len(b) for b in batch], 'houses;', len(plan), 'sheets', flush=True)
for k, s, sh in plan:
    out = B / 'sheets' / f'{k}_{s:03d}.jpg'
    if out.exists(): continue
    im = Image.new('RGB', (4 * W, 2 * (W + TOP)), 'white'); d = ImageDraw.Draw(im)
    for c, (i, j) in enumerate(sh):
        o = L[i]; t, y = o['photos'][j]; x0, y0 = c % 4 * W, c // 4 * (W + TOP); ab = 'ab'[j] if len(o['photos']) > 1 else ''
        d.text((x0 + 3, y0 + 2), f"{i}{ab}  {o['address'][:34]}  {y}  map: {o['levels'] or '-'} fl.", fill='black', font=font)
        try: p = C.fetch(t, 500)
        except Exception as e: p = None; print('failed', t, str(e)[:80], flush=True)
        if p: q = Image.open(p).convert('RGB'); q.thumbnail((W - 4, W - 2)); im.paste(q, (x0 + 2, y0 + TOP))
        else: d.text((x0 + 40, y0 + 200), 'no picture', fill='red', font=font)
    im.save(str(out) + '.tmp', 'JPEG', quality=88); pathlib.Path(str(out) + '.tmp').rename(out); print(time.strftime('%H:%M:%S'), out.name, flush=True)
