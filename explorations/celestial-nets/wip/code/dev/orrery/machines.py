"""Three machines made of gravitating bodies: one reads digits, one draws them, one writes text.

Each machine is a launch map, one flight (orrery/flight.py) and a read-out by observation:

  machine       input enters as                 the flight                    the answer is
  DigitReader   pinned masses: the image's ink  10 swarms of light moons      the class whose swarm's
                                                fall through the image        centre of mass ends highest
  DigitPainter  the class picks the launch      a few heavy bodies deflect    a photograph of the stars
                state, chance nudges the        a field of light stars        lit by a sheet of light
                heavy bodies
  TextWriter    each of the last characters     constellations, hidden        the character whose swarm's
                launches a constellation        bodies and moons: every body  centre of mass ends highest
                                                attracts every other body

Before the flight, trained numbers are looked up and added, and the input is scaled: the
reader multiplies each pixel's brightness by one mass-to-light ratio, the painter multiplies
its noise by one width per heavy body and axis. Masses are exponentials of trained numbers,
to keep them positive. Everything that depends on how the input and the trained numbers
interact happens in the flight. After it, the final state is observed: the mean height of
each swarm, or a photograph. The reader's pixels are pinned (an external field), so the reader
is not a closed system; the painter and the writer are. All pulls are mutual, so every machine
can be trained by the echo: set machine.grad = "echo" (default "autograd").

Reading a swarm: score = kappa * (mean height z of the swarm's moons), i.e. the height of its
centre of mass (the moons of a machine have equal masses). The highest swarm is the answer for
any kappa > 0, so for the reader, and for the writer at temperature 0, kappa only sets the unit
in which heights are measured for the training loss. For the writer's sampled text and for its
loss in nats per character, kappa is one trained number of the reading: it sets the size of the
reading noise relative to the heights (TextWriter.generate).
"""
import math

import torch
import torch.nn as nn

from . import gravity as gr
from .flight import fly
from .flight_gen import photograph_separable
from .newtonian import pixel_sites


def uniform_box(n, half_xy, half_z, g):
    """n points uniform in |x|, |y| <= half_xy, |z| <= half_z."""
    return (2 * torch.rand(n, 3, generator=g) - 1) * torch.tensor([half_xy, half_xy, half_z])


def ball(n, radius, g):
    """n points uniform in a ball."""
    d = torch.randn(n, 3, generator=g)
    return radius * d / d.norm(dim=-1, keepdim=True) * torch.rand(n, 1, generator=g) ** (1 / 3)


def spiral_directions(n):
    """n unit vectors spread evenly over the sphere (golden-angle spiral)."""
    i = torch.arange(n) + 0.5
    z = 1 - 2 * i / n
    phi = i * math.pi * (3 - math.sqrt(5))
    r = (1 - z * z).sqrt()
    return torch.stack([r * phi.cos(), r * phi.sin(), z], -1)


class Machine(nn.Module):
    """Shared settings: softening, time step, number of steps, and how gradients are found."""

    def __init__(self, eps, dt, n_steps, grad):
        super().__init__()
        self.eps, self.dt, self.n_steps, self.grad = eps, dt, n_steps, grad
        self.echoes, self.precision, self.engine = 2, torch.float64, "c"   # how the echo is flown (flight.py)

    def fly(self, q0, v0, m, src=None, msrc=None, *, n_massive, n_steps=None, dt=None):
        return fly(q0, v0, m, src, msrc, eps=self.eps, dt=self.dt if dt is None else dt, n_massive=n_massive,
                   n_steps=self.n_steps if n_steps is None else n_steps, grad=self.grad,
                   engine=self.engine, echoes=self.echoes, precision=self.precision)


def swarm_heights(q, n_swarms):
    """Heights z of the swarms' centres of mass. q: (B, n_swarms * moons, 3), grouped by swarm."""
    return q[..., 2].reshape(q.shape[0], n_swarms, -1).mean(-1)


