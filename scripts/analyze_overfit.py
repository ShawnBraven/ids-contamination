"""Tables and a figure for the overfitting tests (scripts/run_overfit.py).

tables/overfit.csv          mean / SD over seeds per dataset x detector x
                            setting x contamination: PR-AUC, ROC-AUC, gap_auc,
                            mem_gap, and how many seeds are in each mean
tables/overfit_summary.csv  per dataset x detector: the least-overfit,
                            main-grid and most-overfit settings, at 0 / 1 / 10%
figures/overfit.png         one column per detector, CIC-IDS2017 (the other
                            datasets are in the tables); top row PR-AUC,
                            bottom row memorisation gap
Run: python scripts/analyze_overfit.py [--dataset original]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, os.path.dirname(__file__))
from analyze import DS_NAME, FIG, INK2, MAIN, MODEL_STYLE, SURF, TAB, header  # noqa: E402

O = os.path.join("results", "overfit")
# Each detector's settings, ordered from least to most overfit, with labels.
ORDER = {
    "autoencoder": (["e10", "early", "e50", "e200"], ["10 ep", "early*", "50 ep", "200 ep"], "training length"),
    "isolation_forest": (["ms64", "ms256", "ms1024", "ms4096", "ms16384"], ["64", "256*", "1k", "4k", "16k"], "flows per tree"),
    "lof": (["k100", "k50", "k20", "k5"], ["100", "50", "20*", "5"], "neighbours k"),
    "kmeans": (["c5", "c20", "c100", "c500"], ["5", "20*", "100", "500"], "clusters"),
    "ocsvm": (["g0.1", "g1", "g10", "g100"], ["0.1x", "1x*", "10x", "100x"], "kernel gamma"),
    "hbos": (["b5", "b10", "b50", "b200"], ["5", "10*", "50", "200"], "histogram bins"),
    "ecod": (["default"], ["(no knob)"], ""),
}
LEVEL_STYLE = {0.0: ("clean (0%)", "#86b6ef", "o"), 0.01: ("1% hidden attacks", "#2a78d6", "s"),
               0.10: ("10% hidden attacks", "#0d366b", "D")}


def load():
    rows, seen = [], set()
    for m in ORDER:
        f = os.path.join(O, f"{m}.jsonl")
        if not os.path.exists(f):
            continue
        for line in open(f):
            r = json.loads(line)
            if r["key"] in seen:  # a restart can leave a duplicate line
                continue
            seen.add(r["key"])
            rows.append({k: r.get(k) for k in ("dataset", "model", "variant", "contamination", "seed",
                                               "pr_auc", "roc_auc", "gap_auc", "mem_gap", "n_attacks_seen")})
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    # Keep only (dataset, seed) pairs where EVERY detector, setting and level
    # finished, so each comparison is paired on identical training sets and a
    # seed cut short by the deadline cannot bias one setting against another.
    full = sum(len(ORDER[m][0]) for m in ORDER) * 3
    n = df.groupby(["dataset", "seed"]).size()
    keep = n[n == full].index
    dropped = n[n != full]
    if len(dropped):
        print("left out (incomplete):", ", ".join(f"{d} seed {s} ({k}/{full})" for (d, s), k in dropped.items()))
    return df.set_index(["dataset", "seed"]).loc[keep].reset_index()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="original")
    args = ap.parse_args()
    df = load()
    if df.empty:
        print("no overfitting results yet")
        return
    df["mem_gap"] = df["mem_gap"].astype(float)
    g = df.groupby(["dataset", "model", "variant", "contamination"])
    t = g[["pr_auc", "roc_auc", "gap_auc", "mem_gap"]].agg(["mean", "std"])
    t.columns = [f"{a}_{b}" for a, b in t.columns]
    t["n_seeds"] = g.size()
    t.round(4).to_csv(os.path.join(TAB, "overfit.csv"))

    out = []
    for (ds, m), sub in df.groupby(["dataset", "model"]):
        order = [v for v in ORDER[m][0] if v in set(sub.variant)]
        lo, hi = order[0], order[-1]
        default = ORDER[m][0][[t.endswith("*") for t in ORDER[m][1]].index(True)] if m != "ecod" else "default"
        row = {"dataset": ds, "model": m, "least_overfit": lo, "default": default, "most_overfit": hi,
               "n_seeds": sub.seed.nunique()}
        for v, tag in ((lo, "lo"), (default, "def"), (hi, "hi")):
            for c in LEVEL_STYLE:
                s = sub[(sub.variant == v) & (sub.contamination == c)]
                row[f"pr_{tag}_{c:g}"] = s.pr_auc.mean()
                row[f"gap_{tag}_{c:g}"] = s.gap_auc.mean()
                if c > 0:
                    row[f"mem_{tag}_{c:g}"] = s.mem_gap.mean()
        out.append(row)
    pd.DataFrame(out).round(4).to_csv(os.path.join(TAB, "overfit_summary.csv"), index=False)

    d = df[df.dataset == args.dataset]
    ms = [m for m in ORDER if m in set(d.model)]
    fig, axes = plt.subplots(2, len(ms), figsize=(3.1 * len(ms), 6.6), squeeze=False)
    for j, m in enumerate(ms):
        order, ticks, xlabel = ORDER[m]
        sub = d[d.model == m]
        x = np.arange(len(order))
        name, col, _ = MODEL_STYLE[m]
        for c, (lab, lc, mk) in LEVEL_STYLE.items():
            s = sub[sub.contamination == c].groupby("variant")["pr_auc"]
            mu, sd = s.mean().reindex(order), s.std().reindex(order)
            axes[0, j].fill_between(x, mu - sd, mu + sd, color=lc, alpha=0.18, lw=0)
            axes[0, j].plot(x, mu, color=lc, marker=mk, lw=2, ms=6, mec=SURF, mew=1.2, label=lab)
            if c > 0:
                s2 = sub[sub.contamination == c].groupby("variant")["mem_gap"]
                axes[1, j].plot(x, s2.mean().reindex(order), color=lc, marker=mk, lw=2, ms=6, mec=SURF, mew=1.2)
        axes[0, j].set_title(name, loc="left", fontsize=11)
        axes[0, j].set_ylim(0, 1)
        axes[1, j].axhline(0, color=INK2, lw=0.8)
        for i in (0, 1):
            axes[i, j].set_xticks(x, ticks, fontsize=8)
        axes[1, j].set_xlabel(xlabel + "  (more overfit ->)", fontsize=8, color=INK2)
    axes[0, 0].set_ylabel("Test PR-AUC")
    axes[1, 0].set_ylabel("Memorisation gap\n(unseen minus seen, ROC-AUC)")
    h, lab = axes[0, 0].get_legend_handles_labels()
    header(fig, h, lab, 3, f"Overfitting, {DS_NAME[args.dataset]}: each detector's capacity knob, least to most overfit")
    fig.text(0.01, -0.01, "Mean of seeds; band = ±1 SD. * = main-grid setting. Memorisation gap > 0: the exact attack "
             "flows seen in training score more normal than unseen flows of the same type.", fontsize=8, color=INK2)
    fig.savefig(os.path.join(FIG, f"overfit_{args.dataset}.png"), bbox_inches="tight")
    plt.close(fig)
    print("wrote overfit.csv, overfit_summary.csv and", f"overfit_{args.dataset}.png;", len(df), "runs")


if __name__ == "__main__":
    main()
