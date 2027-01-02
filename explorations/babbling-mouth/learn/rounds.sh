#!/bin/bash
# Rounds of practice with the inner model. Each round: speak varied sentences around the present plans; improve the inner model and the stand-in
# listener with them; practise in the imagination; compare the new plans with the old ones, spoken with the real physics.
# usage: rounds.sh BODY|song=PART START_PLANS.json OUT_DIR FIRST_ROUND LAST_ROUND "RECORD LEARN STANDIN IMAGINE" [options for imagine]     (minutes)
# environment: PY (python), CORES (default "0 1 2 3"), NET and EAR (networks to start from), MODELS (folder of the listeners), DATA (more recordings, comma separated)
set -e
who=$1; [[ $who == *=* ]] || who=body=$who; plans=$2; out=$3; first=$4; last=$5; read -r rec lrn sta ima <<< "$6"; shift 6
here=$(cd "$(dirname "$0")" && pwd); PY=${PY:-python}; read -ra C <<< "${CORES:-0 1 2 3}"; n=${#C[@]}; all=$(IFS=,; echo "${C[*]}"); M=${MODELS:-/home/user/work/models}; net=$NET; ear=${EAR:-$M/listener_a.pt}; data=$DATA
mkdir -p "$out"; cd "$here"
for ((k = first; k <= last; k++)); do
  if [ "$rec" != 0 ]; then
    p=(); for ((i = 0; i < n; i++)); do OMP_NUM_THREADS=1 taskset -c "${C[i]}" $PY inner.py listen "$plans" "$out/d$k" "$rec" $((1000 * k + i)) $who teachers=$M/big.pt,$M/big2.pt > "$out/listen_$k$i.log" 2>&1 & p+=($!); done; for i in "${p[@]}"; do wait "$i"; done
  fi
  data=$out/d$k${data:+,$data}
  OMP_NUM_THREADS=$n taskset -c "$all" $PY inner.py learn "$data" "$out/net_$k.pt" "$lrn" "$n" ${net:+from=$net}; net=$out/net_$k.pt
  taught=$(for d in ${data//,/ }; do ls "$d"/*_p.npy > /dev/null 2>&1 && echo "$d"; done | paste -sd,)
  OMP_NUM_THREADS=$n taskset -c "$all" $PY inner.py standin "$taught" "$ear" "$out/ear_$k.pt" "$sta" "$n"; ear=$out/ear_$k.pt
  OMP_NUM_THREADS=$n taskset -c "$all" $PY inner.py imagine "$net" "$ear" "$plans" "$out/plans_$k.json" "$ima" "$n" $who "$@"
  OMP_NUM_THREADS=$n taskset -c "$all" $PY ../evaluate/compare.py 40 "$plans" "$out/plans_$k.json" $who; plans=$out/plans_$k.json
done
