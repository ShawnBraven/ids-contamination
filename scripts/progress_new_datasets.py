"""Live progress for the UNSW-NB15 and CSE-CIC-IDS2018 work. Ctrl+C to quit
(the jobs keep running). Run: python scripts/progress_new_datasets.py

CSE-CIC-IDS2018 preparation prints nothing while it parses 36 GB, so its bar
is read from /proc: which zip member the process's file offset is inside,
and how far into it. Pass 2 is detected by the pass-1 cache file existing.
"""
import glob
import os
import subprocess
import sys
import time
import zipfile

ROOT = os.path.join(os.path.dirname(__file__), "..")
ZIP = os.path.join(ROOT, "data/raw/cse_cic_ids2018_improved/CSECICIDS2018_improved.zip")


def bar(frac, width=40):
    frac = max(0.0, min(1.0, frac))
    n = int(frac * width)
    return "[" + "#" * n + "." * (width - n) + f"] {frac * 100:5.1f}%"


def runs_done(log):
    # Count saved results, not log lines: a resumed run skips finished work
    # and never logs it, so the log under-counts after a restart.
    res = os.path.join(ROOT, "results", os.path.basename(log).replace("run_", "runs_", 1).replace(".log", ".jsonl"))
    try:
        return sum(1 for _ in open(res))
    except OSError:
        return 0


def pid_of(pattern):
    out = subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True).stdout.split()
    # pgrep also matches the shell wrapper, whose command line merely
    # mentions python; keep the process whose executable IS python.
    for p in out:
        try:
            if "python" in os.path.basename(open(f"/proc/{p}/cmdline").read().split("\0")[0]):
                return p
        except OSError:
            pass
    return None


def zip_offset(pid):
    for fd in glob.glob(f"/proc/{pid}/fd/*"):
        try:
            if os.path.realpath(fd) == os.path.realpath(ZIP):
                for line in open(f"/proc/{pid}/fdinfo/{os.path.basename(fd)}"):
                    if line.startswith("pos:"):
                        return int(line.split()[1])
        except OSError:
            pass
    return None


members = sorted((i for i in zipfile.ZipFile(ZIP).infolist() if i.filename.endswith(".csv")),
                 key=lambda i: i.filename)  # the loader reads them in name order
by_offset = sorted(members, key=lambda i: i.header_offset)


def prep_fraction(pos):
    # Find the member whose compressed bytes contain pos, then place it in
    # name order (the order the loader walks the files).
    for i, m in enumerate(by_offset):
        end = by_offset[i + 1].header_offset if i + 1 < len(by_offset) else os.path.getsize(ZIP)
        if m.header_offset <= pos < end:
            k = [x.filename for x in members].index(m.filename)
            return (k + (pos - m.header_offset) / (end - m.header_offset)) / len(members), m.filename
    return None, None


while True:
    lines = []
    for name, log, total in (("UNSW-NB15 grid", "logs/run_unsw.log", 60),
                             ("UNSW + TTL grid", "logs/run_unsw_ttl.log", 36)):
        n = runs_done(os.path.join(ROOT, log))
        lines.append(f"{name:<22} {bar(n / total)}  {n}/{total}")

    pid = pid_of("scripts/prepare.py --datasets cse2018")
    cache = glob.glob(ZIP + ".blocks*.parquet")
    parquet = os.path.join(ROOT, "data/processed/cse2018.parquet")
    if pid:
        pos = zip_offset(pid)
        frac, fname = prep_fraction(pos) if pos is not None else (None, None)
        stage = "pass 2/2 (keeping sampled blocks)" if cache else "pass 1/2 (counting blocks)"
        if frac is None:
            lines.append(f"{'CIC-IDS2018 prepare':<22} {stage}: deduplicating / splitting...")
        else:
            lines.append(f"{'CIC-IDS2018 prepare':<22} {bar(frac)}  {stage}, {fname}")
    elif os.path.exists(parquet):
        lines.append(f"{'CIC-IDS2018 prepare':<22} {bar(1.0)}  done")
    else:
        lines.append(f"{'CIC-IDS2018 prepare':<22} not running (check logs/prepare_cse2018.log)")

    n = runs_done(os.path.join(ROOT, "logs/run_cse2018.log"))
    lines.append(f"{'CIC-IDS2018 grid':<22} {bar(n / 60)}  {n}/60" + ("" if n or os.path.exists(parquet) else "  (starts after prepare)"))

    sys.stdout.write("\033[2J\033[H" + time.strftime("%H:%M:%S") + "  new-dataset progress (Ctrl+C to quit)\n\n"
                     + "\n".join(lines) + "\n")
    sys.stdout.flush()
    time.sleep(5)
