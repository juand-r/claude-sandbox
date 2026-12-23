"""Level 0: a classifier that is nothing but a Newtonian N-body system.

Physical setup (3-D space, G = 1, Plummer softening eps):
  * The image is a fixed mass distribution. Pixel p sits at a site on the z = 0 plane
    (grid spacing 1, centred at the origin) and has mass  Upsilon * brightness_p,
    with a trainable mass-to-light ratio Upsilon. The pixel masses do not move.
  * H probe bodies start at trainable positions q0 and velocities v0. They are test
    particles (massless) by default, or have trainable masses and attract each other.
  * The system evolves for n_steps leapfrog steps of size dt.
  * Readout: "linear" maps the measured final positions and velocities of the probes
    to class scores with one linear layer. "moons" is fully physical: one extra body
    per class (or a group of moons_per_class bodies), and the class score is the height (z)
    that body (or the group's centre of mass) reaches at the end.
    "field" is a control with no dynamics: the features are the image's gravitational
    field at the probes' initial positions, which is linear in the pixel brightness.

Trainable parameters are therefore only: initial conditions, masses, Upsilon (and the
readout). No neural network anywhere in the dynamics.
"""
import math

import torch
import torch.nn as nn

from . import gravity as gr


def pixel_sites(side: int) -> torch.Tensor:
    """(side*side, 3) positions of pixel centres on the z = 0 plane, image upright."""
    r = torch.arange(side, dtype=torch.float32)
    rows, cols = torch.meshgrid(r, r, indexing="ij")
    c = (side - 1) / 2
    return torch.stack([cols - c, c - rows, torch.zeros_like(rows)], -1).reshape(-1, 3)


class NewtonianComputer(nn.Module):
    def __init__(self, side=28, n_probes=64, n_steps=30, dt=0.1, eps=1.0, interacting=False,
                 learn_sites=False, readout="linear", n_classes=10, init_height=3.0,
                 init_speed=0.1, upsilon=0.5, probe_mass=0.5, n_sources=None, kernel="plain", seed=0,
                 moons_per_class=1):
        super().__init__()
        # n_sources: fixed number of pixel sources per image (static shapes for torch.compile);
        # None = the largest nonzero count in each batch. kernel: "plain" (autograd) or "fused".
        self.n_sources, self.kernel = n_sources, kernel
        g = torch.Generator().manual_seed(seed)
        self.side, self.n_steps, self.dt, self.eps = side, n_steps, dt, eps
        self.interacting, self.readout_kind, self.n_classes = interacting, readout, n_classes
        sites = pixel_sites(side)
        if learn_sites:
            self.sites = nn.Parameter(sites)
        else:
            self.register_buffer("sites", sites)
        self.log_upsilon = nn.Parameter(torch.tensor(math.log(upsilon)))
        self.moons_per_class = moons_per_class
        n_bodies = n_probes + (n_classes * moons_per_class if readout == "moons" else 0)
        self.n_probes, self.n_bodies = n_probes, n_bodies
        half = side / 2
        q0 = torch.empty(n_bodies, 3)
        q0[:, :2] = (torch.rand(n_bodies, 2, generator=g) * 2 - 1) * half
        q0[:, 2] = (torch.rand(n_bodies, generator=g) * 2 - 1) * init_height
        self.q0 = nn.Parameter(q0)
        self.v0 = nn.Parameter(init_speed * torch.randn(n_bodies, 3, generator=g))
        if interacting:
            self.log_mass = nn.Parameter(torch.full((n_bodies,), math.log(probe_mass)))
        if readout == "linear":
            self.readout = nn.Linear(6 * n_probes, n_classes)
        elif readout == "field":
            self.readout = nn.Linear(3 * n_probes, n_classes)
        elif readout == "moons":
            self.log_kappa = nn.Parameter(torch.tensor(0.0))   # unit of the height measurement
        else:
            raise ValueError(readout)

    def sources(self, img):
        """Pixel masses as sources. Only nonzero pixels are kept (exact: zero mass exerts
        no force); the batch is padded to the largest nonzero count with zero masses."""
        light = img.reshape(img.shape[0], -1)
        k = self.n_sources or max(int((light > 0).sum(1).max()), 1)
        vals, idx = light.topk(k, dim=1)
        return self.sites[idx], vals * self.log_upsilon.exp()

    def accel_fn(self, src, msrc):
        B = src.shape[0]
        mask = gr.pair_mask(self.n_bodies, device=src.device, dtype=src.dtype) if self.interacting else None
        fused = self.kernel == "fused"
        def accel(q):
            if fused:
                a = gr.plummer_accel(q, src, msrc, 1.0, self.eps)
            else:
                a = gr.cross_accel(q, src, msrc, 1.0, self.eps)
            if self.interacting:
                m = self.log_mass.exp().expand(B, -1)
                if fused:
                    a = a + gr.plummer_accel(q, q, m, 1.0, self.eps, mask)
                else:
                    a = a + gr.pair_accel(q, m, 1.0, self.eps)
            return a
        return accel

    def simulate(self, img, n_steps=None, dt=None, trajectory=False):
        n_steps = n_steps or self.n_steps
        dt = dt or self.dt
        src, msrc = self.sources(img)
        B = src.shape[0]
        q = self.q0.expand(B, -1, -1)
        v = self.v0.expand(B, -1, -1)
        return gr.leapfrog(q, v, self.accel_fn(src, msrc), dt, n_steps, trajectory=trajectory)

    def logits_from_state(self, q, v):
        if self.readout_kind == "linear":
            H = self.n_probes
            feats = torch.cat([q[:, :H], v[:, :H]], -1).reshape(q.shape[0], -1)
            return self.readout(feats)
        z = q[:, self.n_probes:, 2]                       # moons are grouped by class, class-major
        if self.moons_per_class > 1:                      # equal masses: mean height = centre of mass
            z = z.reshape(z.shape[0], self.n_classes, self.moons_per_class).mean(-1)
        return self.log_kappa.exp() * z

    def features(self, img, n_steps=None, dt=None):
        """The measured quantities the linear readout sees."""
        if self.readout_kind == "field":
            src, msrc = self.sources(img)
            q0 = self.q0.expand(src.shape[0], -1, -1)
            return self.accel_fn(src, msrc)(q0).reshape(src.shape[0], -1)
        q, v = self.simulate(img, n_steps, dt)
        H = self.n_probes
        return torch.cat([q[:, :H], v[:, :H]], -1).reshape(q.shape[0], -1)

    def forward(self, img, n_steps=None, dt=None):
        if self.readout_kind in ("linear", "field"):
            return self.readout(self.features(img, n_steps, dt))
        q, v = self.simulate(img, n_steps, dt)
        return self.logits_from_state(q, v)

    @torch.no_grad()
    def energy(self, img, q, v):
        """Total energy of the moving bodies in the image field plus their mutual energy.
        For test particles the 'mass' of each probe is 1 (energy per unit mass)."""
        src, msrc = self.sources(img)
        B = src.shape[0]
        m = self.log_mass.exp().expand(B, -1) if self.interacting else torch.ones(B, self.n_bodies)
        E = gr.kinetic_energy(v, m) + gr.cross_potential(q, m, src, msrc, 1.0, self.eps)
        if self.interacting:
            E = E + gr.pair_potential(q, m, 1.0, self.eps)
        return E
