"""Live progress for the mechanism tests (scripts/run_ablations_all.sh): one
bar per dataset and test, with an ETA from the last 15 minutes of speed.
Ctrl+C to quit; the runs keep going.
Run: .venv/bin/python scripts/progress_ablations.py
"""
import json
import os
import sys
import time
from collections import deque

A = os.path.join(os.path.dirname(__file__), "..", "results", "ablations")
DATASETS = ["original", "corrected", "unsw", "cse2018"]
# single_type: 6 training sets (none + 5 types) x 7 detectors x 5 seeds;
# lof_k: 4 values of k x 4 contamination levels x 5 seeds.
TESTS = {"single_type": 6 * 7 * 5, "lof_k": 4 * 4 * 5}
WINDOW = 15 * 60
hist = {}


def count(path):
    try:
        return len({json.loads(x)["key"] for x in open(path)})
    except (OSError, ValueError):
        return 0


def bar(n, total, width=32):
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
    return f"~{int(left // 3600)}h{int(left % 3600 // 60):02d}m (at {time.strftime('%H:%M', time.localtime(now + left))})"


while True:
    now = time.time()
    out = [time.strftime("%H:%M:%S") + "  mechanism tests (Ctrl+C to quit; the runs keep going)", ""]
    grand = gt = 0
    for d in DATASETS:
        sfx = "" if d == "original" else f"_{d}"
        out.append(d)
        for t, total in TESTS.items():
            n = count(os.path.join(A, f"{t}{sfx}.jsonl"))
            grand, gt = grand + n, gt + total
            out.append(f"  {t:<12} {bar(n, total)}  {eta(d + t, n, total, now)}")
    out += ["", f"  {'TOTAL':<12} {bar(grand, gt)}  {eta('total', grand, gt, now)}",
            "", "Each dataset runs single_type first, then lof_k. ETAs settle after ~15 minutes;",
            "single_type alternates fast and slow detectors, so its ETA swings."]
    sys.stdout.write("\033[2J\033[H" + "\n".join(out) + "\n")
    sys.stdout.flush()
    time.sleep(10)
