Small files that make the setup shorter (see ../setup.sh and ../docs/HANDOFF.md).

- `qcal_out.txt`: 195 answers of Qwen3-0.6B (Apache 2.0) to calibration requests, as token ids, one JSON object per line. The requests come from
  no_robots (CC BY-NC 4.0, so they are not copied here) and GSM8K; `py/calib_qwen3.py 300 400 7` writes them again, and the first 195 belong to these answers.
- `qwen3_sketch.bin`: approximation of Qwen3-0.6B's output layer, made by `py/fit_sketch.py`.
- `SHA256SUMS`: checksums of the downloaded files, as used on 22 December 2026.
