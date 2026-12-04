"""Tables and figures for the three follow-up tests (scripts/run_ablations.py).

Writes results/ablations/*.csv and results/figures/ablation_*.png.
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
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

sys.path.insert(0, os.path.dirname(__file__))
from analyze import FIG, HEAT_LEVELS, INK, INK2, SURF, header, pct  # noqa: E402  (shared style)

# The round-1 follow-up tests ran on the 0/1/5/10% levels only; the finer
# round-2 grid applies to the main runs, not to these.
LEVELS = HEAT_LEVELS
XT = [pct(c) for c in LEVELS]

A = os.path.join("results", "ablations")
# Categorical slots 1-4 of the validated palette, in order (adjacent pairs pass).
SLOTS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]
MARKERS = ["o", "s", "D", "^"]


def load(test):
    f = os.path.join(A, f"{test}.jsonl")
    return pd.DataFrame([json.loads(line) for line in open(f)]) if os.path.exists(f) else pd.DataFrame()


def per_label(df):
    rows = []
    for _, r in df.iterrows():
        for lab, v in r["per_label"].items():
            rows.append({"variant": r.variant, "injected": r.injected, "contamination": r.contamination,
                         "seed": r.seed, "label": lab, "roc_auc": v["roc_auc"],
                         "seen": r["seen_counts"].get(lab, 0)})
    return pd.DataFrame(rows)


def lines(ax, df, metric, order, names):
    x = np.arange(len(LEVELS))
    for i, v in enumerate(order):
        s = df[df.variant == v].groupby("contamination")[metric]
        mu, sd = s.mean().reindex(LEVELS), s.std().reindex(LEVELS)
        ax.fill_between(x, mu - sd, mu + sd, color=SLOTS[i], alpha=0.15, lw=0)
        ax.plot(x, mu, color=SLOTS[i], marker=MARKERS[i], lw=2, ms=7, mec=SURF, mew=1.5, label=names[i])
    ax.set_xticks(x, XT)
    ax.set_xlabel("Attack contamination in training data")


def lof_k():
    df = load("lof_k")
    if df.empty:
        return
    order = ["k5", "k20", "k50", "k100"]
    names = ["k = 5", "k = 20 (main runs)", "k = 50", "k = 100"]
    df.groupby(["variant", "contamination"])[["pr_auc", "roc_auc"]].agg(["mean", "std"]).round(4) \
        .to_csv(os.path.join(A, "lof_k_summary.csv"))

    pl = per_label(df)
    base = pl[pl.contamination == 0].set_index(["variant", "seed", "label"])["roc_auc"]
    pl = pl[pl.contamination > 0].copy()
    pl["delta"] = pl["roc_auc"].values - base.reindex(pd.MultiIndex.from_frame(pl[["variant", "seed", "label"]])).values
    pl["k"] = pl["variant"].str[1:].astype(int)
    pl = pl[pl.seen > 0]
    pl["seen_over_k"] = pl["seen"] / pl["k"]
    pl.to_csv(os.path.join(A, "lof_k_per_type.csv"), index=False)

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))
    lines(axes[0], df, "pr_auc", order, names)
    axes[0].set_ylabel("PR-AUC")
    axes[0].set_title("Overall detection", loc="left")
    ax = axes[1]
    for i, v in enumerate(order):
        p = pl[pl.variant == v]
        ax.scatter(p.seen_over_k, p.delta, s=34, color=SLOTS[i], marker=MARKERS[i], edgecolor=SURF, lw=0.8, alpha=0.85)
    ax.set_xscale("log")
    ax.axvline(1, color=INK2, ls="--", lw=1)
    ax.axhline(0, color=INK2, lw=0.8)
    ax.text(1.08, 0.04, "count = k", color=INK2, fontsize=9, transform=ax.get_xaxis_transform())
    ax.set_xlabel("Flows of that attack type in LOF's fit sample, divided by k")
    ax.set_ylabel("Change in that type's ROC-AUC vs 0%")
    ax.set_title("Masking per attack type (all types, levels, seeds)", loc="left")
    h, lab = axes[0].get_legend_handles_labels()
    header(fig, h, lab, 4, "Test 1 — LOF neighbourhood size k (original dataset, 3 seeds)")
    fig.savefig(os.path.join(FIG, "ablation_lof_k.png"), bbox_inches="tight")
    plt.close(fig)


def single_type():
    df = load("single_type")
    if df.empty:
        return
    pl = per_label(df)
    pl["model"] = pl["variant"]
    base = pl[pl.injected == "none"].set_index(["model", "seed", "label"])["roc_auc"]
    inj = pl[pl.injected != "none"].copy()
    inj["delta"] = inj["roc_auc"].values - base.reindex(pd.MultiIndex.from_frame(inj[["model", "seed", "label"]])).values
    tab = inj.groupby(["model", "injected", "label"])["delta"].agg(["mean", "std"]).round(4)
    tab.to_csv(os.path.join(A, "single_type_delta.csv"))

    injected = ["DoS Hulk", "DDoS", "DoS GoldenEye", "FTP-Patator", "SSH-Patator"]
    controls = ["DoS slowloris", "DoS Slowhttptest", "PortScan", "Bot", "Web Attack - Brute Force"]
    cols = injected + controls
    # Diverging: red = lost detectability, grey = unchanged, blue = gained.
    cmap = LinearSegmentedColormap.from_list("div", ["#c0302f", "#e34948", "#f3b4b3", "#f0efec", "#b7d3f6", "#2a78d6", "#1c5cab"])
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4), sharey=True)
    mean = inj.groupby(["model", "injected", "label"])["delta"].mean()
    for ax, m, name in zip(axes, ["isolation_forest", "autoencoder", "lof"], ["Isolation Forest", "Autoencoder", "LOF"]):
        M = np.array([[mean.get((m, r, c), np.nan) for c in cols] for r in injected])
        ax.imshow(M, cmap=cmap, vmin=-0.5, vmax=0.5, aspect="auto")
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                v = M[i, j]
                ax.text(j, i, f"{v:+.2f}", ha="center", va="center", fontsize=8.5,
                        color="#ffffff" if abs(v) > 0.3 else INK)
        ax.axvline(len(injected) - 0.5, color=SURF, lw=4)
        ax.set_xticks(range(len(cols)), [c.replace("Web Attack - ", "Web ") for c in cols], rotation=40, ha="right", fontsize=9)
        ax.set_yticks(range(len(injected)), [f"inject {r}" for r in injected], fontsize=10)
        ax.set_title(name, loc="left")
        ax.grid(False)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
    fig.text(0.01, 1.0, "Test 2 — inject 2,000 flows (1%) of ONE attack type; cell = change in each type's ROC-AUC vs no injection",
             ha="left", va="bottom", fontweight="bold", fontsize=12, color=INK)
    fig.text(0.01, -0.02, "Left block: the five injectable types (diagonal = the injected type itself). Right block: types never injected (controls). "
             "Mean of 3 seeds; red = harder to detect.", fontsize=9, color=INK2)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "ablation_single_type.png"), bbox_inches="tight")
    plt.close(fig)


def if_samples():
    df = load("if_samples")
    if df.empty:
        return
    order = ["ms64", "ms256", "ms1024", "ms4096"]
    names = ["64 flows/tree", "256 (main runs)", "1,024", "4,096"]
    s = df.groupby(["variant", "contamination"])["pr_auc"].agg(["mean", "std"])
    s.round(4).to_csv(os.path.join(A, "if_samples_summary.csv"))
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.4))
    lines(axes[0], df, "pr_auc", order, names)
    axes[0].set_ylabel("PR-AUC")
    axes[0].set_title("Absolute detection", loc="left")
    # Retained fraction of each variant's own clean score: robustness without
    # the clean-data advantage of larger samples mixed in.
    d = df.copy()
    b = d[d.contamination == 0].set_index(["variant", "seed"])["pr_auc"]
    d["retained"] = d["pr_auc"].values / b.reindex(pd.MultiIndex.from_frame(d[["variant", "seed"]])).values
    lines(axes[1], d, "retained", order, names)
    axes[1].set_ylabel("PR-AUC as a fraction of its own 0% score")
    axes[1].set_title("Robustness (relative to clean)", loc="left")
    h, lab = axes[0].get_legend_handles_labels()
    header(fig, h, lab, 4, "Test 3 — Isolation Forest max_samples (original dataset, 3 seeds)")
    fig.savefig(os.path.join(FIG, "ablation_if_samples.png"), bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    lof_k()
    single_type()
    if_samples()
    print("done")
