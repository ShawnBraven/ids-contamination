#!/usr/bin/env bash
# Live progress bar for the experiment grid. Ctrl+C to quit.
cd "$(dirname "$0")/.." || exit 1
# Start = when the oldest experiment process launched (log mtime moves on every write).
pid=$(pgrep -of scripts/run_experiments.py)
START=$(( $(date +%s) - $(ps -o etimes= -p "${pid:-$$}" | tr -d ' ') ))
while true; do
  clear
  total=0
  for d in original corrected; do
    n=$(grep -c PR-AUC "logs/run_$d.log" 2>/dev/null || echo 0)
    total=$((total + n))
    filled=$((n * 40 / 60))
    bar=$(printf '%*s' "$filled" '' | tr ' ' '#')$(printf '%*s' $((40 - filled)) '' | tr ' ' '.')
    printf '%-10s [%s] %3d/60  %3d%%\n' "$d" "$bar" "$n" $((n * 100 / 60))
    printf '           last: %s\n\n' "$(tail -n1 "logs/run_$d.log" | sed 's/^ *//' | cut -c1-90)"
  done
  el=$(( $(date +%s) - START ))
  if [ "$total" -gt 0 ] && [ "$total" -lt 120 ]; then
    eta=$(( el * (120 - total) / total ))
    printf 'overall    %d/120 runs   elapsed %dm   ~%dm left (finishes ~%s)\n' \
      "$total" $((el / 60)) $((eta / 60)) "$(date -d "+${eta} sec" +%H:%M)"
  fi
  if ! pgrep -f scripts/run_experiments.py >/dev/null; then
    echo; echo "Experiment processes have exited ($total/120 runs logged)."; break
  fi
  sleep 10
done
