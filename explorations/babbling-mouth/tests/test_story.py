"""Real vowel shapes against an independent calculation.

Area functions of ten vowels of one man, measured with MRI (Story, Titze and Hoffman 1996), as distributed with B. H. Story's
program LeTalker (sites.arizona.edu/sapl/research/le-talker). The file is not part of this repository.
Two calculations of the resonances are compared: the time-stepping engine, and a chain of matrices in the frequency domain
written separately here, with the textbook (Kirchhoff) laws for friction and heat loss at the walls of a wide tube. usage: test_story.py AREAS.csv"""
import csv, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine"))
import numpy as np, voice as v

LENGTH, C, RHO = 17.4603, 35200, 1.14e-3
MU, GAMMA, ALPHA, ROUGH = 1.86e-4, 1.4, 0.23, 1.35      # viscosity (poise), heat ratio, thermal diffusivity (cm2/s), perimeter relative to a circle

def chain(areas, dx, f, losses=True):
    """Flow at the lips per flow at the folds, hard walls, lips radiating like a piston in a sphere (resistance beside inertance)"""
    w = 2 * np.pi * f; M = np.tile(np.eye(2, dtype=complex)[:, :, None], (1, 1, len(f)))
    for s, d in zip(areas, dx):
        P = ROUGH * 2 * np.sqrt(np.pi * s) * losses; z = 1j * w * RHO / s + P / s ** 2 * np.sqrt(RHO * MU * 1j * w); y = (1j * w * s + P * (GAMMA - 1) * np.sqrt(ALPHA * 1j * w)) / (RHO * C ** 2)      # per cm
        g, Z = np.sqrt(z * y), np.sqrt(z / y); M = np.einsum("ijf,jkf->ikf", M, np.array([[np.cosh(g * d), Z * np.sinh(g * d)], [np.sinh(g * d) / Z, np.cosh(g * d)]]))
    ka = w / C * np.sqrt(areas[-1] / np.pi); r, l = 128 / (9 * np.pi ** 2), 8 / (3 * np.pi); return 1 / (M[1, 0] * RHO * C / areas[-1] * (1j * ka * r * l / (r + 1j * l * ka)) + M[1, 1])


def main(path):
    rows = list(csv.reader(l for l in open(path) if not l.startswith("#"))); names = rows[0][1:]; A = np.array([[float(x) for x in r[1:]] for r in rows[1:]]).T; f = np.arange(100, 4500, 1.0); worst = []
    for n, a in zip(names, A):                                                     # 44 measured sections onto the engine's 40 cells, keeping volume
        e = np.linspace(0, LENGTH, 41); a40 = np.diff(np.interp(e, np.linspace(0, LENGTH, 45), np.r_[0, np.cumsum(a * LENGTH / 44)])) / (LENGTH / 40); dx = np.full(40, LENGTH / 40)
        t = v.formants(a40, dx, walls=False, k=4)[:3]; w = v.formants(a40, dx, walls=True, k=3); q = v.peaks(f, chain(a40, dx, f), 4)[:3]; q0 = v.peaks(f, chain(a40, dx, f, False), 4)[:3]; worst.append(np.abs(t / q - 1).max())
        print("%-12s engine %s  matrices %s  (without friction and heat loss %s)  engine with soft walls %s" % (n, np.round(t), np.round(q), np.round(q0), np.round(w)))
    print("largest difference of the first three resonances: %.1f%%, median over vowels %.1f%%" % (100 * max(worst), 100 * np.median(worst))); assert max(worst) < .015


if __name__ == "__main__":
    main(sys.argv[1])
