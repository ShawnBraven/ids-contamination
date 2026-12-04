"""Week 5: aggregate runs into tables, statistics and figures.

Reads results/runs_*.jsonl, writes results/tables/*.csv|md and
results/figures/*.png. Pure post-processing: no model is touched here.
"""
from __future__ import annotations

import glob
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

R = "results"
FIG, TAB = os.path.join(R, "figures"), os.path.join(R, "tables")
os.makedirs(FIG, exist_ok=True)
os.makedirs(TAB, exist_ok=True)

# Categorical slots 1-7 of the validated reference palette, in fixed order
# (adjacent pairs pass CVD separation). The round-1 models keep slots 1-3 so a
# colour still means the same detector in every figure. Several slots are under
# 3:1 contrast, so every line is direct-labelled and carries its own marker:
# identity is never colour alone.
MODEL_STYLE = {
    "isolation_forest": ("Isolation Forest", "#2a78d6", "o"),
    "autoencoder": ("Autoencoder", "#eb6834", "s"),
    "lof": ("LOF", "#1baf7a", "D"),
    "kmeans": ("k-means", "#eda100", "^"),
    "ocsvm": ("One-Class SVM", "#e87ba4", "v"),
    "ecod": ("ECOD", "#008300", "P"),
    "hbos": ("HBOS", "#6250d6", "X"),
}
RULE_STYLE = {"percentile": ("99th percentile", "#2a78d6", "o", "-"),
              "mad": ("median + 3·MAD", "#eb6834", "s", "--")}
DS_NAME = {"original": "CIC-IDS2017 (original)", "corrected": "CIC-IDS2017 (corrected, Engelen et al.)",
           "cse2018": "CSE-CIC-IDS2018 (improved, block-sampled)", "unsw": "UNSW-NB15 (TTL removed)",
           "unsw_ttl": "UNSW-NB15 (TTL kept)"}
SHORT = {"original": "CIC17 orig.", "corrected": "CIC17 corr.", "cse2018": "CIC18", "unsw": "UNSW"}
# unsw_ttl is a side measurement of the TTL shortcut, not a fourth main dataset.
MAIN = ["original", "corrected", "cse2018", "unsw"]
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#ffffff"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": INK2,
    "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.dpi": 200,
    "legend.frameon": False, "axes.titleweight": "bold", "axes.titlesize": 12,
})
# Round 2 added 0.1-2%. Plotted as evenly spaced categories: the interesting
# region is below 1%, which a linear axis would squeeze into one pixel column.
LEVELS = [0.0, 0.001, 0.0025, 0.005, 0.01, 0.02, 0.05, 0.10]
XT = ["0%", "0.1%", "0.25%", "0.5%", "1%", "2%", "5%", "10%"]
# The per-type heatmap keeps the round-1 levels: 7 models x 8 levels would be
# 56 columns, too narrow to read a number in.
HEAT_LEVELS = [0.0, 0.01, 0.05, 0.10]


def pct(c):
    return XT[LEVELS.index(c)] if c in LEVELS else f"{c:.2%}"


def models_in(df):
    return [m for m in MODEL_STYLE if m in set(df.model)]


def header(fig, handles, labels, ncol, title=None):
    """Fixed 0.8-inch band above the panels: optional title on the left, legend
    beneath it. Measured in inches so every figure gets the same spacing."""
    h_in = fig.get_figheight()
    band = (0.85 if title else 0.5) / h_in
    fig.tight_layout(rect=(0, 0, 1, 1 - band))
    if title:
        fig.text(0.01, 1 - 0.08 / h_in, title, ha="left", va="top", fontweight="bold", fontsize=13, color=INK)
    fig.legend(handles, labels, loc="upper center", ncol=ncol,
               bbox_to_anchor=(0.5, 1 - (0.42 if title else 0.04) / h_in))


def load() -> pd.DataFrame:
    rows = []
    for f in sorted(glob.glob(os.path.join(R, "runs_*.jsonl"))):
        rows += [json.loads(line) for line in open(f)]
    df = pd.DataFrame(rows)
    for rule, key in (("percentile", "pct99"), ("mad", "mad3")):
        for m in ("precision", "recall", "f1", "fpr", "alert_rate"):
            df[f"{rule}_{m}"] = df["thresholds"].map(lambda t, k=key, m=m: t[k][m])
    return df


