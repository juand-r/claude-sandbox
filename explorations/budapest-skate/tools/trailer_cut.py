"""Cuts the trailer: the filmed shots, the letters over them, the game's own music and a few of its sounds.

python tools/trailer_cut.py <shots dir> <cards dir> <music.wav> <out.mp4> [--from 26.6]

<shots dir>/<shot>/0000.jpg ... come from tools/trailer.mjs, the cards from tools/trailer_cards.mjs, the music from
`node tools/sound.mjs <dir> music`.  --from: second of the music at which the trailer begins; with 26.6 the long combo of the music starts with the wave of colour.
"""
import argparse, subprocess
from pathlib import Path

FPS = 30
FADE = 0.4          # seconds between two parts that melt into each other; all others are hard cuts
PAPER = '0xf4f0e6'  # the ground of the last card
END = 5.0           # seconds of the last card
EVEN = {'evening'}  # the game measures its exposure every fourth frame, which pulses when hours pass in seconds
# shot, first frame, frames, card over it (name, from, to in seconds of the shot), whether it melts into the one before
CUT = [
    ('paper', 0, 135, ('line1', 0.8, 4.1), False),
    ('dog', 0, 96, ('line2', 0.3, 3.0), False),
    ('basilica', 0, 126, None, False),
    ('kerb', 0, 72, None, False),
    ('wall', 18, 58, None, False),
    ('enemy', 0, 140, ('enemy', 0.5, 3.6), False),
    ('ledge', 0, 75, None, False),
    ('wave', 0, 165, None, False),
    ('glide', 0, 108, None, True),
    ('bastion', 0, 96, ('city', 0.3, 3.0), True),
    ('snow', 0, 96, None, True),
    ('rain', 0, 96, None, True),
    ('bridge', 0, 108, None, True),
    ('parliament', 0, 108, None, True),
    ('evening', 0, 165, None, True),
]


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    for n in ('shots', 'cards', 'music', 'out'): p.add_argument(n, type=Path)
    p.add_argument('--from', dest='start', type=float, default=26.6); a = p.parse_args()
    inputs, graph, last, length = [], [], None, 0.0
    add = lambda *x: (inputs.append(list(map(str, x))), len(inputs) - 1)[1]
    for i, (shot, first, n, card, melt) in enumerate(CUT):
        have = len(list((a.shots / shot).glob('*.jpg')))
        if have < first + n: raise SystemExit(f'{shot}: {have} frames, {first + n} wanted')
        k = add('-framerate', FPS, '-start_number', first, '-t', n / FPS, '-i', a.shots / shot / '%04d.jpg')
        graph.append(f'[{k}:v]{'deflicker=s=9:m=am,' if shot in EVEN else ''}scale=1280:720,format=yuv444p,setsar=1,settb=1/{FPS},setpts=N[s{i}]'); v = f's{i}'
        if card:
            c = add('-loop', 1, '-framerate', FPS, '-t', n / FPS, '-i', a.cards / f'{card[0]}.png')
            graph.append(f'[{c}:v]format=yuva444p,fade=in:st={card[1]}:d=0.3:alpha=1,fade=out:st={card[2] - 0.3}:d=0.3:alpha=1[c{i}];[{v}][c{i}]overlay=eof_action=pass:format=yuv444,settb=1/{FPS},setpts=N[t{i}]'); v = f't{i}'
        last, length = join(graph, last, v, length, n / FPS, melt)
    k = add('-loop', 1, '-framerate', FPS, '-t', END, '-i', a.cards / 'end.png')
    graph.append(f'color={PAPER}:s=1280x720:r={FPS}:d={END},format=yuv444p[p];[p][{k}:v]overlay=format=yuv444,setsar=1,settb=1/{FPS},setpts=N[e]')
    last, length = join(graph, last, 'e', length, END, True)
    m = add('-ss', a.start, '-t', length, '-i', a.music)
    graph.append(f'[{last}]fade=in:d=0.5:color={PAPER},format=yuv420p[v];[{m}:a]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,afade=in:d=0.4,afade=out:st={length - 3}:d=3[a]')
    cmd = ['ffmpeg', '-v', 'error', '-y', *sum(inputs, []), '-filter_complex', ';'.join(graph), '-map', '[v]', '-map', '[a]', '-r', str(FPS),
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(a.out)]
    subprocess.run(cmd, check=True); print(f'{a.out}: {length:.1f} s, {a.out.stat().st_size / 1e6:.1f} MB')


def join(graph, last, new, length, add, melt):
    """Puts `new` behind what there is and returns the name of the whole and its length."""
    if last is None: return new, add
    name = new + 'j'
    if melt: graph.append(f'[{last}][{new}]xfade=transition=fade:duration={FADE}:offset={length - FADE:.4f},settb=1/{FPS}[{name}]'); return name, length + add - FADE
    graph.append(f'[{last}][{new}]concat=n=2:v=1:a=0,settb=1/{FPS}[{name}]'); return name, length + add


if __name__ == '__main__': main()
