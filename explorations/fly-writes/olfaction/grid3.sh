#!/bin/sh
# Readout learning rate on the Wang task (27 December). Hypothesis: Adam moves each readout weight
# by about lr per step, so a logit moves by about lr * (number of inputs) * mean |z|, about 12 nats
# per step for 5,177 KCs at lr 0.003. Smaller rates should approach the L-BFGS fit (KC 0.378).
cd "$(dirname "$0")/.."
T="data=wang noise=0 conc=1 steps=3000 n_test=2048 mode=readout"
for r in 0.001 0.0003 0.0001 0.00003; do
  echo "== lr_io=lr_r0=$r" >> results/olfaction/grid3.log
  OMP_NUM_THREADS=2 nice -n 10 .venv/bin/python olfaction/odor_task.py $T lr_io=$r lr_r0=$r 2>&1 | grep -v Warning | \
    python3 -c "import sys,json
for l in sys.stdin:
    if l.startswith('{'):
        d=json.loads(l)
        if d['step'] % 500 == 0: print(d['step'], round(d['accuracy'],3), 'loss', round(d['train_loss_nats'],3), 'grad', round(d['grad'],1))
    elif not l.startswith('start'): print(l.strip()[:200])" >> results/olfaction/grid3.log
done
echo "== done" >> results/olfaction/grid3.log
