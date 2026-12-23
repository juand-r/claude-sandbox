"""Single-flight image generator: a sample is one gravitational flight from one initial
condition, read out as a photograph of where the stars end up.

The model (class-conditional; images in [-1, 1]; G = 1; pixel spacing 1, see pixel_sites):
  * K heavy bodies with trainable positive masses m_k, shared by all classes. Their launch
    state is class-dependent plus noise:
        q_k = A[c, k] + sigma_q[k] * xi_q[k],     v_k = W[c, k] + sigma_v[k] * xi_v[k],
    with xi_q, xi_v ~ N(0, I) of shape (K, 3) each and trainable positive noise scales
    sigma_q, sigma_v of shape (K, 3) (one per body and axis). The noise xi = (xi_q, xi_v),
    a tensor of shape (2, K, 3) per sample, is the generator's only random input.
  * N_s stars: massless test particles launched from class-dependent trainable positions
    Q[c] and velocities V[c]. No noise enters the stars directly.
  * One flight of n_steps kick-drift-kick leapfrog steps of size dt (orrery/gravity.py): the
    heavy bodies attract each other (softened mutual gravity, pair_accel) and the stars
    (cross_accel); the stars feel only the heavy bodies and do not pull on anything.
  * Read-out: the photograph of the stars' final positions (orrery.newtonian_flow.photograph,
    the same function NewtonianFlow uses): Gaussian spots of width s, dimmed by the distance
    from the plane z = 0 as if lit by a sheet of light of thickness s_z (called depth of field
    in the code's argument names, which is a misnomer: the spot does not widen), saturating
    exposure with brightness b.
    The heavy bodies are not photographed.

So the noise acts only through gravity: it moves the heavy bodies, which bend the stars'
paths. With n_steps = 0 there is no flight, the photograph is of the launch positions Q[c],
and every sample of a class is the same image (the no-flight control).

Initial values (every class starts from the same launch configuration; training separates
them). Units are pixels and model time units:
  * Stars: x, y uniform over the digit area |x|, |y| <= DIGIT_HALF_WIDTH, z = 0 (in focus),
    at rest.
  * Heavy bodies: x, y uniform over the same area, at height body_height = 2 above the
    plane, at rest on average; mass 6 each; sigma_q = 1 and sigma_v = 0.3 = sigma_q / T on
    every axis (the launch velocity noise moves a body by about as much over the flight
    T = n_steps dt = 3 as the position noise).
  * Camera: b = 1, s = 1 pixel, s_z = 2 (the bodies lift the stars during the flight; with
    s_z = 1 most of them would fade).
  Measured at these values (seed 0, class 0, 256 noise draws): one flight moves a star by
  2.2 pixels in x, y on average (median 2.0, 90th percentile 4.0) and lifts it to z = 1.6
  (mean depth-of-field factor 0.71); the noise changes a star's final x, y position by
  1.3 pixels (standard deviation over draws); two samples differ by 7.7 in pixel L2 (real
  test digits of one class: 13 to 19, experiments/diversity.py).
"""
import math

import torch
import torch.nn as nn

from . import gravity as gr
from .newtonian import pixel_sites
from .newtonian_flow import photograph

# MNIST digits are size-normalised into a 20 x 20 pixel box centred in the 28 x 28 image,
# i.e. |x|, |y| <= 10 in pixel_sites coordinates.
DIGIT_HALF_WIDTH = 10.0


def photograph_separable(q, sites, side, log_b, log_s, log_sz):
    """The function newtonian_flow.photograph computes, evaluated through the product structure
    of the pixel grid. A Gaussian spot exp(-|p - q|^2 / 2 s^2) factorises into
    exp(-(x_p - q_x)^2 / 2 s^2) exp(-(y_p - q_y)^2 / 2 s^2), and the pixel centres are all pairs
    (x of a column, y of a row), so the light of all pixels is one (side x H) @ (H x side)
    matrix product per image.

    Measured on 1 thread with 128 stars: about 14 times faster than photograph; agrees with it
    to 4e-14 in float64 and 2e-5 in float32 (photograph's |a|^2 + |b|^2 - 2 a.b distances lose a
    few digits in float32). FlightGenerator uses it only to rank IMLE candidates during training;
    DigitPainter (orrery/machines.py) uses it for its output. FlightGenerator's
    output (forward, sample) always uses photograph.
    """
    xs, ys = sites[:side, 0], sites[::side, 1]          # x of the columns, y of the rows
    s2, sz2 = (2 * log_s).exp(), (2 * log_sz).exp()
    gx = (-((q[..., 0:1] - xs) ** 2) / (2 * s2)).exp()                   # (B, H, side)
    gy = (-((q[..., 1:2] - ys) ** 2) / (2 * s2)).exp()                   # (B, H, side)
    dof = (-(q[..., 2:3] ** 2) / (2 * sz2)).exp()                        # (B, H, 1)
    light = (gy * dof).transpose(1, 2) @ gx                               # (B, rows, columns)
    ink = 1 - (-log_b.exp() * light).exp()
    return (2 * ink - 1).view(-1, 1, side, side)


