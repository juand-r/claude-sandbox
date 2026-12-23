"""Checks of the Level 0 language model's read-outs (orrery/newtonian_lm.py), mainly the moons.

Small models in float64, with every parameter moved off its initial value: P starts on a line
and U, V, W at zero, which could hide mistakes (for example a wrong launch height).
"""
import json
import sys
from pathlib import Path

import pytest
import torch

from orrery import gravity as gr
from orrery.newtonian_lm import NewtonianLM, READOUTS

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments"))

VOCAB, CTX, K, N_STEPS = 11, 12, 3, 4
JITTER = 0.3                        # scale of the random perturbation added to every parameter
SAME = dict(rtol=0, atol=1e-12)     # float64 agreement for quantities that must be identical
CHANGED = 1e-8                      # a real dependence: far above float64 rounding, far below the effects here
REFERENCE_TOL = 1e-10               # moons vs the independent (bodies + moons)^2 integration
EXPORT_TOL = 1e-9                   # model vs the model rebuilt from its exported numbers
VAL_TOL = 1e-4                      # validation loss vs the trained run's recorded value


@pytest.fixture(autouse=True)
def one_thread():
    n = torch.get_num_threads()
    torch.set_num_threads(1)
    yield
    torch.set_num_threads(n)


def small_lm(readout, n_steps=N_STEPS, seed=0):
    torch.manual_seed(seed)
    lm = NewtonianLM(VOCAB, ctx_len=CTX, K=K, n_steps=n_steps, readout=readout).double()
    with torch.no_grad():
        for p in lm.parameters():
            p.add_(JITTER * torch.randn_like(p))
    return lm


def tokens(B=3, N=CTX, seed=1):
    return torch.randint(0, VOCAB, (B, N), generator=torch.Generator().manual_seed(seed))


