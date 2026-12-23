"""Random transistor networks on engine T, compared with a slow model written from the definition.

The model below shares no code with tsim.c. It takes the rules at the top of that file
word by word: it lists every path from a supply to a net, one after the other. The two
must agree on every event, to the picosecond, with unknown values, feedback, fights,
floating nets, and inputs that change while other changes are still on their way. They
must also report the same number of fights and of floating nets.
"""
import itertools
import random

import numpy as np
import pytest
from bench import Engine

LOW, HIGH, UNKNOWN = 0, 1, 2
OHMS = {"n": (8840, 19960), "p": (58920, 21950)}       # as in tsim.c, for a transistor as long as wide, by the value it passes
MOST_INNER, MOST_INPUTS = 3, 4                         # what fits in a table


class Slow:
    """transistors: (type, strength, gate, end, end, width, length). Nets 0 and 1 are gnd and vdd."""

    def __init__(self, transistors, farads, values):
        self.nets, self.now, self.waiting, self.log = range(2, len(farads)), 0, {}, []
        self.value, self.fight, self.fights, self.floats = np.asarray(values).tolist(), {}, 0, 0
        self.cap = np.maximum(1, farads * np.float32(16.384) + np.float32(0.5)).astype(int).tolist()
        self.fets = [(kind, s, g, a, b, [10**9 // (ohm * l // w) for ohm in OHMS[kind]]) for kind, s, g, a, b, w, l in transistors]
        gates = {f[2] for f in self.fets}
        touched = {n: {f[0] for f in self.fets if n in f[3:5]} for n in self.nets}
        self.input = {n for n in self.nets if not touched[n]}
        self.inner = {n for n in self.nets if n not in gates and len(touched[n]) == 1}
        self.stages = [c for c in self.clusters() if self.is_stage(c)]

    def clusters(self):
        """Nets joined by transistors, whether these conduct or not."""
        rest, out = [n for n in self.nets if n not in self.input], []
        while rest:
            found = {rest[0]}
            while True:
                more = {n for f in self.fets if found & set(f[3:5]) for n in f[3:5] if n > 1} | found
                if more == found:
                    break
                found = more
            out.append(found)
            rest = [n for n in rest if n not in found]
        return out

    def is_stage(self, cluster):
        """One output, and small enough for a table. It is always worked out as a whole."""
        outputs, mine = cluster - self.inner, [f for f in self.fets if cluster & set(f[3:5])]
        if len(outputs) != 1 or len(cluster) > 1 + MOST_INNER or outputs & {f[2] for f in mine}:
            return False
        alive = [f for f in mine if f[2] > 1 or f[2] == (f[0] == "n")]
        return len({f[2] for f in alive if f[2] > 1}) <= MOST_INPUTS and cluster == {n for f in alive for n in f[3:5] if n > 1} | outputs

    def conducts(self, f):
        """0 no, 1 yes, 2 perhaps."""
        g = self.value[f[2]]
        return 2 if g == UNKNOWN else int(g == (f[0] == "n"))

    def links(self, among):
        """(net, other end, sure) -> [strength, conductance passing 0, passing 1]. Transistors side by side count as one."""
        out = {}
        for f in self.fets:
            kind, s, _, a, b, g = f
            on = self.conducts(f)
            for x, y in {(a, b), (b, a)}:
                if on and x in among and a != b:
                    old = out.get((x, y, on == 1), [0, 0, 0])
                    out[x, y, on == 1] = [max(old[0], s), old[1] + g[0], old[2] + g[1]]
        return out

    def group(self, n):
        found, todo = {n}, [n]
        while todo:
            x = todo.pop()
            for f in self.fets:
                if x in f[3:5] and self.conducts(f):
                    more = set(f[3:5]) - {0, 1} - found
                    found |= more
                    todo += more
        return found

    def work_out(self, group):
        links = self.links(group)
        certain = not any(self.conducts(f) == UNKNOWN for f in self.fets if group & set(f[3:5]))
        onward = {n: [] for n in [0, 1, *group]}       # where one can go from each net
        for (x, y, sure), (s, *_) in links.items():
            onward[y].append((x, s, sure))
        paths = {n: [] for n in group}                 # (supply, strengths at each net, nets on the way, all sure)

        def walk(supply, nets, strengths, sure):
            paths[nets[-1]].append((supply, strengths, nets, sure))
            for x, s, this_sure in onward[nets[-1]]:
                if x not in nets:
                    walk(supply, nets + [x], strengths + [min(strengths[-1], s)], sure and this_sure)
        for supply in (0, 1):
            for x, s, sure in onward[supply]:
                walk(supply, [x], [s], sure)
        best = {n: max([p[1][-1] for p in paths[n] if p[3]], default=0) for n in group}

        new = {}
        for n in group:
            seen = {supply for supply, strengths, nets, _ in paths[n] if all(s >= best[m] for s, m in zip(strengths, nets))}
            if len(seen) == 1 and (best[n] or self.value[n] in seen):
                new[n] = seen.pop()
            else:
                new[n] = UNKNOWN if seen else None     # None: nothing drives it
        way = {}                                       # net -> steps of its path: (net, ohms)
        for n in group:
            if new[n] not in (LOW, HIGH) or not best[n]:
                continue
            options = []
            for supply, strengths, nets, sure in paths[n]:
                if sure and supply == new[n] and all(s == best[m] and new[m] == supply for s, m in zip(strengths, nets)):
                    steps = [(m, 10**9 // links[m, k, True][1 + supply]) for m, k in zip(nets, [supply] + nets)]
                    options.append((sum(r for _, r in steps), steps))
            way[n] = min(options)[1]
        moving = [n for n in way if new[n] != self.value[n]]
        for n in group:
            self.floats += new[n] is None and n not in self.inner
            if new[n] is None or new[n] == self.value[n]:
                self.waiting.pop(n, None)
            elif new[n] == UNKNOWN:
                self.change(n, UNKNOWN, 1)
                self.fight[n] = certain
            else:                                      # each capacitor is charged through the part of its path that n shares
                rc = sum(self.cap[m] * sum(r for step, other in zip(way[n], way[m]) if step == other for r in [step[1]]) for m in moving)
                self.change(n, new[n], max(1, (rc + 2**13) >> 14))

    def change(self, n, v, delay):
        if n in self.inner:                            # nobody listens: it counts at once
            self.value[n] = v
        elif not (n in self.waiting and self.waiting[n][1] == v and self.waiting[n][0] <= self.now + delay):
            self.waiting[n] = self.now + delay, v

    def run(self, end):
        """All changes before the time `end`."""
        while self.waiting:
            time, n = min((t, n) for n, (t, _) in self.waiting.items())
            if time >= end:
                break
            self.now = time
            v = self.waiting.pop(n)[1]
            self.log.append((time, n, v))
            self.fights += v == UNKNOWN and n not in self.input and self.fight[n]
            self.value[n] = v
            near = {x for f in self.fets if f[2] == n for x in f[3:5] if x > 1}
            for stage in self.stages:
                near |= stage if near & stage else set()
            while near:
                group = self.group(min(near))
                near -= group
                self.work_out(group)
        self.now = end


def size(r):
    return r.randrange(3, 60), r.randrange(2, 9)       # width, length


def small(r):
    """Inputs, a few nets joined by transistors of all kinds, and inverters behind some of the nets."""
    inputs, inside = r.randrange(2, 5), r.randrange(1, 6)
    free = list(range(2 + inputs, 2 + inputs + inside))
    gates = [0, 1] + 6 * list(range(2, 2 + inputs)) + (3 * free if r.random() < 0.3 else [])       # feedback or not
    fets = []
    for _ in range(r.randrange(2, 14)):
        a = r.choice(free)
        b = r.choice([0, 1] + [n for n in free if n != a])
        fets.append((r.choice("np"), r.choice((1, 2, 3, 3)), r.choice(gates), *r.sample((a, b), 2), *size(r)))
    nets = 2 + inputs + inside
    for n in free:
        if r.random() < 0.6:
            fets += [("n", 3, n, 0, nets, *size(r)), ("p", 3, n, nets, 1, *size(r))]
            nets += 1
    return inputs, nets, fets


def shared_line(r):
    """One line with more neighbours than fit in a word, like a memory column: every
    neighbour is a net of its own with something that pulls it low or high."""
    inputs, line = 6, 8
    fets, nets = [], line + 1
    for _ in range(r.randrange(33, 70)):
        fets.append((r.choice("nnnp"), r.choice((1, 2, 2, 3)), r.randrange(2, 2 + inputs), *r.sample((line, nets), 2), *size(r)))
        for _ in range(r.randrange(1, 3)):
            fets.append((r.choice("np"), r.randrange(1, 4), r.choice((0, 1, *range(2, 2 + inputs))), *r.sample((nets, r.randrange(2)), 2), *size(r)))
        nets += 1
    fets += [("p", 1, r.choice((0, 2)), line, 1, *size(r)), ("n", 3, line, 0, nets, *size(r)), ("p", 3, line, nets, 1, *size(r))]
    return inputs, nets + 1, fets


def arrays(fets, farads):
    kind, strength, gate, a, b, w, l = zip(*fets)
    return {"type": np.array([k == "p" for k in kind], np.uint8), "strength": np.array(strength, np.uint8),
            "gate": np.array(gate, np.int32), "source": np.array(a, np.int32), "drain": np.array(b, np.int32),
            "width": np.array(w, np.uint16), "length": np.array(l, np.uint16), "cap": np.array(farads, np.float32)}


def random_moves(r, inputs):
    """(input, new value, time until the next one): often sooner than the network can settle."""
    return [(2 + r.randrange(inputs), r.choice((0, 1, 0, 1, 0, 1, 2)), r.choice((0, 1, r.randrange(400), 5000))) for _ in range(30)]


def compare(t, slow, moves):
    """Makes the same moves on both. Returns the events, which are the same."""
    t.log()
    t.settle(0)                                        # the time of the log starts here
    before = t.info
    for net, v, gap in moves:
        t.lib.t_drive(net, v)
        slow.waiting.pop(net, None)
        if slow.value[net] != v:
            slow.waiting[net] = slow.now, v
        t.wait(gap)
        slow.run(slow.now + gap)
        assert t.values().tolist() == slow.value
    log = [tuple(e) for e in t.events()[:, :3].tolist() if e[1] not in slow.inner]
    t.log(0)
    differences = [(a, b) for a, b in itertools.zip_longest(log, slow.log) if a != b]
    assert not differences, differences[0]
    assert [t.info[k] - before[k] for k in ("fights", "floats")] == [slow.fights, slow.floats]
    return log


@pytest.mark.parametrize("make, count, seed", [(small, 500, 0), (small, 500, 1), (small, 500, 2), (small, 500, 3), (shared_line, 15, 0), (shared_line, 15, 1)])
def test_random_networks(make, count, seed):
    r = random.Random(f"{make.__name__} {seed}")
    met = dict.fromkeys(("events", "inside", "unknown", "fights", "floats", "stages", "lines", "restless"), 0)
    for number in range(count):
        inputs, nets, fets = make(r)
        t = Engine([f"net {i}" for i in range(nets)], arrays(fets, [r.uniform(0.05, 60) for _ in range(nets)]))
        start = [2, 2] + [r.randrange(2) for _ in range(inputs)] + [2] * (nets - 2 - inputs)
        moves = random_moves(r, inputs)
        for reference in (0, 1):
            t.lib.t_reference(reference)
            t.inject(start)
            if t.problems().get("unstable"):           # a ring that never comes to rest: there is no state to start from
                met["restless"] += 1
                break
            slow = Slow(fets, t.arrays["cap"], t.values())       # nets that float at the start: the engine's guess holds for both
            assert len(slow.stages) == t.info["stages"]
            assert sum(map(len, slow.clusters())) == sum(map(len, slow.stages)) + t.info["lines"]
            log = compare(t, slow, moves)
            met["events"] += len(log)
            met["inside"] += sum(n not in slow.input for _, n, _ in log)
            met["unknown"] += sum(v == UNKNOWN for *_, v in log)
            met["fights"] += slow.fights
            met["floats"] += slow.floats
            met["stages"] += len(slow.stages)
            met["lines"] += t.info["lines"]
    t.lib.t_reference(0)
    print("\n" + make.__name__ + ": " + ", ".join(f"{v} {k}" for k, v in met.items()))
    assert met["inside"] > 5 * count and met["fights"] and met["restless"] < count / 20
