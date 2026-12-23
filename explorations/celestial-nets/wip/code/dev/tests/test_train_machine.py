"""experiments/train_machine.py: a tiny writer run end to end, the refusal to resume a run with
other options, and the checks that fail before or during training. Writes only under tmp_path."""
import json
import sys
import types
from pathlib import Path

import pytest
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "experiments"))
import train_machine as tm                                     # noqa: E402
from orrery.data import load_shakespeare                       # noqa: E402

TEXT_CHARS = 20000            # the first characters of TinyShakespeare: 2,000 validation characters
TINY_WRITER = ["--machine", "writer", "--grad", "echo", "--window", "4", "--K", "2", "--hidden", "3",
               "--moons", "1", "--sim_steps", "2", "--dt", "0.2", "--steps", "3", "--batch", "8",
               "--warmup", "0", "--eval_every", "3", "--log_every", "1", "--ckpt_every", "2", "--threads", "1"]


@pytest.fixture(autouse=True)
def float32_default():
    """The machines are built under the float32 default, as in training (tests/test_physics.py
    makes float64 the global default when pytest imports it)."""
    previous = torch.get_default_dtype()
    torch.set_default_dtype(torch.float32)
    yield
    torch.set_default_dtype(previous)


@pytest.fixture
def small_writer_task(tmp_path, monkeypatch):
    """Results under tmp_path, a short text and a short sample, so that the run takes seconds."""
    text = load_shakespeare()[:TEXT_CHARS]
    monkeypatch.setattr(tm, "RESULTS", tmp_path)
    monkeypatch.setattr(tm, "load_shakespeare", lambda: text)
    monkeypatch.setattr(tm, "SAMPLE_CHARS", 20)
    return tmp_path, text


def test_tiny_writer_run_and_its_records(small_writer_task, monkeypatch, capsys):
    results, text = small_writer_task
    monkeypatch.setattr(tm.flight, "ECHO_CHECK_LIMIT", 1e-12)  # every log step must warn
    tm.main(["--name", "w", *TINY_WRITER])                    # --warmup 0 included
    assert capsys.readouterr().out.count("ECHO WARNING: step") == 3
    run = results / "w"
    settings = json.loads((run / "config.json").read_text())["machine_settings"]
    assert settings == {"eps": 0.5, "dt": 0.2, "n_steps": 2, "echoes": 2, "precision": "torch.float32",
                        "engine": "c", "vocab": len(set(text)), "window": 4, "K": 2, "hidden": 3, "moons": 1,
                        "own_shapes": 0, "first_moon": 4 * 2 + 3}
    final = json.loads((run / "final.json").read_text())
    for key in ("echo_vs_autograd_before_step_1", "echo_vs_autograd_after_training"):
        agreement = final[key]
        assert set(agreement) == {"all", "worst", "worst_name"}
        # the whole vector's relative difference is a weighted mean of the tensors' (squared)
        assert 0 < agreement["all"] <= agreement["worst"] and isinstance(agreement["worst_name"], str)
    records = [json.loads(line) for line in (run / "log.jsonl").read_text().splitlines()]
    assert [r["step"] for r in records] == [1, 2, 3]
    assert all(0 < r["echo_check"] < float("inf") for r in records)
    assert (run / "sample.txt").read_text().startswith(tm.SAMPLE_PROMPT)


def test_resuming_with_other_options_is_refused(small_writer_task):
    results, _ = small_writer_task
    tm.main(["--name", "w", *TINY_WRITER, "--steps", "2", "--no_final"])    # leaves a checkpoint at step 2
    config = (results / "w" / "config.json").read_text()
    with pytest.raises(ValueError, match="other options.*'lr': \\(0.03, 0.05\\)"):
        tm.main(["--name", "w", *TINY_WRITER, "--steps", "2", "--no_final", "--lr", "0.05"])
    assert (results / "w" / "config.json").read_text() == config           # written only after the check
    tm.main(["--name", "w", *TINY_WRITER, "--steps", "2", "--no_final", "--threads", "2"])   # threads may differ
    # a checkpoint of an older version, without its options
    state = torch.load(results / "w" / "ckpt.pt", weights_only=False)
    del state["extra"]["options"]
    torch.save(state, results / "w" / "ckpt.pt")
    with pytest.raises(ValueError, match="holds no options.*choose a new --name"):
        tm.main(["--name", "w", *TINY_WRITER, "--steps", "2", "--no_final"])


def test_evaluations_refuse_non_finite_scores(small_writer_task):
    nan_scores = lambda x, **flight: torch.full((len(x), 5), float("nan"))
    with pytest.raises(FloatingPointError, match="score of the reader"):
        tm.ReaderTask.accuracy(nan_scores, torch.zeros(3, 10, 10), torch.zeros(3, dtype=torch.long))
    task = tm.WriterTask(tm.get_args(["--name", "w", *TINY_WRITER]))
    task.window = 4
    with pytest.raises(FloatingPointError, match="score of the writer"):
        task.average_loss(nan_scores, torch.arange(4, 20))


def test_painter_needs_its_evaluation_cnn_before_training(tmp_path, monkeypatch):
    import eval_cnn
    monkeypatch.setattr(eval_cnn, "RESULTS", tmp_path)
    with pytest.raises(FileNotFoundError, match="eval_cnn.py --dataset fashion"):
        tm.PainterTask(tm.get_args(["--name", "p", "--machine", "painter", "--dataset", "fashion"]))


def test_gradient_mode_comes_back_after_an_error():
    machine = types.SimpleNamespace(grad="autograd")
    with pytest.raises(ZeroDivisionError):
        with tm.flights_only(machine):
            assert machine.grad == "echo" and not torch.is_grad_enabled()
            1 / 0
    assert machine.grad == "autograd" and torch.is_grad_enabled()
