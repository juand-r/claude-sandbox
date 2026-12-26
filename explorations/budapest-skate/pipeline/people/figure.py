"""Skeletons and naked shapes of the three figures from which everybody in the streets is dressed: man, woman, child."""
import numpy as np

import shape as S

# Bones; the first three letters after the dot of a limb are not needed: L is the figure's left, which lies at -x.
BONES = ["pelvis", "spine", "chest", "neck", "head", "armL", "foreL", "handL", "armR", "foreR", "handR", "thighL", "shinL", "footL", "thighR", "shinR", "footR", "frontL", "frontR", "backL", "backR"]
NUMBER = {b: i for i, b in enumerate(BONES)}
PARENT = {"spine": "pelvis", "chest": "spine", "neck": "chest", "head": "neck", "armL": "chest", "foreL": "armL", "handL": "foreL", "armR": "chest", "foreR": "armR", "handR": "foreR",
          "thighL": "pelvis", "shinL": "thighL", "footL": "shinL", "thighR": "pelvis", "shinR": "thighR", "footR": "shinR", "frontL": "pelvis", "frontR": "pelvis", "backL": "pelvis", "backR": "pelvis"}
SPREAD = 20.0                                                      # degrees between the arms and the body in the pose in which everything is modelled

# hip, knee, ankle, shoulder: heights of the joints and their distance from the middle; upper, fore: lengths of the arm;
# torso: rows of (height, half width, front, back, middle z); leg: radii at hip, mid thigh, knee, calf, ankle; arm: radii at shoulder, mid, elbow, forearm, wrist
FIGURES = {
    "man": dict(tall=1.78, hip=(0.095, 0.93), knee=0.50, ankle=0.085, shoulder=(0.174, 1.388), upper=0.285, fore=0.255, neck=1.475, head=(1.662, -0.012), size=1.0, foot=1.0,
                torso=[(0.80, 0.150, 0.085, 0.100, 0.0), (0.88, 0.168, 0.105, 0.122, 0.0), (0.96, 0.168, 0.110, 0.122, 0.0), (1.05, 0.154, 0.112, 0.098, 0.0), (1.14, 0.150, 0.112, 0.090, 0.0),
                       (1.25, 0.164, 0.120, 0.104, 0.0), (1.35, 0.170, 0.110, 0.118, 0.005), (1.43, 0.116, 0.070, 0.095, 0.015), (1.50, 0.062, 0.050, 0.062, 0.025)],
                leg=(0.086, 0.078, 0.057, 0.057, 0.037), arm=(0.054, 0.049, 0.041, 0.042, 0.029), hand=1.10),
    "woman": dict(tall=1.665, hip=(0.088, 0.875), knee=0.47, ankle=0.080, shoulder=(0.149, 1.302), upper=0.265, fore=0.235, neck=1.385, head=(1.556, -0.012), size=0.955, foot=0.90,
                  torso=[(0.75, 0.150, 0.085, 0.105, 0.0), (0.83, 0.176, 0.100, 0.130, 0.0), (0.90, 0.170, 0.102, 0.122, 0.0), (1.00, 0.136, 0.098, 0.088, 0.0), (1.07, 0.126, 0.096, 0.080, 0.0),
                         (1.17, 0.140, 0.104, 0.090, 0.0), (1.26, 0.144, 0.096, 0.098, 0.005), (1.34, 0.100, 0.060, 0.080, 0.015), (1.41, 0.052, 0.042, 0.052, 0.022)],
                  leg=(0.084, 0.073, 0.052, 0.052, 0.033), arm=(0.045, 0.041, 0.035, 0.035, 0.024), hand=0.98),
    "child": dict(tall=1.27, hip=(0.066, 0.635), knee=0.345, ankle=0.060, shoulder=(0.117, 0.951), upper=0.195, fore=0.175, neck=1.015, head=(1.160, -0.010), size=0.93, foot=0.72,
                  torso=[(0.53, 0.105, 0.062, 0.075, 0.0), (0.60, 0.122, 0.082, 0.092, 0.0), (0.67, 0.122, 0.088, 0.088, 0.0), (0.74, 0.114, 0.092, 0.074, 0.0), (0.80, 0.112, 0.090, 0.070, 0.0),
                         (0.88, 0.118, 0.086, 0.078, 0.0), (0.94, 0.118, 0.078, 0.080, 0.003), (0.995, 0.082, 0.050, 0.064, 0.010), (1.04, 0.044, 0.036, 0.042, 0.016)],
                  leg=(0.060, 0.054, 0.042, 0.042, 0.029), arm=(0.036, 0.033, 0.029, 0.029, 0.021), hand=0.76),
}


