"""The music of the trailer: writes the score, lets FluidSynth play it with sampled orchestra, adds hall, drums of the deep and wind, and mixes.

python tools/trailer_score.py <out.wav> [--stems <dir>]

Needs `apt-get install fluidsynth musescore-general-soundfont-lossless` (samples: MIT, in parts CC0 or public domain).
The tune is our own.  100 beats a minute at 30 pictures a second: one beat is 18 pictures, so the cuts of tools/trailer_cut.py lie on beats.

beat   0  the Bastion: a drone, a horn far away, then strings that begin to run
      16  out of the window, the Parliament: the tune, everybody (D minor)
      32  the whitewasher: low brass
      40  the pencil drawing: a cimbalom, nearly alone; strings come back with the dog
      56  drums; a long dominant
      68  the colour returns: D major, everybody, choir
     100  the last chord under the title; the cimbalom ends it
"""
import argparse, struct, subprocess, tempfile, warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt, sosfiltfilt

SF = '/usr/share/sounds/sf2/MuseScore_General_Full.sf2'
RATE, BPM, BEATS, TAIL = 48000, 100, 110, 1.0
BEAT = 60 / BPM; LENGTH = int((BEATS * BEAT + TAIL) * RATE); TPQ = 960
rng = np.random.default_rng(1902)
NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def n(name):                                                       # 'F#4' -> 66
    k = NOTE[name[0]] + name.count('#') - name[1:].count('b'); return k + 12 * (int(name[-1]) + 1)


class Part:
    """One instrument: notes and swells, on a channel of its own stem."""
    def __init__(self, stem, bank, program, pan=64, loose=0.010):
        self.stem, self.bank, self.program, self.pan, self.loose, self.events = stem, bank, program, pan, loose, []; stem.parts.append(self)
    def note(self, beat, length, pitch, vel=90):
        for p in (pitch if isinstance(pitch, (list, tuple)) else [pitch]):
            p = n(p) if isinstance(p, str) else p; at = max(0.0, beat + rng.normal(0, self.loose) / BEAT); v = int(np.clip(vel + rng.normal(0, 3), 1, 127))
            self.events += [(at, 1, bytes([0x90, p, v])), (at + length, 0, bytes([0x80, p, 0]))]
        return self
    def tune(self, beat, line, vel=100, up=0, legato=1.02):          # line: 'A4:1.5 D5:.5 -:1'
        for w in line.split():
            p, d = w.split(':'); d = float(d)
            if p != '-': self.note(beat, d * legato, n(p) + up, vel)
            beat += d
        return beat
    def swell(self, *points):                                        # (beat, 0..127), straight between them
        for (a, x), (b, y) in zip(points, points[1:]):
            k = max(1, int((b - a) * 8))
            for i in range(k + 1): self.events.append((a + (b - a) * i / k, 0, bytes([0xB0, 11, int(round(x + (y - x) * i / k))])))
        return self


