#!/bin/sh
# Wang task on the calibrated network (28 December): receptor drive in the calibration's units (8 + 250 v
# spikes/s x 0.01), g_kc 8, g_apl 8, KC bias fitted to 6% active on the task's inputs, readout rate 1e-4.
cd "$(dirname "$0")/.."
T="data=wang noise=0 conc=1 drive_scale=2.5 drive_offset=0.08 g_kc=8 g_apl=8 fit_kc=1 steps=3000 n_test=2048 lr_io=0.0001 lr_r0=0.0001"
for a in "mode=readout wiring=fly" "mode=readout wiring=pnkc" "mode=readout wiring=degree" "mode=full wiring=fly" "mode=full wiring=pnkc"; do
  echo "== $a" >> results/olfaction/grid4.log
  OMP_NUM_THREADS=2 nice -n 10 .venv/bin/python olfaction/odor_task.py $T $a 2>&1 | grep -v Warning | \
    python3 -c "import sys,json
for l in sys.stdin:
    if l.startswith('{'):
        d=json.loads(l)
        if d['step'] % 500 == 0: print(d['step'], round(d['accuracy'],3), 'olfKC>1e-3', round(d['olf_kc_share_above_1e-3'],3), 'loss', round(d['train_loss_nats'],3), 'grad', round(d['grad'],1), 'sec', d['sec'])
    elif l.startswith('start'): print('start', round(json.loads(l[6:])['accuracy'], 3), 'olfKC>1e-3', round(json.loads(l[6:])['olf_kc_share_above_1e-3'], 3))
    else: print(l.strip()[:200])" >> results/olfaction/grid4.log
done
echo "== done" >> results/olfaction/grid4.log
