# Working notes

## Process lessons (2026-12-19)

Mistakes made while launching experiment 1, stage 2, and the rule adopted for each:
- A wait command failed on a quoting error before its `sleep` ran, and I misread the empty logs as
  slow progress. Rule: keep monitoring commands simple; read the clock (`uptime`, run `etime`) before
  interpreting progress.
- I chained `python test_lm.py && setsid nohup ./run_stage2.sh &`; the whole chain went to the
  background, so I did not see the test result before launching. Rule: run tests in the foreground,
  launch separately with `(setsid nohup ... &)`.
- I checked for running jobs with `pgrep -fa "a\|b"`. pgrep uses extended regex, so `\|` is a literal
  and nothing matched; I then launched a second copy. Rule: `pgrep -fa "a|b"`, and check before every launch.
- The background Bash tool stops commands after 2 hours: long stages must be detached with setsid nohup.
- When I restarted a job queue, I listed a job that had already started from the previous queue; it
  would have overwritten a finished run. Rule (now enforced in run_queue.sh): the queue skips any job
  whose runs/<name> directory already exists.
- 2026-12-20: a container restart killed every training job, and train.py keeps the best state in memory and saves only at the end, so hours of CPU were lost. For the GPU runs: save a resumable checkpoint (model, optimizer, step, RNG, best state) every evaluation, and make train.py resume from it.
- 2026-12-20: the user asked that every paper I mention comes with a link, always, in chat and in notes. Verify the link (download or search) before giving it, and say whether the paper was read.
- 2026-12-20 (EXP2): the hierarchy runs early-stopped on CE at the learned temperature while the baseline early-stopped on CE at a refitted scale. That protocol difference alone made the hierarchy look 0.089 nats worse instead of 0.037, and a mechanism analysis on the undertrained run led to a wrong prediction (k-means classes would close the gap). Rule: before comparing conditions, check that model selection (early stopping, any refit) is identical, line by line in the code, not only in the plan.
- 2026-12-20 (EXP2): several log entries were stamped with guessed times that were 10-20 minutes off. Rule: stamp log entries from `date -u`, not from memory.
- 2026-12-21 (EXP2): run_queue.sh now skips finished jobs only (result.json); restarting a queue while its jobs run would relaunch them. When reordering, list only jobs that have not started, and kill the old runner before starting the new one.

- Container lifetime (2026-12-21): twice, background training died within about 3-5 minutes of my turn ending, and the next scheduled check-in found a freshly booted container (uptime 0). Disk survives; processes do not. Inference: idle sessions are reclaimed. For long runs, stay inside a turn with foreground waits rather than relying on scheduled check-ins.