class DigitReader(Machine):
    def __init__(self, side=28, n_classes=10, moons=25, n_steps=30, dt=0.1, eps=1.0,
                 init_height=3.0, init_speed=0.1, upsilon=0.5, grad="autograd", seed=0):
        super().__init__(eps, dt, n_steps, grad)
        g = torch.Generator().manual_seed(seed)
        self.side, self.n_classes, n = side, n_classes, n_classes * moons
        self.register_buffer("sites", pixel_sites(side))
        self.q0 = nn.Parameter(uniform_box(n, side / 2, init_height, g))
        self.v0 = nn.Parameter(init_speed * torch.randn(n, 3, generator=g))
        self.log_upsilon = nn.Parameter(torch.tensor(math.log(upsilon)))     # mass per unit brightness
        self.log_kappa = nn.Parameter(torch.tensor(0.0))
        # the moons do not pull on each other or on the pinned pixels, so their mass cancels
        self.register_buffer("moon_mass", torch.ones(n))

    def ink(self, img):
        """The image as pinned masses. Blank pixels exert no force and are left out."""
        light = img.reshape(img.shape[0], -1)
        if bool((light < 0).any()):
            raise ValueError("pixels must be >= 0: a negative pixel would be a negative, repelling mass")
        k = max(int((light > 0).sum(1).max()), 1)
        vals, idx = light.topk(k, dim=1)
        return self.sites[idx], vals * self.log_upsilon.exp()

    def final_state(self, img, n_steps=None, dt=None):
        B = img.shape[0]
        src, msrc = self.ink(img)
        return self.fly(self.q0.expand(B, -1, -1), self.v0.expand(B, -1, -1), self.moon_mass,
                        src, msrc, n_massive=0, n_steps=n_steps, dt=dt)

    def forward(self, img, n_steps=None, dt=None):
        q, _ = self.final_state(img, n_steps, dt)
        return self.log_kappa.exp() * swarm_heights(q, self.n_classes)


