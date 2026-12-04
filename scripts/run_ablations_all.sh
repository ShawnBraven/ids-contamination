#!/usr/bin/env bash
# Mechanism tests on every dataset, 5 seeds: one stream per dataset, each
# running single-type injection (all 7 detectors) then LOF's k. Resumable:
# CIC-IDS2017 picks up its earlier 3-seed runs and adds seeds 3 and 4.
cd "$(dirname "$0")/.."
for ds in original corrected unsw cse2018; do
  ( .venv/bin/python scripts/run_ablations.py single_type --dataset "$ds" > "logs/abl_single_$ds.log" 2>&1
    .venv/bin/python scripts/run_ablations.py lof_k --dataset "$ds" > "logs/abl_lofk_$ds.log" 2>&1 ) &
done
wait