class FlightGenerator(nn.Module):
    def __init__(self, side=28, n_stars=128, n_bodies=8, n_steps=30, dt=0.1, eps=1.0, n_classes=10,
                 body_height=2.0, body_mass=6.0, sigma_q=1.0, sigma_v=0.3,
                 brightness=1.0, spot_size=1.0, depth_of_field=2.0, seed=0):
        super().__init__()
        g = torch.Generator().manual_seed(seed)
        self.side, self.n_stars, self.n_bodies = side, n_stars, n_bodies
        self.n_steps, self.dt, self.eps = n_steps, dt, eps
        self.register_buffer("sites", pixel_sites(side))
        C, N, K = n_classes, n_stars, n_bodies
        stars = torch.zeros(N, 3)
        stars[:, :2] = (torch.rand(N, 2, generator=g) * 2 - 1) * DIGIT_HALF_WIDTH
        bodies = torch.full((K, 3), body_height)
        bodies[:, :2] = (torch.rand(K, 2, generator=g) * 2 - 1) * DIGIT_HALF_WIDTH
        self.Q = nn.Parameter(stars.expand(C, -1, -1).clone())     # star launch positions
        self.V = nn.Parameter(torch.zeros(C, N, 3))                # star launch velocities
        self.A = nn.Parameter(bodies.expand(C, -1, -1).clone())    # mean body launch positions
        self.W = nn.Parameter(torch.zeros(C, K, 3))                # mean body launch velocities
        self.log_mass = nn.Parameter(torch.full((K,), math.log(body_mass)))
        self.log_sigma_q = nn.Parameter(torch.full((K, 3), math.log(sigma_q)))
        self.log_sigma_v = nn.Parameter(torch.full((K, 3), math.log(sigma_v)))
        self.log_b = nn.Parameter(torch.tensor(math.log(brightness)))
        self.log_s = nn.Parameter(torch.tensor(math.log(spot_size)))
        self.log_sz = nn.Parameter(torch.tensor(math.log(depth_of_field)))

    @property
    def noise_shape(self):
        """Shape of one sample's noise: (position or velocity, body, axis)."""
        return (2, self.n_bodies, 3)

    def draw_noise(self, n, generator=None):
        """n samples of the noise xi ~ N(0, I), shape (n, 2, K, 3); global RNG if no generator."""
        return torch.randn(n, *self.noise_shape, generator=generator, dtype=self.Q.dtype)

    def masses(self):
        return self.log_mass.exp()

    def launch(self, y, xi):
        """Initial state of stars and heavy bodies for classes y (B,) and noise xi (B, 2, K, 3):
        positions and velocities of shape (B, N_s + K, 3), stars first."""
        xi_q, xi_v = xi.unbind(1)
        q_bodies = self.A[y] + self.log_sigma_q.exp() * xi_q
        v_bodies = self.W[y] + self.log_sigma_v.exp() * xi_v
        return torch.cat([self.Q[y], q_bodies], 1), torch.cat([self.V[y], v_bodies], 1)

    def accel(self, q):
        """Accelerations of the combined state q (B, N_s + K, 3): heavy bodies pull each other
        and the stars; stars are massless and pull nothing."""
        m = self.masses()
        stars, bodies = q[:, :self.n_stars], q[:, self.n_stars:]
        a_stars = gr.cross_accel(stars, bodies, m, 1.0, self.eps)
        a_bodies = gr.pair_accel(bodies, m, 1.0, self.eps)
        return torch.cat([a_stars, a_bodies], 1)

    def flight(self, y, xi, n_steps=None, dt=None, trajectory=False):
        """One flight from the launch state. Returns final (q, v), each (B, N_s + K, 3), stars
        first; with trajectory, also the (n_steps + 1, B, N_s + K, 3) position snapshots."""
        n_steps = self.n_steps if n_steps is None else n_steps
        dt = self.dt if dt is None else dt
        q, v = self.launch(y, xi)
        return gr.leapfrog(q, v, self.accel, dt, n_steps, trajectory=trajectory)

    def photograph(self, stars):
        """Photograph of star positions (B, N_s, 3) -> (B, 1, side, side) in [-1, 1]."""
        return photograph(stars, self.sites, self.side, self.log_b, self.log_s, self.log_sz)

    def forward(self, y, xi, n_steps=None, dt=None):
        """Images (B, 1, side, side) for classes y (B,) and noise xi (B, 2, K, 3)."""
        q, _ = self.flight(y, xi, n_steps=n_steps, dt=dt)
        return self.photograph(q[:, :self.n_stars])

    def forward_fast(self, y, xi):
        """forward() with photograph_separable: the same images up to float rounding, faster.
        For ranking IMLE candidates during training only."""
        q, _ = self.flight(y, xi)
        return photograph_separable(q[:, :self.n_stars], self.sites, self.side,
                                    self.log_b, self.log_s, self.log_sz)

    @torch.no_grad()
    def sample(self, y, seed):
        """One flight per label in y, with noise drawn from a generator seeded with seed."""
        return self(y, self.draw_noise(len(y), torch.Generator().manual_seed(seed)))