def mean_sd(df, metric):
    g = df.groupby(["dataset", "model", "contamination"])[metric]
    return g.mean().unstack(), g.std().unstack()


def line_panel(ax, df, ds, metric, ylabel, ylim=None, label_end=True):
    sub = df[df.dataset == ds]
    ends = []
    for m in models_in(sub):
        name, col, mk = MODEL_STYLE[m]
        s = sub[sub.model == m].groupby("contamination")[metric]
        mu, sd = s.mean().reindex(LEVELS), s.std().reindex(LEVELS)
        x = np.arange(len(LEVELS))
        ax.fill_between(x, mu - sd, mu + sd, color=col, alpha=0.15, linewidth=0)
        ax.plot(x, mu, color=col, marker=mk, markersize=7, linewidth=2,
                markeredgecolor=SURF, markeredgewidth=1.5, label=name)
        ends.append((mu.iloc[-1], name))
    ax.set_xticks(np.arange(len(LEVELS)), XT)
    ax.set_xlabel("Attack contamination in training data")
    ax.set_ylabel(ylabel)
    ax.set_title(DS_NAME[ds], loc="left")
    if ylim:
        ax.set_ylim(*ylim)
    if label_end:
        # Direct labels at the line ends, nudged apart so they never collide.
        ends.sort()
        lo, hi = ax.get_ylim()
        gap = 0.06 * (hi - lo)
        placed = []
        for y, name in ends:
            if placed and y - placed[-1] < gap:
                y = placed[-1] + gap
            placed.append(y)
            ax.annotate(name, (len(LEVELS) - 1, y), xytext=(10, 0), textcoords="offset points",
                        va="center", fontsize=10, color=INK)
        ax.set_xlim(-0.2, len(LEVELS) - 1 + 0.9)


def fig_metric(df, metric, ylabel, fname, ylim=None, note=None, chance=False):
    dss = [d for d in MAIN if d in set(df.dataset)]
    rows = (len(dss) + 1) // 2
    fig, axes = plt.subplots(rows, 2, figsize=(14, 5.0 * rows), sharey=True, squeeze=False)
    axes = axes.ravel()
    for ax, ds in zip(axes, dss):
        line_panel(ax, df, ds, metric, ylabel, ylim)
        if chance:
            # PR-AUC of a random detector equals the test attack rate, which
            # differs by dataset (UNSW ~4%, CIC ~18%), so each panel gets its own.
            rate = df[df.dataset == ds]["test_attack_rate"].iloc[0]
            ax.axhline(rate, color=INK2, lw=1, ls=":")
            ax.text(0.02, rate, f" chance {rate:.2f}", color=INK2, fontsize=9, va="bottom",
                    transform=ax.get_yaxis_transform())
    for ax in axes[len(dss):]:
        ax.set_visible(False)
    for i, ax in enumerate(axes):
        if i % 2:
            ax.set_ylabel("")
    h, lab = axes[0].get_legend_handles_labels()
    header(fig, h, lab, len(h))
    if note:
        fig.text(0.01, -0.02, note, fontsize=9, color=INK2)
    fig.savefig(os.path.join(FIG, fname), bbox_inches="tight")
    plt.close(fig)


def fig_thresholds(df, ds):
    """RQ3: recall and false-positive rate under the two label-free rules."""
    sub = df[df.dataset == ds]
    ms = models_in(sub)
    fig, axes = plt.subplots(2, len(ms), figsize=(3.3 * len(ms), 6.6), sharex=True, squeeze=False)
    x = np.arange(len(LEVELS))
    for j, m in enumerate(ms):
        name = MODEL_STYLE[m][0]
        for i, (metric, yl) in enumerate([("recall", "Recall (test)"), ("fpr", "False-positive rate (test)")]):
            ax = axes[i, j]
            for rule, (rname, col, mk, ls) in RULE_STYLE.items():
                s = sub[sub.model == m].groupby("contamination")[f"{rule}_{metric}"]
                mu, sd = s.mean().reindex(LEVELS), s.std().reindex(LEVELS)
                ax.fill_between(x, mu - sd, mu + sd, color=col, alpha=0.15, linewidth=0)
                ax.plot(x, mu, color=col, marker=mk, ls=ls, lw=2, markersize=7,
                        markeredgecolor=SURF, markeredgewidth=1.5, label=rname)
            ax.set_xticks(x, XT, rotation=60, fontsize=8)
            if i == 0:
                ax.set_title(name, loc="left")
            if j == 0:
                ax.set_ylabel(yl)
            if i == 1:
                ax.set_xlabel("Contamination")
    h, lab = axes[0, 0].get_legend_handles_labels()
    header(fig, h, lab, 2, DS_NAME[ds])
    fig.savefig(os.path.join(FIG, f"thresholds_{ds}.png"), bbox_inches="tight")
    plt.close(fig)


