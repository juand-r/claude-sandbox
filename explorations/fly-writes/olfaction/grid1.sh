#!/bin/sh
# Optimiser grid on the odor task (27 December): readout only vs whole network, language-model
# optimiser settings vs lower readout rate and Adam eps 1e-16. Noise 1.0, concentration 0.1-10x.
cd "$(dirname "$0")/.."
T="noise=1.0 conc=10 steps=500"
for a in "mode=readout" "mode=full" "mode=readout lr_io=0.003 lr_r0=0.003" "mode=full lr_io=0.003 lr_r0=0.003" \
         "mode=full lr_io=0.003 lr_r0=0.003 eps=1e-16" "mode=full lr_io=0.003 lr_r0=0.003 eps=1e-16 lr=0.0003"; do
  echo "== $a" >> results/olfaction/grid1.log
  OMP_NUM_THREADS=2 nice -n 10 .venv/bin/python olfaction/odor_task.py $T $a 2>&1 | grep -v Warning | \
    python3 -c "import sys,json
for l in sys.stdin:
    if l.startswith('{'):
        d=json.loads(l); print(d['step'], round(d['accuracy'],3), 'kc_on', round(d['kc_share_active_mean'],3), 'loss', round(d['train_loss_nats'],3), 'grad', round(d['grad'],1))
    elif l.startswith('start'): print(l.strip()[:120])
    else: print(l.strip()[:200])" >> results/olfaction/grid1.log
done
echo "== done" >> results/olfaction/grid1.log
