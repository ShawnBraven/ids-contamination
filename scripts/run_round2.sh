#!/usr/bin/env bash
# Round 2 (professor's review): 4 new detectors + finer contamination grid on
# all four main datasets. Two streams so the CPU-bound One-Class SVM scoring
# of one dataset overlaps the other; resumable, finished runs are skipped.
cd "$(dirname "$0")/.."
run() { for ds in "$@"; do
  .venv/bin/python scripts/run_experiments.py --datasets "$ds" --out "results/runs_$ds.jsonl" >> "logs/round2_$ds.log" 2>&1
done; }
run cse2018 unsw &
run original corrected &
wait