@pytest.mark.parametrize("readout", READOUTS)
def test_causal(readout):
    """The logits at position i depend on tokens 0..i only: changing every later token leaves
    them unchanged; changing token i, an earlier one, or token 0 changes them in every window."""
    lm = small_lm(readout)
    idx = tokens()
    out = lm(idx)
    for i in range(CTX):
        later = idx.clone()
        later[:, i + 1:] = (later[:, i + 1:] + 1) % VOCAB
        torch.testing.assert_close(lm(later)[:, i], out[:, i], **SAME)
        for j in {0, i // 2, i}:
            changed = idx.clone()
            changed[:, j] = (changed[:, j] + 1) % VOCAB
            assert ((lm(changed)[:, i] - out[:, i]).abs().amax(-1) > CHANGED).all(), (i, j)


def test_moons_without_flight_are_a_unigram_model():
    """With n_steps = 0 the moons stay at their launch points: at every position of every
    window the log-probabilities are log_softmax(kappa * O_z), whatever the text."""
    lm = small_lm("moons", n_steps=0)
    expected = (lm.log_kappa.exp() * lm.O[:, 2]).log_softmax(-1)
    for seed in (1, 2):
        logp = lm(tokens(seed=seed)).log_softmax(-1)
        torch.testing.assert_close(logp, expected.expand_as(logp), **SAME)


@pytest.mark.parametrize("readout", READOUTS)
@pytest.mark.parametrize("N", [CTX, CTX - 3])
def test_subset_of_positions_matches_all_positions(readout, N):
    """Logits for some positions (unsorted, first and last included; -1 for the last) equal the
    matching rows of the all-positions output, also in a window shorter than ctx_len (as in
    generation)."""
    lm = small_lm(readout)
    idx = tokens(N=N)
    full = lm(idx)
    pos = torch.tensor([N - 1, 0, 5, 2])
    torch.testing.assert_close(lm(idx, positions=pos), full[:, pos], **SAME)
    torch.testing.assert_close(lm.last_logits(idx), full[:, -1], **SAME)


@pytest.mark.parametrize("n_steps", [1, N_STEPS])
def test_moons_do_not_move_the_constellations(n_steps):
    """Flying the moons of every position leaves the constellations' final state as it is without
    moons; and the moons themselves were pulled (they did not fly in straight lines)."""
    lm = small_lm("moons", n_steps=n_steps)
    idx = tokens()
    every = torch.arange(CTX)
    q, v, _, _ = lm.simulate(idx)
    q_with, v_with, q_moons, _ = lm.simulate(idx, every)
    torch.testing.assert_close(q_with, q, **SAME)
    torch.testing.assert_close(v_with, v, **SAME)
    q0, v0 = lm.launch_moons(CTX, every)
    assert ((q_moons - (q0 + n_steps * lm.dt * v0)).abs() > CHANGED).any()


@pytest.mark.parametrize("reach", [0, 2, CTX - 1])
def test_moon_mask_follows_an_edited_body_mask(reach):
    """experiments/lm_reach.py switches off the pull of characters more than `reach` places back
    by editing lm.mask in place; the moons of position i must then feel exactly the bodies of
    tokens i - reach .. i."""
    lm = small_lm("moons")
    tok = torch.arange(CTX * K) // K
    back = tok[:, None] - tok[None, :]
    lm.mask.mul_((back <= reach).double())
    seen = lm.moon_mask(CTX, torch.arange(CTX)).view(CTX, VOCAB, CTX * K)
    i = torch.arange(CTX)[:, None]
    expected = ((tok[None, :] <= i) & (tok[None, :] >= i - reach)).double()
    torch.testing.assert_close(seen, expected[:, None, :].expand_as(seen), rtol=0, atol=0)


def test_moons_are_massless_members_of_the_full_system():
    """Independent check of the moons' physics: the same flight as one system of bodies and moons,
    built here from the parameters, integrated with gr.pair_accel over all (bodies + moons)^2
    pairs. Body k of token i starts at P_i + Q_c[k] with velocity U_i + V_c[k] (c = token i);
    moon (i, c) at P_i + O_c with velocity U_i + W_c and zero mass. The causal rule is written
    out from token indices: body a feels body b if tok(b) <= tok(a); moon (i, c) feels body b if
    tok(b) <= i; anyone may feel a moon."""
    lm = small_lm("moons")
    idx = tokens()
    B, N = idx.shape
    NK, M = N * K, N * VOCAB
    with torch.no_grad():
        P, U = lm.P[:N, None, :], lm.U[:N, None, :]
        bodies_q = torch.stack([(P + lm.Q[w]).reshape(NK, 3) for w in idx])
        bodies_v = torch.stack([(U + lm.V[w]).reshape(NK, 3) for w in idx])
        bodies_m = torch.stack([lm.log_M[w].exp().reshape(NK) for w in idx])
        moons_q = (P + lm.O[None]).reshape(M, 3).expand(B, -1, -1)
        moons_v = (U + lm.W[None]).reshape(M, 3).expand(B, -1, -1)
    x = torch.cat([bodies_q, moons_q], 1)
    u = torch.cat([bodies_v, moons_v], 1)
    mass = torch.cat([bodies_m, torch.zeros(B, M, dtype=bodies_m.dtype)], 1)
    tok = torch.arange(NK) // K                 # character position of each body
    launch = torch.arange(M) // VOCAB           # launch position of each moon
    mask = torch.ones(NK + M, NK + M, dtype=torch.float64)
    mask[:NK, :NK] = (tok[None, :] <= tok[:, None]).double()     # pair_accel removes the self-force
    mask[NK:, :NK] = (tok[None, :] <= launch[:, None]).double()
    with torch.no_grad():
        x, _ = gr.leapfrog(x, u, lambda y: gr.pair_accel(y, mass, 1.0, lm.eps, mask), lm.dt, lm.n_steps)
        expected = lm.log_kappa.exp() * x[:, NK:, 2].reshape(B, N, VOCAB)
        torch.testing.assert_close(lm(idx), expected, rtol=0, atol=REFERENCE_TOL)


@pytest.mark.parametrize("readout", READOUTS)
def test_export_round_trip(readout):
    """export_numbers -> JSON -> model_from_export rebuilds the model, when its numbers are
    already at the exported precision; a moons export carries no linear read-out keys."""
    from export_lm import DECIMALS, export_numbers, model_from_export
    lm = small_lm(readout)
    with torch.no_grad():
        for name, p in lm.named_parameters():
            if name in ("log_M", "log_kappa"):      # exported as masses and kappa, not as logs
                p.copy_(p.exp().round(decimals=DECIMALS).log())
            else:
                p.copy_(p.round(decimals=DECIMALS))
    chars = [chr(ord("a") + i) for i in range(VOCAB)]
    out = json.loads(json.dumps(export_numbers(lm, chars)))
    assert out["readout"] == readout
    if readout == "moons":
        assert {"moon_O", "moon_W", "kappa"} <= out.keys() and not {"W", "b"} & out.keys()
    rebuilt = model_from_export(out)
    idx = tokens()
    with torch.no_grad():
        torch.testing.assert_close(rebuilt(idx), lm(idx), rtol=0, atol=EXPORT_TOL)


def test_linear_readout_reproduces_the_trained_run():
    """The trained Level 0 run results/lm_newtonian (linear read-out, saved before the moons
    existed) loads strictly and gives its recorded validation loss on train_lm.py's windows."""
    from export_lm import load_lm, val_loss
    run = ROOT / "results" / "lm_newtonian"
    assert (run / "model.pt").exists(), f"{run / 'model.pt'} is missing (results/**/*.pt are not in git)"
    model, cfg, chars = load_lm("lm_newtonian")
    assert model.readout_kind == "linear"
    recorded = json.loads((run / "final.json").read_text())["final_val_loss"]
    assert abs(val_loss(model, cfg, chars) - recorded) < VAL_TOL


def test_train_lm_loss_positions(monkeypatch):
    """train_lm.py: the moons read-out trains on 8 positions by default, the linear read-out on
    all of them (as before the option existed); the options are refused for other archs."""
    import train_lm

    def args(*argv):
        monkeypatch.setattr(sys, "argv", ["train_lm.py", "--name", "_dev_test", *argv])
        return train_lm.get_args()

    assert args("--arch", "newtonian", "--readout", "moons").loss_positions == train_lm.MOON_LOSS_POSITIONS
    assert args("--arch", "newtonian", "--ctx", "64").loss_positions == 64
    assert args().loss_positions is None and args().readout == "linear"
    for bad in (["--readout", "moons"], ["--loss_positions", "8"], ["--arch", "newtonian", "--loss_positions", "0"]):
        with pytest.raises(SystemExit):
            args(*bad)
