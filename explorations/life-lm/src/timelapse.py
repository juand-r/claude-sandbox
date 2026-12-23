"""Time-lapse video of a run: the whole machine (one image per sample from src/run_lm.py --images)
next to the text the pattern has written by that time.

    .venv/bin/python src/timelapse.py data/out/run128 [--fps 30] [--max-chars 300]

Each video frame shows sample n: the machine at generation t_n and, for every computation, the prompt
(grey) followed by the characters decoded from the pattern up to t_n (white; the newest one amber).
Characters come from text.jsonl, which run_lm.py writes only after checking each state against the
exact network.
"""
import argparse, json, os, subprocess, sys, textwrap
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
from render import BG, TEXT, GLIDER, font

W, H = 1920, 1080
GREY = (120, 128, 140)


def load(run):
    meta = json.load(open(os.path.join(run, 'meta.json')))
    samples = [json.loads(l) for l in open(os.path.join(run, 'samples.jsonl'))]
    recs = [json.loads(l) for l in open(os.path.join(run, 'text.jsonl'))]
    chars = [r for r in recs if r['char'] is not None]
    return meta, samples, chars


def wrap_tail(prefix, body, width, lines):
    """Wrap prefix + body to `width` columns; keep the last `lines` lines. Returns a list of
    (text, start index in prefix + body)."""
    s = prefix + body
    rows = [s[i:i + width] for i in range(0, len(s), width)] or ['']
    start = max(0, len(rows) - lines)
    return [(rows[r], r * width) for r in range(start, len(rows))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run')
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    meta, samples, chars = load(a.run)
    out = a.out or os.path.join(a.run, 'timelapse')
    os.makedirs(out, exist_ok=True)
    f_big, f_mid, f_txt = font(34), font(24), font(20)
    cw = f_txt.getbbox('M')[2]                   # monospace advance
    cols = (W - 80) // cw
    m = meta['m']
    for s in samples:
        n, t = s['n'], s['t']
        img = Image.new('RGB', (W, H), BG)
        ov = Image.open(os.path.join(a.run, 'frames', '%05d.png' % n))
        scale = min(1240 / ov.width, 670 / ov.height)
        ov = ov.resize((int(ov.width * scale), int(ov.height * scale)), Image.LANCZOS)
        img.paste(ov, (30, 30))
        d = ImageDraw.Draw(img)
        x0 = 30 + ov.width + 40
        written = [[r for r in chars if r['computation'] == c and r['t'] <= t] for c in range(m)]
        n_chars = sum(len(w) for w in written)
        info = ['A language model running in', "Conway's Game of Life", '',
                'generation %s' % format(t, ','),
                'live cells %s' % format(s['population'], ','),
                '%d neurons, %d stories in parallel' % (meta['N'], m),
                'one character per story every', '%s generations' % format(meta['ticks_per_char'], ','),
                '', 'characters written: %d' % n_chars,
                'each one checked against the network', '',
                'grey: the prompt (the start state)',
                'white: written by the pattern']
        for r, line in enumerate(info):
            d.text((x0, 40 + 40 * r), line, fill=TEXT, font=f_big if r < 2 else f_mid)
        y = 722
        for c in range(m):
            prompt = meta['prompts'][c]
            body = ''.join(r['char'] for r in sorted(written[c], key=lambda r: r['step']))
            vis = lambda z: z.replace('\n', '/')
            rows = wrap_tail(vis(prompt), vis(body), cols, 2)
            for row, start in rows:
                for i, ch in enumerate(row):
                    k = start + i
                    if k < len(prompt):
                        col = GREY
                    elif k == len(prompt) + len(body) - 1:
                        col = GLIDER
                    else:
                        col = TEXT
                    d.text((40 + i * cw, y), ch, fill=col, font=f_txt)
                y += 25
            y += 8 if len(rows) == 2 else 33
        img.save(os.path.join(out, '%05d.png' % n))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(a.fps), '-i',
                    os.path.join(out, '%05d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20',
                    os.path.join(a.run, 'timelapse.mp4')], check=True)
    print('wrote', os.path.join(a.run, 'timelapse.mp4'), len(samples), 'frames')


if __name__ == '__main__':
    main()
