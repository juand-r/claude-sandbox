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
