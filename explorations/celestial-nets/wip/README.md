# Work in progress, paused 23 December, 07:23 UTC

The user asked to pause (tokens). All trainings and agents were stopped. This folder holds what
existed only in the scratch directory. Move its contents to their places when work resumes.

## What is here

- code/dev: the newest package. The three main machines, plus the review fixes, which an agent was
  still applying when it was stopped. tests/test_flight.py and tests/test_machines.py pass (57
  passed, 3 skipped); tests/test_train_machine.py has not been run by me, and nobody has checked the
  fixes independently. The fix list (F1 to F23, T1 to T7) is in the workflow script
  apply-core-review-fixes; its items are described in NOTES.md and in the review.
- code/pre_fixes: the package before those fixes. code/<run>/from_pre_fixes.diff turns it into the
  code each run used: painter_main (no difference), reader_main, writer_cap4, writer_sig, painter_pool.
- new_scripts: take_apart.py, step_check.py, echo_memory.py, figures.py. They belong in experiments/.
- diag: diagnostic scripts and pilot queues (paths point to the scratch directory).
- runs: configuration, log and last checkpoint of the stopped runs. A run continues from its checkpoint
  only with the code it was started with (the fixed code refuses older checkpoints).
- related_work_partial.jsonl: five of six results of the literature search (three searches, two of the
  three checks). Data, not yet read by me.

## Where the runs stopped (validation)

| run | step | result |
|---|---|---|
| reader_main | 1,806 of 3,432 | 96.8% at step 1,287, 96.1% at step 1,716 |
| painter_main | 3,225 of 4,290 | class accuracy 99.6%, distance 555 (real digits 7.4), step 3,003 |
| cap4_lr03 (writer) | 3,200 of 20,000 | loss 2.162, quarter step 2.166, step 3,000 |
| a_base (writer pilot) | 500 of 2,000 | loss 2.401 |

## Next steps

1. Finish and check the review fixes in code/dev; run all tests; move the code into the package.
2. Add to it: the mass cap (4 looks better than 1), the larger error signal for two echoes in single
   precision (16), the decay of launch speeds if pilot a_decay supports it, the shared pool of
   launches for the painter if pilot painter_pool supports it. The diffs hold all four.
3. Pilots not yet run: a_decay, a_moons6, a_K16, a_long, painter_pool.
4. Main runs from committed code; the painter trained without a flight (painter_noflight).
5. Report (docs/report_v2.md): fill the %%PLACEHOLDERS%%; page: export the machines, web/build.py,
   web/verify_page.py; README.md and PLAN.md still describe the older models.