class DigitPainter(Machine):
    """Launch state of heavy body k for class c: A[c, k] + sigma_q[k] * xi, W[c, k] + sigma_v[k] * xi'.
    The numbers xi, xi' are the machine's only source of chance. They are drawn from a normal
    distribution with mean 0 and variance 1 or, after set_launch_distribution, from one normal
    distribution per class. Stars launch from Q[c], V[c] without any chance.
    The stars are light but not massless: their pull on the heavy bodies is what lets the echo
    measure the gradient of the heavy bodies' launch state and masses.
    The photograph (flight_gen.photograph_separable): each star lit by a sheet of light around
    the plane z = 0, with a Gaussian profile of thickness s_z, leaves a Gaussian spot of width s;
    the film saturates as 1 - exp(-b * light). b, s and s_z are three trained numbers shared by
    all classes and stars; they act after the flight."""

    def __init__(self, side=28, n_classes=10, stars=128, heavy=8, n_steps=30, dt=0.1, eps=1.0,
                 digit_half_width=10.0, height=2.0, heavy_mass=6.0, star_mass=0.01, sigma_q=1.0,
                 sigma_v=0.3, brightness=1.0, spot=1.0, depth_of_field=2.0, grad="autograd", seed=0):
        super().__init__(eps, dt, n_steps, grad)
        g = torch.Generator().manual_seed(seed)
        self.side, self.stars, self.heavy = side, stars, heavy
        self.register_buffer("sites", pixel_sites(side))
        self.register_buffer("star_mass", torch.full((stars,), star_mass))
        star0 = uniform_box(stars, digit_half_width, 0.0, g)
        heavy0 = uniform_box(heavy, digit_half_width, 0.0, g) + torch.tensor([0.0, 0.0, height])
        per_class = lambda x: nn.Parameter(x.expand(n_classes, -1, -1).clone())
        self.Q, self.V = per_class(star0), per_class(torch.zeros(stars, 3))
        self.A, self.W = per_class(heavy0), per_class(torch.zeros(heavy, 3))
        self.log_mass = nn.Parameter(torch.full((heavy,), math.log(heavy_mass)))
        self.log_sigma_q = nn.Parameter(torch.full((heavy, 3), math.log(sigma_q)))
        self.log_sigma_v = nn.Parameter(torch.full((heavy, 3), math.log(sigma_v)))
        self.log_b = nn.Parameter(torch.tensor(math.log(brightness)))
        self.log_s = nn.Parameter(torch.tensor(math.log(spot)))
        self.log_sz = nn.Parameter(torch.tensor(math.log(depth_of_field)))
        d = math.prod(self.noise_shape)
        self.register_buffer("noise_mean", torch.zeros(n_classes, d))
        self.register_buffer("noise_scale", torch.eye(d).expand(n_classes, -1, -1).clone())

    @property
    def noise_shape(self):
        return (2, self.heavy, 3)

    @torch.no_grad()
    def set_launch_distribution(self, y, xi):
        """Launch from normal distributions with the class means and covariances of the examples
        xi (n, 2, heavy, 3) with classes y (n,)."""
        for c in range(len(self.noise_mean)):
            x = xi[y == c].flatten(1).double()
            self.noise_mean[c] = x.mean(0)
            self.noise_scale[c] = torch.linalg.cholesky(torch.cov(x.T))

    def draw_noise(self, n, generator=None):
        return torch.randn(n, *self.noise_shape, generator=generator)

    def launch(self, y, xi):
        """Heavy bodies first, then the stars."""
        q_heavy = self.A[y] + self.log_sigma_q.exp() * xi[:, 0]
        v_heavy = self.W[y] + self.log_sigma_v.exp() * xi[:, 1]
        m = torch.cat([self.log_mass.exp(), self.star_mass])
        return torch.cat([q_heavy, self.Q[y]], 1), torch.cat([v_heavy, self.V[y]], 1), m

    def final_state(self, y, xi, n_steps=None, dt=None):
        q0, v0, m = self.launch(y, xi)
        return self.fly(q0, v0, m, n_massive=self.heavy, n_steps=n_steps, dt=dt)

    def forward(self, y, xi, n_steps=None, dt=None):
        """(B, 1, side, side) photographs in [-1, 1] for classes y (B,) and noise xi."""
        q, _ = self.final_state(y, xi, n_steps, dt)
        return photograph_separable(q[:, self.heavy:], self.sites, self.side, self.log_b, self.log_s, self.log_sz)

    def draw_launch(self, y, generator=None):
        """Random launch numbers xi for the classes y, (B, 2, heavy, 3)."""
        z = self.draw_noise(len(y), generator).flatten(1).to(self.noise_scale.dtype)
        return (self.noise_mean[y] + (self.noise_scale[y] @ z.unsqueeze(-1)).squeeze(-1)).view(-1, *self.noise_shape)

    @torch.no_grad()
    def sample(self, y, seed):
        return self(y, self.draw_launch(y, torch.Generator().manual_seed(seed)))


