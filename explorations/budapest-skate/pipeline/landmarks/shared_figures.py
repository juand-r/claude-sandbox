"""Seated and lying figures for gables and monuments, made of the soft bodies of shared_g9 (Fig). Units: metres of a person of 1.8 m; they look towards -y.

    f = S.Fig(); sitter(f, robe=True, ...); f.draw(k, tris=900)"""
import numpy as np
import shared_g9 as S


def sitter(f, seat=0.48, robe=True, knees=((-0.17, 0.02), (0.17, 0.02)), feet=((-0.15, -0.52), (0.15, -0.52)), right=None, left=None, hat=None, hair=0.6, beard=0.0, look=0, nod=0, lean=0, twist=0, cloak=False, coat=False, wide=1.0):
    """Person sitting on something `seat` high, hips over (0, 0). knees: (x, height over the seat) of both; feet: (x, y) of both ankles. right (-x), left: (elbow, hand) measured from the hips.
    robe: skirt to the ground; otherwise trousers and boots. lean: upper body forwards (degrees); cloak: over the back down to the seat; coat: long skirts over the thighs."""
    z = seat + 0.10
    knee = [np.array((x, -0.46, seat + 0.07 + h)) for x, h in knees]; foot = [np.array((x, y, 0.09)) for x, y in feet]
    f.group(0.05, crease=0.012)
    for s, a, b in zip((-1, 1), knee, foot):
        S.leg(f, (s * 0.09, 0.0, z), tuple(a), tuple(b), 0.105)
        if coat:                                                   # skirts of a coat over the thighs
            f.chain([(s * 0.10, 0.02, z + 0.02, 0.15), (a[0] + s * 0.02, a[1] + 0.08, a[2] + 0.02, 0.115), (a[0] + s * 0.06, a[1] + 0.12, a[2] - 0.28, 0.09)])
    S.torso(f, z, lean=lean, twist=twist, wide=wide, group=False)
    with f.at(0, 0, z, pitch=lean, yaw=twist):
        for s, q in ((-1, right or ((-0.30, -0.06, 0.20), (-0.18, -0.36, 0.14))), (1, left or ((0.30, -0.06, 0.20), (0.18, -0.36, 0.14)))):
            S.arm(f, (s * 0.20, 0.0, 0.46), *q, 0.054, sleeve=0.0 if robe else 0.014)
        S.head(f, 0, -0.03, 0.75, yaw=look, nod=nod, hat=hat, hair=hair, beard=beard)
        if cloak:
            f.group(0.03, crease=0.012); f.cloth((0, 0.04, 0.50), (0, 0.16, -0.30), 0.20, 0.36, n=8, amp=0.15, thick=0.05, side=180, span=215, flat=1.1)
    if robe:
        f.group(0.05, crease=0.012)
        m, g = (knee[0] + knee[1]) / 2, (foot[0] + foot[1]) / 2; w = abs(knee[1][0] - knee[0][0]) / 2
        for a in knee:                                             # cloth over the thighs, sagging between them
            f.chain([(a[0] * 0.5, 0.02, z + 0.02, 0.15), (a[0], a[1] + 0.02, a[2] + 0.01, 0.105)])
        f.ell((m[0], -0.24, seat + 0.08), (0.10 + w, 0.26, 0.09))
        f.cloth((m[0], m[1] + 0.06, m[2] + 0.03), (g[0], g[1] + 0.10, 0.02), 0.12, 0.20, n=9, amp=0.17, flat=1.0 + 2.6 * w)
        f.group(0.03, crease=0.012); f.cloth((0, 0, z + 0.22), (0, 0, z - 0.06), 0.145, 0.20, n=9, amp=0.08, flat=1.2)


def lying(f, robe=True, hat=None, hair=0.5, beard=0.0, look=0, arms=0, rise=52):
    """Half lying figure on z = 0: hips at x = 0, the feet at x = 1.05, the upper body raised by `rise` degrees and propped on an arm on the side of -x."""
    f.group(0.05, crease=0.012)
    f.chain([(0.02, 0.0, 0.17, 0.15), (0.52, -0.08, 0.30, 0.095), (0.90, -0.04, 0.10, 0.060), (1.06, -0.10, 0.07, 0.045)])
    f.chain([(0.02, 0.05, 0.16, 0.14), (0.56, 0.08, 0.17, 0.095), (1.00, 0.06, 0.08, 0.055), (1.14, 0.00, 0.06, 0.040)])
    with f.at(0, 0, 0.17, roll=90 - rise):
        S.torso(f, 0.0, group=False)
        S.arm(f, (-0.20, 0.0, 0.44), *(((-0.36, -0.10, 0.24), (-0.34, -0.26, 0.06)) if arms == 0 else ((-0.42, -0.05, 0.30), (-0.52, -0.16, 0.16))), 0.055)
        S.arm(f, (0.20, 0.0, 0.44), *(((0.36, -0.14, 0.26), (0.44, -0.24, 0.02)) if arms == 0 else ((0.40, -0.10, 0.40), (0.56, -0.18, 0.56))), 0.055)
    a = np.radians(90 - rise); top = np.array((-np.sin(a) * 0.74, -0.02, 0.17 + np.cos(a) * 0.74))
    S.head(f, *top, yaw=look, hat=hat, hair=hair, beard=beard)
    if robe:
        f.group(0.05, crease=0.012); f.cloth((-0.05, 0.0, 0.20), (1.02, 0.0, 0.08), 0.17, 0.115, n=8, amp=0.16)