def per_label_frame(df):
    rows = []
    for _, r in df.iterrows():
        for lab, v in r["per_label"].items():
            rows.append({"dataset": r.dataset, "model": r.model, "contamination": r.contamination,
                         "seed": r.seed, "label": lab, "n": v["n"], "roc_auc": v["roc_auc"],
                         "recall_percentile": v["recall_percentile"], "recall_mad": v["recall_mad"],
                         "injected": r["train_mix"].get(lab, 0)})
    return pd.DataFrame(rows)


def fig_per_label_heatmap(pl, ds):
    sub = pl[pl.dataset == ds]
    piv = sub.groupby(["label", "model", "contamination"])["roc_auc"].mean().unstack(["model", "contamination"])
    ms = models_in(sub)
    cols = [(m, c) for m in ms for c in HEAT_LEVELS]
    piv = piv.reindex(columns=pd.MultiIndex.from_tuples(cols))  # NaN while a grid is partial
    n = sub.groupby("label")["n"].first()
    piv = piv.loc[n.sort_values(ascending=False).index]
    fig, ax = plt.subplots(figsize=(max(13, 0.75 * len(cols) + 3.5), 0.42 * len(piv) + 1.8))
    # Sequential single-hue ramp (reference blue 100->700): magnitude only.
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("blue", ["#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"])
    im = ax.imshow(piv.values, cmap=cmap, vmin=0.4, vmax=1.0, aspect="auto")
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            v = piv.values[i, j]
            if np.isnan(v):
                continue
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=8,
                    color="#ffffff" if v > 0.75 else INK)
    ax.set_xticks(range(len(cols)), [pct(c) for _, c in cols], fontsize=9)
    ax.set_yticks(range(len(piv)), [f"{lab}  (n={n[lab]:,})" for lab in piv.index], fontsize=9)
    w = len(HEAT_LEVELS)
    for k, m in enumerate(ms):
        ax.text(w * k + (w - 1) / 2, -0.9, MODEL_STYLE[m][0], ha="center", fontweight="bold", fontsize=10)
        if k:
            ax.axvline(w * k - 0.5, color=SURF, lw=3)
    ax.grid(False)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.02, pad=0.01, shrink=0.6)
    cb.set_label("ROC-AUC (attack type vs benign)")
    ax.set_title(f"Per-attack-type detection, mean of 5 seeds — {DS_NAME[ds]}", loc="left", pad=36)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, f"per_attack_{ds}.png"), bbox_inches="tight")
    plt.close(fig)


