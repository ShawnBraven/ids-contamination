#!/usr/bin/env bash
# Pause, resume, stop or start the round-2 runs.
#   scripts/jobs.sh status   what is running
#   scripts/jobs.sh pause    freeze every run in place (RAM and GPU memory stay held)
#   scripts/jobs.sh resume   unfreeze; carries on mid-run, nothing lost
#   scripts/jobs.sh stop     end the runs; finished runs are kept on disk
#   scripts/jobs.sh start    start again; finished runs are skipped
# Anchored at the start of the command line: only the launchers and the
# Python runs themselves match, never a shell that merely mentions them (a
# wait loop, or this script's own invocation).
cd "$(dirname "$0")/.."
PATTERN='^(bash scripts/run_round2\.sh|bash scripts/run_overfeed_all\.sh|bash scripts/run_overfit_all\.sh|\.venv/bin/python scripts/run_experiments\.py|\.venv/bin/python scripts/run_overfeed\.py|\.venv/bin/python scripts/run_overfit\.py --datasets [a-z0-9]+$)'

pids() { pgrep -f "$PATTERN"; }

case "$1" in
  status)
    if [ -z "$(pids)" ]; then echo "nothing running"; exit 0; fi
    ps -o pid,stat,etime,cmd -p "$(pids | paste -sd,)" | cut -c1-110
    echo "(STAT T = paused)";;
  pause)
    [ -n "$(pids)" ] && kill -STOP $(pids) && echo "paused";;
  resume)
    [ -n "$(pids)" ] && kill -CONT $(pids) && echo "resumed";;
  stop)
    [ -n "$(pids)" ] && kill -CONT $(pids) && kill $(pids) && echo "stopped";;
  start)
    if [ -n "$(pids)" ]; then echo "already running"; exit 1; fi
    mkdir -p logs
    (setsid nohup scripts/run_round2.sh >> logs/round2.log 2>&1 &)
    (setsid nohup scripts/run_overfeed_all.sh >> logs/overfeed.log 2>&1 &)
    echo "started";;
  *)
    echo "usage: scripts/jobs.sh status|pause|resume|stop|start"; exit 1;;
esac