class Stem:
    def __init__(self, name, gain=0.0, wet=0.3, low=None, high=None, sat=0.0): self.name, self.gain, self.wet, self.low, self.high, self.sat, self.parts = name, gain, wet, low, high, sat, []
    def midi(self):
        ev = []; free = [c for c in range(16) if c != 9]
        for q in self.parts:
            ch = 9 if q.bank == 128 else free.pop(0)
            ev += [(0, -3, bytes([0xB0 | ch, 0, 0 if q.bank == 128 else q.bank])), (0, -2, bytes([0xC0 | ch, q.program])), (0, -1, bytes([0xB0 | ch, 10, q.pan]))] + [(b, o, bytes([m[0] | ch]) + m[1:]) for b, o, m in q.events]
        ev.sort(key=lambda e: (e[0], e[1])); out, last = b'\0\xff\x51\x03' + struct.pack('>I', 60000000 // BPM)[1:], 0
        for b, _, m in ev:
            t = int(round(b * TPQ)); d = t - last; last = t; q = [d & 127]
            while d := d >> 7: q.insert(0, d & 127 | 128)
            out += bytes(q) + m
        out += b'\x8f\x00\xff\x2f\0'; return b'MThd' + struct.pack('>IHHH', 6, 0, 1, TPQ) + b'MTrk' + struct.pack('>I', len(out)) + out
    def play(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'a.mid').write_bytes(self.midi())
            subprocess.run(['fluidsynth', '-ni', '-q', '-g', '0.5', '-R', '0', '-C', '0', '-r', str(RATE), '-o', 'synth.midi-bank-select=gs', '-o', 'synth.polyphony=512', '-O', 'float', '-T', 'wav', '-F', f'{d}/a.wav', SF, f'{d}/a.mid'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with warnings.catch_warnings(): warnings.simplefilter('ignore', wavfile.WavFileWarning); x = wavfile.read(f'{d}/a.wav')[1].astype(np.float64)       # FluidSynth adds a chunk about the peak
        y = np.zeros((LENGTH, 2)); k = min(len(x), LENGTH); y[:k] = x[:k]
        if self.low: y = sosfilt(butter(2, self.low, 'high', fs=RATE, output='sos'), y, axis=0)
        if self.high: y = sosfilt(butter(2, self.high, 'low', fs=RATE, output='sos'), y, axis=0)
        return y * 10 ** (self.gain / 20)


# ---- the harmony: one chord a bar (four beats) from beat 0 ----
CHORDS = 'Dm Dm Bb C  Dm Bb F C  Dm Dm  Dm Bb F Asus  Bb C  A D A/C# Bm G D/F# Em Bb C  D D D'.split()
TONES = {'Dm': 'D F A', 'Bb': 'Bb D F', 'C': 'C E G', 'F': 'F A C', 'Asus': 'A D E', 'A': 'A C# E', 'D': 'D F# A', 'A/C#': 'C# E A', 'Bm': 'B D F#', 'G': 'G B D', 'D/F#': 'F# A D', 'Em': 'E G B'}
pc = lambda s: (NOTE[s[0]] + s.count('#') - s[1:].count('b')) % 12
chord = lambda bar: [pc(t) for t in TONES[CHORDS[bar]].split()]
def near(p, low):                                                   # the pitch of this name at or just above `low`
    return low + (p - low) % 12
def voicing(bar, low, k=3):                                         # k chord tones upwards from low
    out, p = [], low - 1
    while len(out) < k: p = min(near(c, p + 1) for c in chord(bar)); out.append(p)
    return out

A = ['A4:1.5 D5:.5 F5:1 E5:.5 D5:.5', 'Bb4:1.5 D5:.5 G5:1 F5:.5 E5:.5', 'C5:1.5 F5:.5 A5:1.5 G5:.5', 'G5:2 E5:1 C5:.5 E5:.5']
B = ['A4:1.5 D5:.5 F#5:1 E5:.5 D5:.5', 'C#5:1.5 E5:.5 A5:1.5 G5:.5', 'F#5:1.5 D5:.5 B5:1 A5:.5 F#5:.5', 'G5:2 F#5:.5 E5:.5 D5:1', 'A5:1.5 F#5:.5 D6:1.5 C#6:.5', 'B5:1.5 A5:.5 G5:1 A5:.5 B5:.5', 'D6:2 C6:1 Bb5:1', 'C6:1.5 D6:.5 E6:2']


def score():
    st = Stem('strings', 2.0, 0.34, low=35); sp = Stem('running', 5.0, 0.22, low=60); br = Stem('brass', -3.0, 0.30, low=40, sat=0.5); le = Stem('tune', 1.5, 0.34, low=90, sat=0.3); ch = Stem('choir', 3.0, 0.5, low=120); dr = Stem('drums', 4.5, 0.28); cy = Stem('cymbals', 7.0, 0.3, low=250); cz = Stem('cimbalom', 3.5, 0.42, low=70); ti = Stem('timpani', 2.0, 0.3)
    v1, v2, va, ce, ba = (Part(st, b, 49, pan) for b, pan in ((20, 34), (25, 50), (30, 78), (40, 90), (50, 80))); trem = [Part(st, b, 44, pan) for b, pan in ((20, 30), (30, 84), (40, 92))]
    r1, r2, r3, r4 = (Part(sp, b, 48, pan, 0.005) for b, pan in ((20, 36), (30, 74), (40, 90), (50, 80))); pz = Part(sp, 40, 45, 84), Part(sp, 20, 45, 40)
    ho2, tb, tu, bs = (Part(br, 0, p, pan) for p, pan in ((60, 50), (57, 78), (58, 72), (61, 66))); ho, tp = Part(le, 0, 60, 44), Part(le, 0, 56, 62)
    aah, ooh = Part(ch, 0, 52, 64, 0.02), Part(ch, 0, 53, 64, 0.02); taiko, gran = Part(dr, 0, 116, 60, 0.006), Part(dr, 8, 116, 64, 0.004); snare = Part(cy, 128, 48, 64, 0.004); timp = Part(ti, 0, 47, 70, 0.004); harp, cim, bell, glock = Part(cz, 0, 46, 80), Part(cz, 0, 15, 50, 0.006), Part(cz, 0, 14, 64), Part(cz, 0, 9, 46)
    bars = lambda a, b: range(a // 4, b // 4)

    def run(part, a, b, low, vel, pattern=(0, 0, 3, 0, 2, 0, 3, 0), step=0.25, short=0.55):  # quick repeated notes of the strings on the chord; vel: from, to
        k = int((b - a) / step)
        for i in range(k):
            t = a + i * step; v = voicing(int(t // 4), low, 4); part.note(t, step * short, v[pattern[i % len(pattern)]], vel[0] + (vel[1] - vel[0]) * i / k + (10 if i % 4 == 0 else 0))
    def pad(a, b, vel, high=True):                                   # slow strings, one chord a bar
        for bar in bars(a, b):
            root = chord(bar)[0]; ba.note(bar * 4, 4.05, near(root, 28), vel); ce.note(bar * 4, 4.05, [near(root, 40)] + voicing(bar, 48, 1), vel); va.note(bar * 4, 4.05, voicing(bar, 55, 2), vel - 6)
            if high: v2.note(bar * 4, 4.05, voicing(bar, 62, 2), vel - 8)
    def brass(a, b, vel, half=False):                                # low brass on the roots, horns in chords
        for bar in bars(a, b):
            root = chord(bar)[0]
            for k in ((0, 2) if half else (0,)):
                d = 2.0 if half else 4.0; tu.note(bar * 4 + k, d * 0.98, near(root, 29), vel); tb.note(bar * 4 + k, d * 0.98, [near(root, 41), near(chord(bar)[2], 46)], vel); bs.note(bar * 4 + k, d * 0.98, voicing(bar, 53, 3), vel - 12); ho2.note(bar * 4 + k, d * 0.98, voicing(bar, 57, 2), vel - 6)
    def beat(a, b, vel, busy=1.0):                                    # drums: a heavy first beat and a gallop between
        for bar in bars(a, b):
            for t, w in ((0, 1.0), (0.75, .55), (1.5, .7), (2, .85), (2.75, .55), (3, .6), (3.5, .75)):
                if w > 1 - busy: taiko.note(bar * 4 + t, 0.5, 36 if w > .8 else 40 + int(rng.integers(0, 3)), vel * (0.55 + 0.45 * w))
            gran.note(bar * 4, 1, 36, vel); gran.note(bar * 4 + 2, 1, 36, vel * .8); timp.note(bar * 4, 1.5, near(chord(bar)[0], 38), vel * .9); timp.note(bar * 4 + 3.5, .4, near(chord(bar)[0], 38), vel * .7)
    def roll(part, a, b, pitch, vel, step=1 / 8):                     # a roll that grows
        for i in range(int((b - a) / step)): part.note(a + i * step, step, pitch, vel[0] + (vel[1] - vel[0]) * (i * step / (b - a)) ** 1.6)
    crash = lambda t, vel=112: (snare.note(t, 4, 49, vel), snare.note(t, 4, 57, vel - 10))

    # 0-16: the Bastion
    gran.note(0, 2, 36, 92); bell.note(0, 6, 'D4', 58); ba.note(0, 8, ['D1', 'D2'], 70); ce.note(0, 8, ['D2', 'A2'], 62); ba.swell((0, 40), (8, 88), (16, 122)); ce.swell((0, 34), (8, 84), (16, 122))
    trem[0].note(0, 8, ['A5', 'D6'], 46); trem[1].note(4, 4, ['D4', 'F4'], 50); trem[0].swell((0, 25), (8, 70), (16, 118)); trem[1].swell((0, 30), (8, 70), (16, 118)); ooh.note(0, 8.2, ['D4', 'A4'], 62); ooh.swell((0, 30), (4, 74), (12, 96), (16, 110))
    ho.tune(1.5, 'A3:1.5 D4:.5 F4:1.5 E4:.5 D4:2', 78); ho.tune(8, 'Bb3:1.5 D4:.5 G4:1 F4:.5 D4:.5 E4:1.5 G4:.5 C5:2', 94)
    run(r3, 4, 8, 38, (52, 66), step=.5); run(r3, 8, 16, 38, (70, 104)); run(r2, 8, 16, 50, (56, 98)); run(r1, 12, 16, 62, (62, 108)); run(r4, 8, 16, 26, (60, 96), step=.5)
    pad(8, 16, 78, high=False); trem[0].note(8, 4, ['F5', 'Bb5'], 60); trem[0].note(12, 4, ['G5', 'C6'], 74); trem[2].note(12, 4, ['C3', 'G3'], 80); trem[2].swell((12, 50), (16, 120)); aah.note(12, 4, ['G4', 'C5', 'E5'], 88); aah.swell((12, 40), (16, 118))
    for t in (4, 6, 8, 10, 11.5): taiko.note(t, .5, 36, 60 + 3 * t)
    beat(12, 16, 92, 0.6); roll(snare, 13, 16, 38, (18, 92)); roll(timp, 14, 16, 'C3', (30, 100)); snare.note(12.9, 3, 59, 40)
    # 16-32: the tune
    def tutti(at, tune, low, vel):
        for i, line in enumerate(tune):
            t = at + 4 * i; v1.tune(t, line, vel, 0); v1.tune(t, line, vel - 14, 12); v2.tune(t, line, vel - 4, 0); ho.tune(t, line, vel + 4, -12); tp.tune(t, line, vel - low, 0)
            r1.tune(t, line, vel - 18, 0, .9)
    v1.swell((15.9, 118), (16, 118)); v2.swell((15.9, 116), (16, 116)); va.swell((15.9, 114), (16, 114)); aah.swell((16.05, 108), (17, 108)); ba.swell((16.05, 116), (17, 116)); ce.swell((16.05, 116), (17, 116))
    tutti(16, A, 22, 106); pad(16, 32, 100, high=False); brass(16, 32, 98); run(r3, 16, 32, 38, (96, 100)); run(r2, 16, 32, 50, (90, 94)); beat(16, 32, 108); crash(16, 118); crash(24, 96)
    for bar in bars(16, 32): aah.note(bar * 4, 4.05, voicing(bar, 62, 3), 92)
    roll(timp, 30, 32, 'C3', (40, 96))
    # 32-40: the whitewasher
    for t, p, d in ((32, ('D1', 'D2', 'Ab2'), 2.6), (35, ('D1', 'D2', 'Eb2'), .9), (36, ('C#1', 'C#2', 'G2'), 2.4), (39, ('C1', 'C2', 'Gb2'), .95)):
        tu.note(t, d, p[1], 120); tb.note(t, d, [n(p[1]) + 12, n(p[2]) + 12], 118); bs.note(t, d, [n(p[1]) + 12, n(p[2]) + 12, n(p[1]) + 24], 112); ho2.note(t, d, [n(p[2]) + 12, n(p[1]) + 24], 116); ba.note(t, d, [p[0], p[1]], 118); ce.note(t, d, [p[1], p[2]], 116); gran.note(t, 1, 36, 122); taiko.note(t, 1, 36, 120); timp.note(t, 1, 'D2', 112)
    trem[0].swell((32, 60), (33.5, 72), (40, 120)); trem[1].swell((32, 60), (40, 116)); trem[0].note(32, 4, ['Ab5', 'A5'], 84); trem[0].note(36, 4, ['Bb5', 'B5'], 92); trem[1].note(32, 4, ['D4', 'Eb4'], 84); trem[1].note(36, 4, ['E4', 'F4'], 92)
    run(r3, 32, 40, 38, (84, 104), pattern=(0, 0, 0, 1, 0, 0, 1, 0)); crash(32, 100)
    for t in (33.5, 34, 34.5, 35.5, 37.5, 38, 38.25, 38.5, 38.75, 39.5): taiko.note(t, .4, 41, 82)
    # 40-56: pencil
    gran.note(40, 2, 36, 70); cim.swell((0, 127), (1, 127))
    def cimbalom(at, line, vel):                                     # long notes are rolled with both sticks
        for w in line.split():
            p, d = w.split(':'); d = float(d); k = int(d / .125) if d >= 1 else 1
            for i in range(k): cim.note(at + i * .125, .5, p, vel * (1 if i == 0 else .5 + .22 * np.sin(np.pi * i / k)))
            if d >= 1: cim.note(at, 1, n(p) - 12, vel * .7)
            at += d
    cimbalom(40, 'A4:1.5 D5:.5 F5:1 E5:.5 D5:.5 Bb4:1.5 D5:.5 G5:1 F5:.5 E5:.5', 88); cimbalom(48, 'C5:1.5 F5:.5 A5:1.5 G5:.5 E5:3', 92)
    trem[0].swell((40.05, 40), (52, 66), (56, 96)); trem[0].note(40, 4, ['A5', 'D6'], 44); trem[0].note(44, 4, ['Bb5', 'D6'], 46); trem[0].note(48, 4, ['A5', 'C6'], 52); trem[0].note(52, 4, ['A5', 'D6'], 60)
    for bar in bars(44, 56):
        for i, k in enumerate((0, 2, 1, 2)): pz[0].note(bar * 4 + i, .5, voicing(bar, 43, 3)[k], 74 + 4 * (bar - 11)); pz[1].note(bar * 4 + i + .5, .4, voicing(bar, 62, 3)[(i + 1) % 3], 62 + 4 * (bar - 11))
        for i in range(8): harp.note(bar * 4 + i * .5, 1.5, voicing(bar, 50, 6)[(0, 1, 2, 3, 4, 5, 4, 3)[i]], 60 + 3 * (bar - 11))
    ce.swell((47.9, 60), (56, 100)); va.swell((47.9, 50), (56, 100)); ba.swell((47.9, 60), (56, 100)); ce.tune(48, 'A3:2 G3:1 F3:1 E3:2 A3:2', 84); va.note(48, 4, ['F4', 'C4'], 70); va.note(52, 4, ['D4', 'E4'], 76); ba.note(48, 4, 'F1', 66); ba.note(52, 4, 'A1', 72); ho.tune(50, '-:2 E4:1 A4:1 ', 70)
    for t in (50, 52, 53, 54, 54.5, 55, 55.5): taiko.note(t, .5, 38, 48 + (t - 50) * 6)
    # 56-68: it comes back
    run(r3, 56, 68, 38, (84, 116)); run(r2, 56, 68, 50, (74, 112)); run(r1, 60, 68, 62, (78, 114)); run(r4, 56, 68, 26, (80, 108), step=.5); pad(56, 68, 92, high=False); beat(56, 64, 98, .8); beat(64, 68, 110)
    ho.tune(56, 'D4:1.5 F4:.5 Bb4:1 A4:.5 F4:.5 G4:1.5 C5:.5 E5:2 E5:1.5 A4:.5 C#5:2', 104); tp.tune(60, '-:2 G4:1 C5:1 E5:2 A5:2', 92); brass(60, 68, 92); crash(56, 98)
    ce.swell((56.1, 92), (68, 124)); va.swell((56.1, 88), (68, 122)); ba.swell((56.1, 92), (68, 124)); v1.swell((60, 60), (68, 124)); v2.swell((60, 60), (68, 122)); v1.note(60, 4, ['G5', 'C6'], 92); v1.note(64, 2, ['A5', 'D6'], 100); v1.note(66, 2.05, ['A5', 'C#6'], 108); v2.note(60, 4, ['E5', 'G5'], 92); v2.note(64, 4, ['E5', 'A5'], 100)
    aah.swell((60, 40), (68, 122)); aah.note(60, 4, ['G4', 'C5', 'E5'], 90); aah.note(64, 2, ['A4', 'D5', 'E5'], 98); aah.note(66, 2.05, ['A4', 'C#5', 'E5'], 104); roll(snare, 64, 68, 38, (20, 104)); roll(timp, 65, 68, 'A2', (30, 112)); snare.note(66, 2, 59, 66)
    # 68-100: colour
    aah.swell((68.05, 116), (92, 116), (100, 124)); tutti(68, B, 14, 112); pad(68, 100, 106, high=False); brass(68, 100, 106, True); run(r3, 68, 100, 38, (102, 108)); run(r2, 68, 100, 50, (94, 100)); beat(68, 100, 114); [crash(t, v) for t, v in ((68, 124), (76, 102), (84, 112), (92, 116))]
    for bar in bars(68, 100): aah.note(bar * 4, 4.05, voicing(bar, 62, 3) + [near(chord(bar)[0], 74)], 102); harp.note(bar * 4, 2, voicing(bar, 50, 6), 70)
    for t in np.arange(68, 92, 2): glock.note(t, 1.5, near(chord(int(t // 4))[0], 86), 60)
    roll(snare, 98, 100, 38, (30, 104)); roll(timp, 97, 100, 'C3', (40, 112))
    # 100-110: the last chord, and the cimbalom
    for q in (v1, v2, va, ce, ba, aah, ho, ho2, tb, tu, tp, bs): q.swell((100.05, 122), (102, 112), (105.5, 30), (106, 0))
    v1.note(100, 6, ['F#5', 'A5', 'D6', 'F#6'], 112); v2.note(100, 6, ['D5', 'F#5', 'A5'], 108); va.note(100, 6, ['A4', 'D4'], 106); ce.note(100, 6, ['D2', 'A2', 'D3'], 110); ba.note(100, 6, ['D1', 'D2'], 114); aah.note(100, 6, ['D4', 'A4', 'D5', 'F#5'], 112); ho.note(100, 6, ['D4', 'A4'], 112); ho2.note(100, 6, ['F#4', 'D4'], 108); tb.note(100, 6, ['D3', 'A3'], 110); tu.note(100, 6, 'D2', 112); tp.note(100, 6, ['A4', 'D5', 'F#5'], 104); bs.note(100, 6, ['D4', 'F#4', 'A4'], 104)
    crash(100, 124); bell.note(100, 8, ['D4', 'D5'], 92); [q.note(100, 2, 36, 125) for q in (gran, taiko)]; roll(timp, 100, 104, 'D2', (112, 24)); gran.note(103, 2, 36, 80)
    cimbalom(104.5, 'A4:.75 D5:.25 F#5:.5 A5:.5 D6:3', 74); trem[0].swell((100, 110), (106, 34), (110, 0)); trem[0].note(100, 9.5, ['A5', 'D6'], 60)
    return [st, sp, br, le, ch, dr, cy, cz, ti]


# ---- what no orchestra has ----
T = lambda s: np.arange(int(s * RATE)) / RATE
def put(y, beat, x, gain=1.0, pan=0.0):
    i = int(beat * BEAT * RATE); k = min(len(x), len(y) - i); g = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * 2 ** .5; x = x[:k, None] * g if x.ndim == 1 else x[:k] * g; y[i:i + k] += gain * x
def boom(s=3.2, f0=78, f1=30):                                       # a blow that one feels
    t = T(s); f = f1 + (f0 - f1) * np.exp(-t * 14); return np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.exp(-t * 1.5) * np.minimum(1, t * 400) + .25 * sosfilt(butter(2, 220, 'low', fs=RATE, output='sos'), rng.normal(size=len(t))) * np.exp(-t * 22)
def wind(s, peak, f0, f1, wide=.8):                                   # noise that rises and falls: something passes the ear; peak: where, 0..1
    t = np.linspace(0, 1, int(s * RATE)); out = np.zeros((len(t), 2)); e = np.where(t < peak, (t / peak) ** 2.6, np.exp(-(t - peak) / (1 - peak) * 4.5)) * np.minimum(1, (1 - t) * 20)
    for c in (0, 1):
        x = np.fft.rfft(rng.normal(size=len(t))); y = 0
        for k in range(6): lo = f0 * (f1 / f0) ** (k / 6); band = sosfiltfilt(butter(2, [lo, min(lo * 1.9, 20000)], 'band', fs=RATE, output='sos'), np.fft.irfft(x, len(t))); y = y + band * np.exp(-((t / max(peak, .01) * 5 - k) / 1.3) ** 2 if peak > .3 else -((t * 5 - k) / 2.) ** 2)
        side = np.clip((t - peak) * 3, -1, 1) * wide * (1 if c else -1); out[:, c] = y * e * (1 + side)
    return out / np.abs(out).max()
def braam(notes, s=2.2):                                              # the growl of low brass, too big to be true
    t = T(s); y = np.zeros((len(t), 2))
    for f in notes:
        f = 440 * 2 ** ((n(f) - 69) / 12)
        for d in (-.12, -.05, .04, .11): y[:, 0 if d < 0 else 1] += 2 * ((t * f * 2 ** (d / 12) + rng.random()) % 1) - 1
    e = np.minimum(1, t * 18) * np.exp(-t * 1.3) * np.minimum(1, (s - t) * 6); dark = sosfilt(butter(3, 260, 'low', fs=RATE, output='sos'), y, axis=0); bright = sosfilt(butter(2, 1500, 'low', fs=RATE, output='sos'), y, axis=0)
    y = dark + bright * (.5 * np.exp(-t * 3))[:, None]; y = np.tanh(y / len(notes) * 1.3) * e[:, None]; return y / np.abs(y).max()
def effects():
    y = np.zeros((LENGTH, 2)); b = boom()
    for t, g in ((0, .5), (16, 1), (24, .6), (32, .9), (36, .8), (40, .35), (56, .6), (64, .55), (68, 1.1), (76, .6), (84, .8), (92, .8), (100, 1.15)): put(y, t, b, .42 * g)
    for t, s, peak, g in ((11.5, 1.6, .5, .20), (15.1, 1.3, .55, .22), (13, 1.85, .97, .20), (64.5, 2.15, .97, .30), (97.5, 1.55, .97, .22), (38.5, .95, .95, .18)): put(y, t, wind(s, peak, 260, 6500), g)
    for t, c in ((32, ('D1', 'D2', 'Ab2')), (36, ('C#1', 'C#2', 'G2'))): put(y, t, braam(c), .30)
    return y

def hall(seconds=(3.1, 2.7, 1.5)):                                    # the answer of a large hall: noise that dies away, the high tones first
    t = T(3.6); out = np.zeros((len(t), 2)); bands = ((None, 300), (300, 3000), (3000, None))
    for c in (0, 1):
        for (lo, hi), s, g in zip(bands, seconds, (.8, 1, .55)):
            x = rng.normal(size=len(t)) * 10 ** (-3 * t / s)
            if lo: x = sosfilt(butter(2, lo, 'high', fs=RATE, output='sos'), x)
            if hi: x = sosfilt(butter(2, hi, 'low', fs=RATE, output='sos'), x)
            out[:, c] += g * x
        for ms, g in ((17, .5), (29, .42), (41, .36), (53, .3)): out[int((ms + 3 * c) * RATE / 1000), c] += g * 12
    out *= np.minimum(1, t / .03)[:, None] * .7 + .3; out = np.vstack([np.zeros((int(.022 * RATE), 2)), out]); return out / np.sqrt((out ** 2).sum(0))

def limit(x, top=0.86, look=0.004, back=0.12):                         # keeps the peaks below `top` without a click: the gain goes down before the peak comes
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    k = int(look * RATE); g = np.minimum(1, top / np.maximum(maximum_filter1d(np.abs(x).max(1), 2 * k + 1), 1e-9)); a = np.exp(-1 / (back * RATE)); s = 1.0; out = np.empty_like(g)
    for i, v in enumerate(g): s = v if v < s else 1 - (1 - s) * a if 1 - (1 - s) * a < v else v; out[i] = s
    return x * uniform_filter1d(out, k)[:, None]


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0]); p.add_argument('out', type=Path); p.add_argument('--stems', type=Path); a = p.parse_args(); stems = score()
    with ThreadPoolExecutor(3) as pool: sounds = list(pool.map(Stem.play, stems))
    sounds.append(effects()); stems.append(Stem('effects', 0, .12)); room = hall(); mix = np.zeros((LENGTH, 2))
    for s, x in zip(stems, sounds):
        if s.sat: x = np.tanh(x * (1 + s.sat)) / (1 + s.sat)
        wet = np.stack([fftconvolve(x[:, c], room[:, c])[:LENGTH] for c in (0, 1)], 1); y = x * (1 - s.wet * .5) + wet * s.wet; mix += y
        print(f'{s.name:9} peak {20 * np.log10(np.abs(y).max() + 1e-9):6.1f} dB   loudness of bars: ' + ' '.join(f'{20 * np.log10(np.sqrt((y[i:i + int(4 * BEAT * RATE)] ** 2).mean()) + 1e-6):4.0f}' for i in range(0, LENGTH - RATE, int(4 * BEAT * RATE))))
        if a.stems: a.stems.mkdir(exist_ok=True, parents=True); wavfile.write(a.stems / f'{s.name}.wav', RATE, y.astype(np.float32))
    mix = sosfilt(butter(2, 24, 'high', fs=RATE, output='sos'), mix, axis=0); air = sosfilt(butter(1, 5000, 'high', fs=RATE, output='sos'), mix, axis=0); mix = mix + .35 * air
    loud = np.sort([np.sqrt((mix[i:i + RATE] ** 2).mean()) for i in range(0, LENGTH - RATE, RATE // 2)])[-20:].mean(); mix = limit(np.tanh(mix * (.21 / loud) * .9) / .9)
    end = np.ones(LENGTH); k = int(1.6 * RATE); end[-k:] = np.cos(np.linspace(0, np.pi / 2, k)) ** 2; mix *= end[:, None]
    wavfile.write(a.out, RATE, (mix * 32767).astype(np.int16)); print(f'{a.out}: {LENGTH / RATE:.1f} s')


if __name__ == '__main__': main()