def fig_masking(pl, ds):
    """Mechanism figure: types injected into training lose detectability;
    types that were barely injected do not."""
    sub = pl[pl.dataset == ds]
    inj10 = sub[(sub.contamination == 0.10) & (sub.model == "lof")].groupby("label")["injected"].mean().sort_values(ascending=False)
    if ds in ("original", "corrected"):
        picks = ["DoS Hulk", "DDoS", "FTP-Patator"]
    else:
        # Two most-injected types, then the rarest type still injected a few
        # hundred times: the same common/common/rare contrast as CIC-IDS2017.
        rare = inj10[(inj10 >= 100) & ~inj10.index.isin(inj10.index[:2])]
        picks = list(inj10.index[:2]) + ([rare.index[-1]] if len(rare) else [])
    fams = list(zip(picks, ["#2a78d6", "#eb6834", "#1baf7a"], ["o", "s", "D"]))
    ms = models_in(sub)
    ncol = 4 if len(ms) > 3 else len(ms)
    nrow = -(-len(ms) // ncol)
    fig, axes = plt.subplots(nrow, ncol, figsize=(3.6 * ncol, 3.9 * nrow), sharey=True, squeeze=False)
    axes = axes.ravel()
    for ax in axes[len(ms):]:
        ax.set_visible(False)
    x = np.arange(len(LEVELS))
    for ax, m in zip(axes, ms):
        name = MODEL_STYLE[m][0]
        for lab, col, mk in fams:
            s = sub[(sub.model == m) & (sub.label == lab)].groupby("contamination")["roc_auc"]
            mu, sd = s.mean().reindex(LEVELS), s.std().reindex(LEVELS)
            ax.fill_between(x, mu - sd, mu + sd, color=col, alpha=0.15, linewidth=0)
            ax.plot(x, mu, color=col, marker=mk, lw=2, markersize=7,
                    markeredgecolor=SURF, markeredgewidth=1.5, label=lab)
        ax.axhline(0.5, color=INK2, lw=1, ls=":")
        ax.set_xticks(x, XT, rotation=60, fontsize=8)
        ax.set_title(name, loc="left")
    for ax in axes[::ncol]:
        ax.set_ylabel("ROC-AUC vs benign")
    axes[0].text(0.02, 0.51, "chance", color=INK2, fontsize=9, transform=axes[0].get_yaxis_transform())
    h, lab = axes[0].get_legend_handles_labels()
    inj = sub[(sub.contamination == 0.10) & (sub.model == "lof")].groupby("label")["injected"].mean()
    lab = [f"{lb} (~{inj.get(lb, 0):,.0f} injected at 10%)" for lb in lab]
    header(fig, h, lab, 3, DS_NAME[ds])
    fig.savefig(os.path.join(FIG, f"masking_{ds}.png"), bbox_inches="tight")
    plt.close(fig)


def fig_runtime(df):
    sub = df[df.contamination == 0.0]
    n = sum(d in set(sub.dataset) for d in MAIN)
    fig, axes = plt.subplots(1, 2, figsize=(12, 1.6 + 0.45 * len(models_in(sub)) * n))
    for ax, (metric, title, fmt) in zip(axes, [("fit_seconds", "Training time (s; LOF fits a 20k subsample)", "{:.1f}s"),
                                               ("score_us_per_flow", "Inference cost (µs per flow)", "{:.1f}")]):
        names, vals, cols = [], [], []
        for ds in [d for d in MAIN if d in set(sub.dataset)]:
            for m in models_in(sub):
                name, col, _ = MODEL_STYLE[m]
                names.append(f"{name}\n{SHORT[ds]}")
                vals.append(sub[(sub.dataset == ds) & (sub.model == m)][metric].mean())
                cols.append(col)
        y = np.arange(len(names))[::-1]
        ax.barh(y, vals, color=cols, height=0.7, edgecolor=SURF, linewidth=2)
        for yi, v in zip(y, vals):
            ax.text(v, yi, "  " + fmt.format(v), va="center", fontsize=9, color=INK)
        ax.set_yticks(y, names, fontsize=9)
        ax.set_xscale("log")
        ax.set_title(title, loc="left")
        ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "runtime.png"), bbox_inches="tight")
    plt.close(fig)


def fig_scores(ds):
    """Score distributions, seed 0: what contamination does to the separation."""
    ms = [m for m in MODEL_STYLE if os.path.exists(os.path.join(R, "scores", f"{ds}_{m}_c0_s0.npz"))]
    fig, axes = plt.subplots(2, len(ms), figsize=(3.3 * len(ms), 5.6), squeeze=False)
    for j, m in enumerate(ms):
        for i, c in enumerate([0.0, 0.1]):
            f = os.path.join(R, "scores", f"{ds}_{m}_c{c:g}_s0.npz")
            if not os.path.exists(f):
                continue
            z = np.load(f)
            s, y = z["test"], z["y"]
            lo, hi = np.percentile(s, [0.5, 99.5])
            bins = np.linspace(lo, hi, 80)
            ax = axes[i, j]
            ax.hist(np.clip(s[y == 0], lo, hi), bins=bins, density=True, color="#2a78d6", alpha=0.6, label="Benign")
            ax.hist(np.clip(s[y == 1], lo, hi), bins=bins, density=True, color="#eb6834", alpha=0.6, label="Attack")
            thr = np.percentile(z["cal"], 99)
            ax.axvline(thr, color=INK, lw=1.2, ls="--")
            ax.set_yticks([])
            ax.set_title(f"{MODEL_STYLE[m][0]}, {int(c * 100)}%", loc="left", fontsize=11)
            if i == 1:
                ax.set_xlabel("Anomaly score (higher = more anomalous)")
    h, lab = axes[0, 0].get_legend_handles_labels()
    h.append(plt.Line2D([], [], color=INK, ls="--"))
    lab.append("99th-percentile threshold")
    header(fig, h, lab, 3, DS_NAME[ds] + " — seed 0")
    fig.savefig(os.path.join(FIG, f"scores_{ds}.png"), bbox_inches="tight")
    plt.close(fig)


