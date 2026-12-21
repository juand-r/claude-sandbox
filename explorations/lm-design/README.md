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
- `docs/EXP1_report.md` (and .pdf): experiment 1 report. `docs/EXP1b_fallback_eval.md`: set + fallback scoring.
- `docs/papers_sparse_outputs.md`, `docs/papers_hierarchical_outputs.md`: reading notes for experiment 2.
- `docs/EXP2_plan.md`: experiment 2 (hierarchy, sparse outputs, softer ball): plan and log.
  `docs/EXP2_report.md`: its report.
- `docs/EXP3_plan.md`: experiment 3 (class-shared embeddings, overlapping classes, attention over the
  vocabulary, frequency analysis): plan and log. `docs/EXP3_report.md` (and .pdf): its report.
- `docs/NOTES.md`: process lessons.
- `docs/writeup/lm_design_writeup.pdf`: full LaTeX write-up of experiments 1-3 and the follow-ups, with
  every run's command. Its tables and numbers come from `make_writeup_tables.py` (writes `docs/writeup/gen_*.tex`);
  rebuild with `python make_writeup_tables.py && cd docs/writeup && latexmk -pdf lm_design_writeup.tex`.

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

## Experiment 2 additions

```
./run_queue.sh jobs_exp2e.txt   # last job list used (MAXJOBS=2 THREADS=2); earlier lists jobs_exp2*.txt
./post_exp2.sh                  # post-hoc analysis of finished runs (one thread each)
python compare_exp2.py          # results table against the paired full-softmax baseline
python fig_exp2.py              # docs/figs/exp2_hier.png
./run_queue.sh jobs_exp3b.txt   # experiment 3 queue (plus jobs_exp3_seed0.txt for the seed-0 repeat)
python analyze_freq.py RUN ...  # test CE by training frequency of the target word
python analyze_overlap.py RUN   # how the overlapping hierarchy uses its two routes
python analyze_vattn.py RUN     # vocabulary attention: entropy, context dependence, per-layer ablation
python fig_exp3.py              # docs/figs/exp3_delta.png, exp3_share_buckets.png
```

- `classes.py`: word-to-class maps (frequency bins, shortlist, k-means, nearest class vector).
- `lm.py` losses added: hier, hier_gated, entmax15, sparsemax, full_ball, ball_rand, full_cls.
- `eval_fallback.py`: score a model as its top-k set + unigram fallback (a proper distribution).
- `eval_support.py`: the same with an entmax/sparsemax model's own support as the set.
- `analyze_hier.py`: split test CE into class CE + within-class CE, for a hierarchy and for the full
  softmax with the same classes imposed.
- `train.py` now writes a resumable `ckpt_last.pt` at every evaluation; a rerun resumes from it.
