"""Live progress for the overfitting runs (scripts/run_overfit.py): one bar per
detector and per dataset, each with an ETA from its recent speed. Ctrl+C to
quit; the runs keep going.
Run: .venv/bin/python scripts/progress_overfit.py [--dir results/overfit] [--seeds 5] [--datasets 4]
"""
import argparse
import glob
import json
import os
import sys
import time
from collections import deque

# Settings per detector, as swept in run_overfit.py.
VARIANTS = {"autoencoder": 4, "isolation_forest": 5, "lof": 4, "kmeans": 4, "ocsvm": 4, "hbos": 4, "ecod": 1}
DATASETS = ["original", "corrected", "unsw", "cse2018"]
LEVELS = 3
WINDOW = 15 * 60  # speed is measured over the last 15 minutes

ap = argparse.ArgumentParser()
ap.add_argument("--dir", default=os.path.join(os.path.dirname(__file__), "..", "results", "overfit"))
ap.add_argument("--seeds", type=int, default=5)
ap.add_argument("--datasets", type=int, default=4)
args = ap.parse_args()
hist = {}


def bar(n, total, width=36):
    frac = n / total if total else 0
    k = int(min(1.0, frac) * width)
    return "[" + "#" * k + "." * (width - k) + f"] {frac * 100:5.1f}%  {n:>4}/{total}"


def eta(name, n, total, now):
    h = hist.setdefault(name, deque())
    if h and n < h[-1][1]:
        h.clear()  # results were moved or reset: old speed no longer applies
    h.append((now, n))
    while h and now - h[0][0] > WINDOW:
        h.popleft()
    if n >= total:
        return "done"
    if len(h) < 2 or h[-1][1] == h[0][1]:
        return "measuring..." if n else "waiting"
    rate = (h[-1][1] - h[0][1]) / (h[-1][0] - h[0][0])
    left = (total - n) / rate
    return f"~{int(left // 3600)}h{int(left % 3600 // 60):02d}m left (at {time.strftime('%H:%M', time.localtime(now + left))})"


while True:
    now = time.time()
    keys = set()
    for f in glob.glob(os.path.join(args.dir, "*.jsonl")):
        try:
            keys |= {json.loads(x)["key"] for x in open(f)}  # distinct runs: a restart never double-counts
        except (OSError, ValueError):
            pass
    per = {m: v * LEVELS * args.seeds for m, v in VARIANTS.items()}
    out = [time.strftime("%H:%M:%S") + "  overfitting runs (Ctrl+C to quit; the runs keep going)", "",
           f"BY DETECTOR  (all datasets; {args.seeds} seeds x {LEVELS} contamination levels x its settings)"]
    for m in VARIANTS:
        n = sum(1 for k in keys if k.split("|")[1] == m)
        out.append(f"  {m:<18} {bar(n, per[m] * args.datasets)}")
    out += ["", "BY DATASET"]
    for ds in DATASETS[:args.datasets] if args.datasets < 4 else DATASETS:
        n = sum(1 for k in keys if k.startswith(ds + "|"))
        out.append(f"  {ds:<18} {bar(n, sum(per.values()))}  {eta(ds, n, sum(per.values()), now)}")
    total = sum(per.values()) * args.datasets
    out += ["", f"  {'TOTAL':<18} {bar(len(keys), total)}  {eta('total', len(keys), total, now)}",
            "", "ETAs use the last 15 minutes of speed; they settle a few minutes after starting."]
    sys.stdout.write("\033[2J\033[H" + "\n".join(out) + "\n")
    sys.stdout.flush()
    time.sleep(10)
