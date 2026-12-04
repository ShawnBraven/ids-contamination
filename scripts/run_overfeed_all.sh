#!/usr/bin/env bash
# All three overfeeding tests. CSE-CIC-IDS2018 goes last and waits for the
# round-2 grid to finish with it: two copies of that 5.5M-row dataset in RAM
# at once, beside the grid's other stream, leaves the machine no headroom.
cd "$(dirname "$0")/.."
for t in samples epochs size; do
  .venv/bin/python scripts/run_overfeed.py "$t" --datasets original corrected unsw >> "logs/overfeed_$t.log" 2>&1
done
while pgrep -f "run_experiments.py --datasets cse2018" > /dev/null; do sleep 60; done
for t in samples epochs size; do
  .venv/bin/python scripts/run_overfeed.py "$t" --datasets cse2018 >> "logs/overfeed_$t.log" 2>&1
done
