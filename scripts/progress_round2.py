"""Live progress for round 2: the 7-detector x 8-level main grid and the three
overfeeding tests, each with an ETA from its recent speed. Ctrl+C to quit;
the runs keep going. Run: .venv/bin/python scripts/progress_round2.py
"""
import json
import os
import sys
import time
from collections import deque

ROOT = os.path.join(os.path.dirname(__file__), "..")
GRID_TOTAL = 7 * 8 * 5  # detectors x contamination levels x seeds, per dataset
OVER = (("samples", "IF flows per tree", 5), ("epochs", "AE training length", 3), ("size", "training-set size", 10))
WINDOW = 15 * 60  # speed is measured over the last 15 minutes
hist = {}


def count(path, key):
    # Distinct runs, so a line duplicated by a restart never pushes past 100%.
    try:
        return len({key(json.loads(x)) for x in open(path)})
    except OSError:
        return 0


def bar(n, total, width=36):
    frac = n / total if total else 0
    k = int(min(1.0, frac) * width)
    return "[" + "#" * k + "." * (width - k) + f"] {frac * 100:5.1f}%  {n:>3}/{total}"


def eta(name, n, total, now):
    h = hist.setdefault(name, deque())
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
    out = [time.strftime("%H:%M:%S") + "  round 2 progress (Ctrl+C to quit; the runs keep going)", "",
           "MAIN GRID  7 detectors x 8 contamination levels x 5 seeds"]
    grand = 0
    for ds in ("original", "corrected", "unsw", "cse2018"):
        n = count(os.path.join(ROOT, f"results/runs_{ds}.jsonl"), lambda r: (r["model"], r["contamination"], r["seed"]))
        grand += n
        out.append(f"  {ds:<28} {bar(n, GRID_TOTAL)}  {eta(ds, n, GRID_TOTAL, now)}")
    out.append(f"  {'TOTAL':<28} {bar(grand, 4 * GRID_TOTAL)}  {eta('grid', grand, 4 * GRID_TOTAL, now)}")
    out += ["", "OVERFEEDING  4 datasets x 3 seeds x 3 contamination levels (2018 runs last)"]
    og = ot = 0
    for t, label, per in OVER:
        total = 4 * 3 * 3 * per
        n = count(os.path.join(ROOT, f"results/overfeed/{t}.jsonl"), lambda r: r["key"])
        og, ot = og + n, ot + total
        out.append(f"  {t + ': ' + label:<28} {bar(n, total)}  {eta(t, n, total, now)}")
    out.append(f"  {'TOTAL':<28} {bar(og, ot)}  {eta('over', og, ot, now)}")
    out += ["", "ETAs use the last 15 minutes of speed; they settle a few minutes after starting."]
    sys.stdout.write("\033[2J\033[H" + "\n".join(out) + "\n")
    sys.stdout.flush()
    time.sleep(10)