class TextWriter(Machine):
    """The last `window` characters launch constellations: body k of character c in slot j (slot 0
    is the newest character) starts at P[j] + Q[c, k] with velocity U[j] + V[c, k] and mass M[c, k].
    `hidden` further bodies start from trained states that do not depend on the text. The moons,
    `moons` per character type, are light. Everything attracts everything: a flight is one
    solution of the (softened) N-body problem. It predicts one character, so there is no causal
    mask and the system is closed."""

    def __init__(self, vocab, window=16, K=8, hidden=32, moons=4, n_steps=8, dt=0.25, eps=0.5,
                 slot_radius=1.5, slot_radius_step=0.1, shape_spread=0.5, core_radius=1.0,
                 body_mass=0.1, moon_mass=0.01, own_shapes=0, grad="autograd", seed=0):
        super().__init__(eps, dt, n_steps, grad)
        g = torch.Generator().manual_seed(seed)
        self.vocab, self.window, self.K, self.hidden, self.own = vocab, window, K, hidden, own_shapes
        self.first_moon = window * K + hidden
        shape = shape_spread * torch.randn(vocab, K, 3, generator=g)
        radius = slot_radius + slot_radius_step * torch.arange(window)
        # one table per slot for the newest own_shapes characters, one shared table for the rest
        tables = own_shapes + (own_shapes < window)
        self.register_buffer("table", torch.arange(window).clamp_max(tables - 1))
        self.Q = nn.Parameter(shape.expand(tables, -1, -1, -1).clone())
        self.V = nn.Parameter(torch.zeros(tables, vocab, K, 3))
        self.log_M = nn.Parameter(torch.full((tables, vocab, K), math.log(body_mass)))
        self.P = nn.Parameter(radius[:, None] * spiral_directions(window))
        self.U = nn.Parameter(torch.zeros(window, 3))
        self.Hq = nn.Parameter(ball(hidden, core_radius, g))
        self.Hv = nn.Parameter(torch.zeros(hidden, 3))
        self.log_Hm = nn.Parameter(torch.full((hidden,), math.log(body_mass)))
        self.O = nn.Parameter(ball(vocab * moons, core_radius, g))
        self.W = nn.Parameter(torch.zeros(vocab * moons, 3))
        self.log_kappa = nn.Parameter(torch.tensor(0.0))
        self.register_buffer("moon_mass", torch.full((vocab * moons,), moon_mass))

    def launch(self, idx):
        """idx: (B, window) character indices, oldest first."""
        B = idx.shape[0]
        entry = self.table, idx.flip(1)                        # newest character first
        q = (self.Q[entry] + self.P[None, :, None]).reshape(B, -1, 3)
        v = (self.V[entry] + self.U[None, :, None]).reshape(B, -1, 3)
        m = self.log_M.exp()[entry].reshape(B, -1)
        each = lambda x: x.expand(B, *x.shape)
        return (torch.cat([q, each(self.Hq), each(self.O)], 1), torch.cat([v, each(self.Hv), each(self.W)], 1),
                torch.cat([m, each(self.log_Hm.exp()), each(self.moon_mass)], 1))

    def final_state(self, idx, n_steps=None, dt=None):
        q0, v0, m = self.launch(idx)
        return self.fly(q0, v0, m, n_massive=m.shape[1], n_steps=n_steps, dt=dt)

    def forward(self, idx, n_steps=None, dt=None):
        """(B, vocab) scores for the character after each window idx (B, window)."""
        if idx.shape[1] != self.window:
            raise ValueError(f"need windows of {self.window} characters, got {idx.shape[1]}")
        q, _ = self.final_state(idx, n_steps, dt)
        return self.log_kappa.exp() * swarm_heights(q[:, self.first_moon:], self.vocab)

    @torch.no_grad()
    def generate(self, idx, n_new, pad, temperature=1.0, generator=None):
        """Append n_new characters to idx (1, L), one flight each. Short prompts are padded in
        front with character `pad`. The next character is the highest swarm after adding Gumbel
        noise to each height reading (scale temperature / kappa), which draws from
        softmax(score / temperature) exactly; temperature 0 takes the highest swarm."""
        for _ in range(n_new):
            w = idx[:, -self.window:]
            w = torch.cat([w.new_full((1, self.window - w.shape[1]), pad), w], 1)
            score = self(w)
            if temperature > 0:
                u = torch.rand(score.shape, generator=generator).clamp_min(torch.finfo(torch.float32).tiny)
                score = score - temperature * (-u.log()).log()
            idx = torch.cat([idx, score.argmax(-1, keepdim=True)], 1)
        return idx
