# LM design explorations

Brainstorming, designing and running small experiments on language-model architectures.
The user's stated priorities are data efficiency and interpretability.

## Docs

- `docs/IDEAS.md`: the ideas under discussion, with open questions.
- `docs/papers_pointer_networks.md`: reading notes on pointer networks and copy mechanisms.
- `docs/papers_vocab_attention_search.md`: search log and notes on per-layer attention over the vocabulary.
- `docs/papers_continuous_output.md`: notes on models that predict the next word's embedding.
- `docs/EXP1_ball_loss_plan.md`: experiment 1 (cross-entropy over a ball around the predicted
  embedding): plan, stages, change log.
- `docs/NOTES.md`: process lessons.

## Experiment 1 code

```
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
# torch: the CPU wheel was installed from https://download.pytorch.org/whl/cpu
python prepare_data.py          # WikiText-103 -> BPE-8192 tokens in data/ (about 1 minute)
python test_lm.py               # checks of the losses and the scale fit
python train.py --name NAME --loss {full,ball,ball_reg,reg,full_reg} --budget TOKENS [...]
./run_queue.sh jobs_queue2.txt  # the job list actually used (keeps 4 jobs running)
python summarize.py s2_         # markdown table of results
python plot_curves.py s2_ docs/figs/s2_curves.png
```

- `lm.py`: model (GPT-style, tied embeddings, cosine output head) and losses.
- `train.py`: training with early stopping, full-softmax evaluation, scale refit.
- Results: `runs/<name>/result.json` and `log.jsonl` (committed); `ckpt_best.pt` (local only, gitignored).
- `run_stage2.sh`, `jobs_stage3.txt`: earlier job lists, superseded by `jobs_queue2.txt` (see change log).
