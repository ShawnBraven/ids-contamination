#!/usr/bin/env bash
# Live progress for the three ablation runs. Ctrl+C to quit (does not stop the runs).
cd "$(dirname "$0")/.." || exit 1
declare -A TOTAL=([lof_k]=48 [single_type]=54 [if_samples]=48)
while true; do
  clear
  for t in lof_k single_type if_samples; do
    n=$(grep -c PR-AUC "logs/ablation_$t.log" 2>/dev/null); n=${n:-0}; tot=${TOTAL[$t]}
    f=$((n * 40 / tot)); bar=$(printf '%*s' "$f" '' | tr ' ' '#')$(printf '%*s' $((40 - f)) '' | tr ' ' '.')
    printf '%-12s [%s] %3d/%d\n' "$t" "$bar" "$n" "$tot"
  done
  pgrep -f scripts/run_ablations.py >/dev/null || { echo; echo "All ablation runs have exited."; break; }
  sleep 10
done