class Figure:
    def __init__(self, name):
        self.name = name
        self.__dict__.update(FIGURES[name])
        a = np.radians(SPREAD)
        down = np.array([np.sin(a), -np.cos(a), 0])
        J = self.joint = {}
        hx, hy = self.hip
        sx, sy = self.shoulder
        J["pelvis"] = np.array([0, hy + 0.03, 0.0])
        J["spine"] = np.array([0, hy + 0.10 * hy, 0.01])
        J["chest"] = np.array([0, hy + 0.62 * (sy - hy), 0.012])
        J["neck"] = np.array([0, self.neck, 0.022])
        J["head"] = np.array([0, self.head[0] - 0.095 * self.size, 0.012])
        for s, x in (("L", -1), ("R", 1)):
            m = np.array([x, 1, 1])
            J["arm" + s] = np.array([sx, sy, 0.012]) * m
            J["fore" + s] = J["arm" + s] + down * self.upper * m
            J["hand" + s] = J["fore" + s] + down * self.fore * m
            J["thigh" + s] = np.array([hx, hy, 0.0]) * m
            J["shin" + s] = np.array([hx, self.knee, 0.0]) * m
            J["foot" + s] = np.array([hx, self.ankle, 0.012]) * m
            J["front" + s] = J["back" + s] = J["thigh" + s]
        self.down = down

    def arm_at(self, t):
        """Point on the axis of the right arm: 0 shoulder, 1 elbow, 2 wrist, beyond 2 the hand."""
        J = self.joint
        return J["armR"] + (J["foreR"] - J["armR"]) * t if t < 1 else J["foreR"] + (J["handR"] - J["foreR"]) * (t - 1)

    def torso_shape(self, grow=0.0, rows=None, power=2.35):
        """grow: distance from the skin, a number or (height, distance) pairs."""
        r = np.array(rows or self.torso, float)
        r0 = r[:, 0].copy()
        g = np.interp(r0, *np.array(sorted(grow), float).T) if isinstance(grow, (list, tuple)) else grow
        r[:, 1] += g
        r[:, 2] += g
        r[:, 3] += g
        d, (x, y), n = float(np.interp(self.shoulder[1], r0, np.broadcast_to(g, r0.shape))), self.shoulder, self.neck
        neck = S.both(S.tube([(0.02, n + 0.010, 0.026), (x * 0.52, y + (n - y) * 0.50, 0.020), (x * 0.96, y + 0.002, 0.012)], np.array((0.034, 0.035, 0.043)) * self.tall / 1.78 + d))       # from the neck to the shoulder: it falls by some 20 degrees
        return lambda p, a=S.loft(r, power): S.smin(a(p), neck(p), 0.05)

    def arm_shape(self, grow=0.0, to=2.0, start=0.0, loose=0.0):
        """Both arms down to `to`; loose: more room at the lower end."""
        at = [t for t in (0, 0.5, 1, 1.45, 2) if start <= t < to - 0.02] + [to]
        r = np.interp(at, (0, 0.5, 1, 1.45, 2), self.arm) + grow + loose * np.clip((np.array(at) - start) / max(to - start, 0.1), 0, 1)
        t = S.tube([self.arm_at(t) for t in at], r)
        end = self.arm_at(to)
        return S.both(S.cut(t, end, self.down, 0.008))

    def leg_shape(self, radii, down_to, fore=0.0, cut=True):
        """Both legs; radii: [(height, radius, z)], from the hip to the hem."""
        hx = self.hip[0]
        pts = [(hx * (1 if y > self.knee else 0.98), y, z) for y, r, z in radii]
        t = S.tube(pts, [r for _, r, _ in radii], deep=1.0)
        return S.both(S.cut(t, (0, down_to, 0), (0, -1, 0), 0.006) if cut else t)

    def bare_legs(self, down_to=0.0, grow=0.0):
        a, b, c, d, e = np.array(self.leg) + grow
        k, an, h = self.knee, self.ankle, self.hip[1]
        return self.leg_shape([(h - 0.02, a, 0.0), (h * 0.62 + k * 0.38, b, -0.006), (k, c, 0.0), (k * 0.70 + an * 0.3, d, 0.016), (an + 0.05, e, 0.012), (an - 0.02, e, 0.012)], down_to, cut=False)

    # ---- head ------------------------------------------------------------------------------------------------------
    def head_local(self, f):
        """Shape given in the frame of an adult's head (origin in its middle) -> the same on this figure."""
        c, s = np.array([0, self.head[0], self.head[1]]), self.size
        return lambda p: f((p - c) / s) * s

    def skull(self, grow=0.0, k=0.03):
        soft = self.name != "man"
        parts = [S.ball((0, 0.026, 0.012), (0.077 + grow, 0.090 + grow, 0.095 + grow)), S.ball((0, -0.030, -0.022), (0.061 + grow, 0.084 + grow, 0.070 + grow))]
        return self.head_local(lambda p: S.union(p, k, *parts))

    def face(self):
        """Head with face, ears and neck."""
        man, child = self.name == "man", self.name == "child"
        jaw, chin, nose, brow = (1.0, 1.0, 1.0, 1.0) if man else (0.86, 0.82, 0.74, 0.45) if not child else (0.88, 0.70, 0.55, 0.25)

        def f(p):
            m = p * np.array([1.0, 1, 1])
            m[:, 0] = np.abs(m[:, 0])
            d = S.ball((0, 0.026, 0.012), (0.076, 0.089, 0.094))(m)
            d = S.smin(d, S.ball((0, 0.040, -0.022), (0.060, 0.056, 0.068))(m), 0.03)                              # forehead
            d = S.smin(d, S.ball((0, -0.030, -0.024), (0.059, 0.080, 0.066))(m), 0.03)
            d = S.smin(d, S.ball((0.040 * jaw, -0.062, -0.006), (0.022, 0.028, 0.032))(m), 0.03)
            d = S.smin(d, S.ball((0, -0.099, -0.064), (0.024 * jaw, 0.016, 0.018 * chin))(m), 0.028)
            d = S.smin(d, S.ball((0.036, -0.026, -0.058), (0.021, 0.017, 0.018 if man else 0.020))(m), 0.026)     # cheekbone
            d = S.smin(d, S.ball((0.031, -0.050, -0.052), (0.020, 0.022, 0.019 if man else 0.021))(m), 0.026)     # cheek
            d = S.smin(d, S.ball((0.026, 0.021, -0.077), (0.024, 0.008, 0.007 * brow + 0.004))(m), 0.022)
            d = S.smax(d, -S.ball((0.031, 0.001, -0.104), (0.018, 0.012, 0.0185))(m), 0.018)
            d = S.smin(d, S.ball((0.031, -0.001, -0.0775), (0.0145, 0.0085, 0.0105))(m), 0.006)
            n = S.tube([(0, 0.010, -0.090), (0, -0.018, -0.099 - 0.004 * nose), (0, -0.031, -0.100 - 0.012 * nose)], (0.0065, 0.0075, 0.0095 * (0.7 + 0.3 * nose)))(m)
            d = S.smin(d, n, 0.014)
            d = S.smin(d, S.ball((0.0095, -0.036, -0.097), (0.0068, 0.0055, 0.009))(m), 0.008)
            d = S.smin(d, S.ball((0, -0.063, -0.0885), (0.021, 0.0050, 0.0085))(m), 0.008)
            d = S.smin(d, S.ball((0, -0.0735, -0.0865), (0.017, 0.0055, 0.0085))(m), 0.007)
            d = S.smax(d, -S.ball((0, -0.0683, -0.100), (0.020, 0.0012, 0.010))(m), 0.004)
            ear = S.ball((0.076, -0.010, 0.010), (0.0085, 0.030, 0.018))(m)
            ear = S.smax(ear, -S.ball((0.087, -0.008, 0.006), (0.006, 0.017, 0.009))(m), 0.006)
            return S.smin(d, ear, 0.008)
        head = self.head_local(f)
        nk, hd = self.neck, self.head[0]
        r = {"man": 0.060, "woman": 0.047, "child": 0.041}[self.name]
        neck = S.tube([(0, nk - 0.05, 0.030), (0, nk + 0.03, 0.022), (0, hd - 0.06 * self.size, 0.010)], (r * 1.12, r, r * 0.98))
        return lambda p: S.smin(head(p), neck(p), 0.022)

    # ---- hands and feet --------------------------------------------------------------------------------------------
    def hands(self):
        """Relaxed hands: palm to the thigh, fingers a little bent, thumb forward."""
        w, d, h = self.joint["handR"], self.down, self.hand
        side = np.array([d[1] * -1, d[0], 0])                       # away from the body, at right angles to the arm
        at = lambda along, out, fore: w + (d * along - np.array([-side[0], -side[1], 0]) * out) * h + np.array([0, 0, -fore]) * h
        shapes = [S.tube([at(-0.03, 0, 0), at(0.02, 0, 0)], (self.arm[4], self.arm[4])), S.tube([at(0.03, 0.0, 0.012), at(0.085, 0.002, 0.020)], (0.022 * h, 0.017 * h)), S.tube([at(0.03, 0.0, -0.012), at(0.082, 0.002, -0.020)], (0.022 * h, 0.017 * h))]
        for i, (x, l) in enumerate(((0.028, 0.072), (0.010, 0.082), (-0.009, 0.076), (-0.026, 0.060))):
            bend = 0.018 + 0.007 * i                                # the little finger bends most
            shapes.append(S.tube([at(0.083, 0.004, x), at(0.083 + l * 0.52, -0.003 - 0.2 * bend, x * 1.05), at(0.083 + l * 0.94, -0.004 - bend, x)], np.array((0.0096, 0.0090, 0.0074)) * h))
        thumb = S.tube([at(0.025, -0.004, 0.024), at(0.060, -0.014, 0.046), at(0.092, -0.020, 0.052)], np.array((0.014, 0.0105, 0.0080)) * h)
        return S.both(lambda p: S.smin(S.union(p, 0.0055, *shapes), thumb(p), 0.012))

    def foot_plan(self, grow=0.0, high=1.0, toe=1.0, top=0.0):
        """Shoe-shaped solid from the heel to the toe, on the ground."""
        hx, s = self.hip[0] * 0.98, self.foot
        g = grow
        yaw = 0.12                                                  # the toes point a little outwards
        def at(x, y, z):
            return (hx + x * s + yaw * -z * s, y * s, z * s)
        shapes = [S.ball(at(0, 0.036, 0.050), np.array((0.036 + g, 0.050 * high + g, 0.042 + g)) * s), S.ball(at(0.002, 0.040, -0.030), np.array((0.040 + g, 0.052 * high + g, 0.075 + g)) * s),
                  S.ball(at(0.004, 0.026, -0.115), np.array((0.047 + g, 0.036 + g, 0.066 + g)) * s), S.ball(at(-0.002, 0.020, -0.165), np.array((0.038 * toe + g, 0.026 + g, 0.036 + g)) * s)]
        return lambda p: S.union(p, 0.03 * s, *shapes)