def fig_ttl(df):
    """The TTL shortcut: same pipeline on UNSW-NB15 with and without the three
    TTL features, seeds the two runs share only, so the comparison is paired."""
    seeds = sorted(set(df[df.dataset == "unsw_ttl"].seed))
    ms = models_in(df[df.dataset == "unsw_ttl"])
    fig, axes = plt.subplots(1, len(ms), figsize=(4.4 * len(ms), 4.2), sharey=True, squeeze=False)
    axes = axes.ravel()
    lv = sorted(set(df[df.dataset == "unsw_ttl"].contamination))
    x = np.arange(len(lv))
    rows = []
    for ax, m in zip(axes, ms):
        name = MODEL_STYLE[m][0]
        for ds, col, mk, lab in (("unsw", "#2a78d6", "o", "TTL removed (main)"), ("unsw_ttl", "#eb6834", "s", "TTL kept")):
            s = df[(df.dataset == ds) & (df.model == m) & df.seed.isin(seeds)].groupby("contamination")["pr_auc"]
            mu, sd = s.mean().reindex(lv), s.std().reindex(lv)
            ax.fill_between(x, mu - sd, mu + sd, color=col, alpha=0.15, lw=0)
            ax.plot(x, mu, color=col, marker=mk, lw=2, ms=7, mec=SURF, mew=1.5, label=lab)
            rows += [{"model": name, "ttl": ds == "unsw_ttl", "contamination": c, "pr_auc": v} for c, v in mu.items()]
        ax.set_xticks(x, [pct(c) for c in lv])
        ax.set_title(name, loc="left")
        ax.set_xlabel("Contamination")
    axes[0].set_ylabel("PR-AUC")
    pd.DataFrame(rows).pivot_table(index=["model", "contamination"], columns="ttl", values="pr_auc").round(4) \
        .to_csv(os.path.join(TAB, "unsw_ttl_effect.csv"))
    h, lab = axes[0].get_legend_handles_labels()
    header(fig, h, lab, 2, f"UNSW-NB15: the TTL shortcut (seeds {seeds[0]}–{seeds[-1]}, same pipeline otherwise)")
    fig.savefig(os.path.join(FIG, "unsw_ttl_effect.png"), bbox_inches="tight")
    plt.close(fig)


def stats_table(df):
    """Paired (same seed, same benign base) change from 0% contamination,
    with a t-based 95% CI over seeds. Nested training sets make pairing valid."""
    rows = []
    for (ds, m), g in df.groupby(["dataset", "model"]):
        base = g[g.contamination == 0].set_index("seed")
        for c in LEVELS[1:]:
            cur = g[g.contamination == c].set_index("seed")
            for metric in ("pr_auc", "roc_auc", "recall_at_fpr0.01"):
                d = (cur[metric] - base[metric]).dropna()
                if len(d) < 2:
                    continue
                ci = stats.t.ppf(0.975, len(d) - 1) * d.std(ddof=1) / np.sqrt(len(d))
                rows.append({"dataset": ds, "model": MODEL_STYLE[m][0], "contamination": pct(c),
                             "metric": metric, "delta_mean": d.mean(), "ci95": ci,
                             "significant": abs(d.mean()) > ci, "n_seeds": len(d)})
    return pd.DataFrame(rows)


