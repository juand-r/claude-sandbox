"""Cuts the trailer: the filmed shots on the beats of the music, no letters but the last card.

python tools/trailer_cut.py <shots dir> <cards dir> <music.wav> <out.mp4>

<shots dir>/<shot>/0000.jpg ... come from tools/trailer.mjs, the card from tools/trailer_cards.mjs, the music from tools/trailer_score.py.
"""
import argparse, subprocess
from pathlib import Path

FPS = 30
BEAT = 18           # pictures: 100 beats a minute
TAIL = 30           # pictures after the last beat, for the last echo
MELT = 18           # pictures in which the last shot turns into the card
PAPER = '0xf4f0e6'  # the ground of the card
EVEN = {'evening'}  # the game measures its exposure every fourth picture, which pulses when hours pass in seconds
# shot, first picture, beats; the sum up to a shot is its beat in tools/trailer_score.py
CUT = [
    ('opening', 0, 24),                                                                                       # out of the window at beat 16
    ('glide', 20, 4), ('kerb', 0, 4),
    ('enemy', 0, 8),                                                                                          # beat 32
    ('paper', 0, 5), ('dog', 0, 5), ('basilica', 0, 6),                                                       # beat 40
    ('wall', 12, 4), ('ledge', 0, 4),                                                                         # beat 56
    ('wave', 8, 8),                                                                                           # beat 64; the sky turns blue at 68
    ('snow', 12, 4), ('rain', 0, 4), ('bridge', 0, 6), ('parliament', 0, 6), ('evening', 21, 8),              # beat 72
]
END = 10            # beats of the card, from beat 100


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    for n in ('shots', 'cards', 'music', 'out'): p.add_argument(n, type=Path)
    a = p.parse_args(); inputs, graph = [], []
    add = lambda *x: (inputs.append(list(map(str, x))), len(inputs) - 1)[1]
    for i, (shot, first, beats) in enumerate(CUT):
        have, n = len(list((a.shots / shot).glob('*.jpg'))), beats * BEAT
        if have < first + n: raise SystemExit(f'{shot}: {have} pictures, {first + n} wanted')
        k = add('-framerate', FPS, '-start_number', first, '-t', n / FPS, '-i', a.shots / shot / '%04d.jpg')
        graph.append(f"[{k}:v]{'deflicker=s=9:m=am,' if shot in EVEN else ''}scale=1280:720,format=yuv444p,setsar=1,settb=1/{FPS},setpts=N[s{i}]")
    film, card = sum(b for *_, b in CUT) * BEAT, END * BEAT + TAIL; total = (film + card) / FPS
    k = add('-loop', 1, '-framerate', FPS, '-t', (card + MELT) / FPS, '-i', a.cards / 'end.png')
    graph += [''.join(f'[s{i}]' for i in range(len(CUT))) + f'concat=n={len(CUT)}:v=1:a=0,tpad=stop_mode=clone:stop={MELT},settb=1/{FPS},setpts=N[film]',
              f'color={PAPER}:s=1280x720:r={FPS}:d={(card + MELT) / FPS},format=yuv444p[p];[p][{k}:v]overlay=format=yuv444,setsar=1,settb=1/{FPS},setpts=N[card]',
              f'[film][card]xfade=transition=fade:duration={MELT / FPS}:offset={(film - MELT // 3) / FPS:.4f},trim=end_frame={film + card},format=yuv420p[v]']
    m = add('-t', total, '-i', a.music)
    cmd = ['ffmpeg', '-v', 'error', '-y', *sum(inputs, []), '-filter_complex', ';'.join(graph), '-map', '[v]', '-map', f'{m}:a', '-r', str(FPS),
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', str(a.out)]
    subprocess.run(cmd, check=True); print(f'{a.out}: {total:.1f} s, {a.out.stat().st_size / 1e6:.1f} MB')


if __name__ == '__main__': main()
