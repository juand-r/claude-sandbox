#!/bin/sh
# Wang et al. task on FlyWire (27 December): fixed brain vs whole network, 3,000 steps.
cd "$(dirname "$0")/.."
T="data=wang noise=0 conc=1 steps=3000 n_test=2048 lr_io=0.003 lr_r0=0.003"
for a in "mode=readout" "mode=readout out=PN" "mode=full" "mode=full eps=1e-16"; do
  echo "== $a" >> results/olfaction/grid2.log
  OMP_NUM_THREADS=2 nice -n 10 .venv/bin/python olfaction/odor_task.py $T $a 2>&1 | grep -v Warning | \
    python3 -c "import sys,json
for l in sys.stdin:
    if l.startswith('{'):
        d=json.loads(l)
        if d['step'] % 500 == 0: print(d['step'], round(d['accuracy'],3), 'kc_on', round(d['kc_share_active_mean'],3), 'loss', round(d['train_loss_nats'],3), 'grad', round(d['grad'],1), 'sec', d['sec'])
    elif not l.startswith('start'): print(l.strip()[:200])" >> results/olfaction/grid2.log
done
echo "== done" >> results/olfaction/grid2.log