def main():
    df = load()
    df.to_csv(os.path.join(TAB, "all_runs_flat.csv"),
              index=False, columns=[c for c in df.columns if c not in ("thresholds", "per_label", "train_mix")])
    print("runs:", len(df), df.groupby(["dataset", "model"]).size().to_dict())

    metrics = ["pr_auc", "roc_auc", "recall_at_fpr0.01", "percentile_precision", "percentile_recall",
               "percentile_f1", "percentile_fpr", "mad_precision", "mad_recall", "mad_f1", "mad_fpr",
               "fit_seconds", "score_us_per_flow"]
    g = df.groupby(["dataset", "model", "contamination"])[metrics]
    summ = g.mean().round(4).astype(str) + " ± " + g.std().round(4).astype(str)
    summ.to_csv(os.path.join(TAB, "summary_mean_sd.csv"))
    g.mean().to_csv(os.path.join(TAB, "summary_mean.csv"))
    with open(os.path.join(TAB, "summary.md"), "w") as f:
        for ds in [d for d in MAIN + ["unsw_ttl"] if d in set(df.dataset)]:
            sub = df[df.dataset == ds].groupby(["model", "contamination"])
            t = pd.DataFrame({
                "PR-AUC": sub.pr_auc.mean().map("{:.3f}".format) + " ± " + sub.pr_auc.std().map("{:.3f}".format),
                "ROC-AUC": sub.roc_auc.mean().map("{:.3f}".format) + " ± " + sub.roc_auc.std().map("{:.3f}".format),
                "Recall@1%FPR": sub["recall_at_fpr0.01"].mean().map("{:.3f}".format),
                "F1 (p99)": sub.percentile_f1.mean().map("{:.3f}".format),
                "FPR (p99)": sub.percentile_fpr.mean().map("{:.4f}".format),
                "F1 (MAD3)": sub.mad_f1.mean().map("{:.3f}".format),
                "FPR (MAD3)": sub.mad_fpr.mean().map("{:.4f}".format),
            })
            f.write(f"## {DS_NAME[ds]}\n\n" + t.to_markdown() + "\n\n")

    st = stats_table(df)
    st.to_csv(os.path.join(TAB, "paired_deltas.csv"), index=False)

    # Threshold sweep (all rules), averaged over seeds.
    sw = []
    for _, r in df.iterrows():
        for rule, v in r["thresholds"].items():
            sw.append({"dataset": r.dataset, "model": r.model, "contamination": r.contamination,
                       "rule": rule, **{k: v[k] for k in ("precision", "recall", "f1", "fpr", "alert_rate")}})
    pd.DataFrame(sw).groupby(["dataset", "model", "contamination", "rule"]).mean().round(4) \
        .to_csv(os.path.join(TAB, "threshold_sweep.csv"))

    pl = per_label_frame(df)
    pl.groupby(["dataset", "model", "contamination", "label"]).agg(
        n=("n", "first"), injected=("injected", "mean"), roc_auc=("roc_auc", "mean"),
        roc_auc_sd=("roc_auc", "std"), recall_p99=("recall_percentile", "mean"),
        recall_mad3=("recall_mad", "mean")).round(4).to_csv(os.path.join(TAB, "per_attack.csv"))

    fig_metric(df, "pr_auc", "PR-AUC (primary)", "pr_auc.png", chance=True,
               note="Mean of 5 seeds; band = ±1 SD. Dotted line = chance (the test attack rate).")
    fig_metric(df, "roc_auc", "ROC-AUC", "roc_auc.png", note="Mean of 5 seeds; band = ±1 SD.")
    fig_metric(df, "recall_at_fpr0.01", "Recall at 1% false-positive rate", "recall_at_1pct_fpr.png",
               note="Mean of 5 seeds; band = ±1 SD.")
    for ds in [d for d in MAIN if d in set(df.dataset)]:
        fig_thresholds(df, ds)
        fig_per_label_heatmap(pl, ds)
        fig_masking(pl, ds)
        fig_scores(ds)
    fig_runtime(df)
    if {"unsw", "unsw_ttl"} <= set(df.dataset):
        fig_ttl(df)
    print("wrote", sorted(os.listdir(FIG)))


if __name__ == "__main__":
    main()
