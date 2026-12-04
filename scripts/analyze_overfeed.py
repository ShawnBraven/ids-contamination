"""Figures and tables for the overfeeding tests (scripts/run_overfeed.py).

One figure, four rows (what is fed more) by four columns (datasets). Each line
is a contamination level; the question each row answers is whether feeding a
model more makes the hidden attacks hurt MORE (lines spread apart) or less.
Run: python scripts/analyze_overfeed.py
"""
from __future__ import annotations

import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, os.path.dirname(__file__))
from analyze import DS_NAME, FIG, INK2, MAIN, SURF, TAB, header  # noqa: E402  (shared style)

O = os.path.join("results", "overfeed")
# Contamination is ordered, so it gets one sequential hue (reference blue
# steps 250 / 450 / 700), light to dark, plus a distinct marker per level.
LEVEL_STYLE = {0.0: ("clean (0%)", "#86b6ef", "o"), 0.01: ("1% hidden attacks", "#2a78d6", "s"),
               0.10: ("10% hidden attacks", "#0d366b", "D")}
ROWS = [  # (test, model, title, x label, variant order, tick labels)
    ("size", "isolation_forest", "Isolation Forest: training-set size", "Training flows",
     ["n25000", "n50000", "n100000", "n200000", "n400000"], ["25k", "50k", "100k", "200k*", "400k"]),
    ("size", "autoencoder", "Autoencoder: training-set size", "Training flows",
     ["n25000", "n50000", "n100000", "n200000", "n400000"], ["25k", "50k", "100k", "200k*", "400k"]),
    ("epochs", "autoencoder", "Autoencoder: training length", "Epochs (no early stopping)",
     ["early", "e10", "e50", "e200"], ["early stop*", "10", "50", "200"]),
    ("samples", "isolation_forest", "Isolation Forest: flows per tree", "max_samples",
     ["ms64", "ms256", "ms1024", "ms4096", "ms16384"], ["64", "256*", "1,024", "4,096", "16,384"]),
]


def load():
    rows = []
    for t in ("size", "epochs", "samples"):
        f = os.path.join(O, f"{t}.jsonl")
        if os.path.exists(f):
            seen = set()
            for line in open(f):
                r = json.loads(line)
                if r["key"] not in seen:  # a restart can leave a duplicate line
                    seen.add(r["key"])
                    rows.append(r)
    df = pd.DataFrame(rows)
    # The epochs test's baseline is the main grid's early-stopped autoencoder
    # on the same training sets (same seeds, same nested builder).
    base = []
    for ds in MAIN:
        f = os.path.join("results", f"runs_{ds}.jsonl")
        if not os.path.exists(f):
            continue
        for line in open(f):
            r = json.loads(line)
            if r["model"] == "autoencoder" and r["seed"] in (0, 1, 2) and r["contamination"] in LEVEL_STYLE:
                base.append({"test": "epochs", "dataset": ds, "variant": "early", "model": "autoencoder",
                             "contamination": r["contamination"], "seed": r["seed"], "pr_auc": r["pr_auc"],
                             "roc_auc": r["roc_auc"], "epochs": r["epochs"]})
    return pd.concat([df, pd.DataFrame(base)], ignore_index=True) if len(df) else pd.DataFrame(base)


def main():
    df = load()
    if df.empty:
        print("no overfeeding results yet")
        return
    dss = [d for d in MAIN if d in set(df.dataset)]
    fig, axes = plt.subplots(len(ROWS), len(dss), figsize=(4.2 * len(dss), 3.5 * len(ROWS)), squeeze=False)
    for i, (test, model, title, xlabel, order, ticks) in enumerate(ROWS):
        for j, ds in enumerate(dss):
            ax = axes[i, j]
            sub = df[(df.test == test) & (df.model == model) & (df.dataset == ds)]
            x = np.arange(len(order))
            for c, (name, col, mk) in LEVEL_STYLE.items():
                s = sub[sub.contamination == c].groupby("variant")["pr_auc"]
                mu, sd = s.mean().reindex(order), s.std().reindex(order)
                ax.fill_between(x, mu - sd, mu + sd, color=col, alpha=0.18, lw=0)
                ax.plot(x, mu, color=col, marker=mk, lw=2, ms=7, mec=SURF, mew=1.5, label=name)
            ax.set_xticks(x, ticks, fontsize=9)
            if i == 0:
                ax.set_title(DS_NAME[ds], loc="left", fontsize=11)
            if j == 0:
                ax.set_ylabel(f"{title}\n\nPR-AUC", fontsize=10)
            ax.set_xlabel(xlabel, fontsize=9, color=INK2)
    h, lab = axes[0, 0].get_legend_handles_labels()
    header(fig, h, lab, 3, "Overfeeding: does feeding a model more make hidden attacks hurt more?")
    fig.text(0.01, -0.01, "Mean of 3 seeds; band = ±1 SD. * = the setting used in the main runs.", fontsize=9, color=INK2)
    fig.savefig(os.path.join(FIG, "overfeeding.png"), bbox_inches="tight")
    plt.close(fig)

    # Damage = PR-AUC lost to contamination, paired by seed, per setting.
    out = []
    for (test, ds, model, v), g in df.groupby(["test", "dataset", "model", "variant"]):
        p = g.pivot_table(index="seed", columns="contamination", values="pr_auc")
        row = {"test": test, "dataset": ds, "model": model, "variant": v}
        for c in LEVEL_STYLE:
            if c in p:
                row[f"pr_auc_{c:g}"] = p[c].mean()
        for c in (0.01, 0.10):
            if c in p and 0.0 in p:
                d = (p[c] - p[0.0]).dropna()
                row[f"loss_{c:g}"] = d.mean()
                row[f"loss_{c:g}_share"] = (d / p[0.0]).mean()
        out.append(row)
    pd.DataFrame(out).round(4).to_csv(os.path.join(TAB, "overfeeding.csv"), index=False)
    print("wrote overfeeding.png and overfeeding.csv;", len(df), "runs")


if __name__ == "__main__":
    main()
