#!/usr/bin/env bash
# Overfitting runs: one stream per dataset, all four in parallel (~18 GB RAM
# at peak, measured; leave ~20 GB available before starting). Resumable.
cd "$(dirname "$0")/.."
for ds in original corrected unsw cse2018; do
  .venv/bin/python scripts/run_overfit.py --datasets "$ds" > "logs/overfit_$ds.log" 2>&1 &
done
wait
