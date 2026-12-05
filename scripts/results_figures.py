"""Black-and-white figures and LaTeX tables for the results, from the run files.

Every figure distinguishes detectors by marker and line style (never colour),
so it reads correctly printed in greyscale. Every number in the tables is
computed here from results/, so the figures cannot drift from the runs.
Run: python scripts/results_figures.py   (writes results/publication/figures/*.pdf, results/publication/tables/*.tex)
"""
from __future__ import annotations

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

R, OUT = "results", "results/publication"
FIG, TAB = os.path.join(OUT, "figures"), os.path.join(OUT, "tables")
os.makedirs(FIG, exist_ok=True)
os.makedirs(TAB, exist_ok=True)

DS = ["original", "corrected", "unsw", "cse2018"]
DS_NAME = {"original": "CIC-IDS2017", "corrected": "CIC-IDS2017 (corrected)", "unsw": "UNSW-NB15",
           "cse2018": "CSE-CIC-IDS2018"}
SHORT = {"original": "CIC-17", "corrected": "CIC-17 corr.", "unsw": "UNSW-NB15", "cse2018": "CIC-18"}
MODELS = ["autoencoder", "lof", "ocsvm", "kmeans", "isolation_forest", "hbos", "ecod"]
NAME = {"autoencoder": "Autoencoder", "lof": "LOF", "ocsvm": "OC-SVM", "kmeans": "k-means",
        "isolation_forest": "Isolation Forest", "hbos": "HBOS", "ecod": "ECOD"}
# Greyscale encoding: joint-shape detectors solid, per-feature/isolation dashed.
STYLE = {"autoencoder": ("o", "-", "0.0"), "lof": ("s", "-", "0.35"), "ocsvm": ("^", "-", "0.55"),
         "kmeans": ("v", "-", "0.7"), "isolation_forest": ("D", "--", "0.0"), "hbos": ("x", "--", "0.4"),
         "ecod": ("P", "--", "0.65")}
LEVELS = [0.0, 0.001, 0.0025, 0.005, 0.01, 0.02, 0.05, 0.10]
XT = ["0", "0.1", "0.25", "0.5", "1", "2", "5", "10"]

plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
                     "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "legend.fontsize": 7,
                     "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.linewidth": 0.6,
                     "lines.linewidth": 1.0, "lines.markersize": 3.5, "pdf.fonttype": 42,
                     "axes.spines.top": False, "axes.spines.right": False})
COL1, COL2 = 3.5, 7.16  # IEEE column and page widths, inches


def runs():
    rows = [json.loads(l) for d in DS for l in open(os.path.join(R, f"runs_{d}.jsonl"))]
    df = pd.DataFrame(rows)
    for k in ("pct99", "mad3"):
        df[f"{k}_fpr"] = df.thresholds.map(lambda t: t[k]["fpr"])
        df[f"{k}_rec"] = df.thresholds.map(lambda t: t[k]["recall"])
        df[f"{k}_f1"] = df.thresholds.map(lambda t: t[k]["f1"])
    return df


def line(ax, x, y, m, **kw):
    mk, ls, c = STYLE[m]
    ax.plot(x, y, marker=mk, ls=ls, color=c, mfc="white" if mk not in ("x",) else c, mec=c, mew=0.8,
            label=NAME[m], **kw)


def fig_grid(df):
    """PR-AUC vs contamination, four panels."""
    fig, axes = plt.subplots(2, 2, figsize=(COL2, 4.2), sharex=True)
    x = np.arange(len(LEVELS))
    for ax, d in zip(axes.flat, DS):
        sub = df[df.dataset == d]
        for m in MODELS:
            mu = sub[sub.model == m].groupby("contamination").pr_auc.mean().reindex(LEVELS)
            line(ax, x, mu.values, m)
        chance = sub.test_attack_rate.iloc[0]
        ax.axhline(chance, color="0.5", lw=0.6, ls=":")
        ax.text(len(LEVELS) - 1, chance + 0.015, "chance", ha="right", fontsize=6.5, color="0.35")
        ax.set_title(DS_NAME[d])
        ax.set_ylim(0, 1)
        ax.set_xticks(x, XT)
        ax.grid(axis="y", lw=0.3, color="0.85")
    for ax in axes[1]:
        ax.set_xlabel("Training contamination (%), not to scale")
    for ax in axes[:, 0]:
        ax.set_ylabel("PR-AUC")
    h, lab = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, lab, ncol=7, loc="upper center", frameon=False, bbox_to_anchor=(0.5, 1.02), handlelength=2.6)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(FIG, "grid.pdf"), bbox_inches="tight")
    plt.close(fig)


def fig_heat(df):
    """Share of clean PR-AUC lost, greyscale, with values printed."""
    p = df.groupby(["dataset", "model", "contamination"]).pr_auc.mean().unstack()
    cols, labels = [], []
    for d in DS:
        for c in (0.01, 0.10):
            cols.append((d, c))
            labels.append(f"{c * 100:g}%")
    M = np.array([[1 - p.loc[(d, m), c] / p.loc[(d, m), 0.0] for d, c in cols] for m in MODELS])
    # ECOD and OC-SVM are below chance even when clean on 2018 (ROC-AUC < 0.15): a loss share is meaningless.
    mask = np.zeros_like(M, bool)
    for m in ("ecod", "ocsvm"):
        roc0 = df[(df.dataset == "cse2018") & (df.model == m) & (df.contamination == 0)].roc_auc.mean()
        if roc0 < 0.5:
            mask[MODELS.index(m), 6:8] = True
    fig, ax = plt.subplots(figsize=(COL2, 2.35))
    shown = np.where(mask, np.nan, np.clip(M, 0, 0.8))
    ax.imshow(shown, cmap="Greys", vmin=0, vmax=0.85, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            if mask[i, j]:
                ax.text(j, i, "n/a", ha="center", va="center", fontsize=6.5, color="0.3", style="italic")
            else:
                v = M[i, j]
                ax.text(j, i, f"{v * 100:.0f}", ha="center", va="center", fontsize=7,
                        color="white" if v > 0.45 else "black")
    ax.set_yticks(range(len(MODELS)), [NAME[m] for m in MODELS])
    ax.set_xticks(range(len(cols)), labels)
    for k, d in enumerate(DS):
        ax.text(2 * k + 0.5, -0.95, DS_NAME[d], ha="center", va="bottom", fontsize=7.5)
        if k:
            ax.axvline(2 * k - 0.5, color="white", lw=2.5)
    ax.axhline(3.5, color="white", lw=2.5)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.savefig(os.path.join(FIG, "heat.pdf"), bbox_inches="tight")
    plt.close(fig)
    return M, mask


ABL_SFX = {"original": "", "corrected": "_corrected", "unsw": "_unsw", "cse2018": "_cse2018"}


def single_type():
    """Per dataset x detector x injected type x label: mean change in ROC-AUC
    (vs the uncontaminated set of the same seed) when 2,000 flows (1%) of ONE
    attack type are injected."""
    out = []
    for d in DS:
        rows = []
        for l in open(os.path.join(R, "ablations", f"single_type{ABL_SFX[d]}.jsonl")):
            r = json.loads(l)
            for lab, v in r["per_label"].items():
                rows.append((r["model"], r["injected"], r["seed"], lab, v["roc_auc"]))
        x = pd.DataFrame(rows, columns=["model", "inj", "seed", "label", "roc"])
        base = x[x.inj == "none"].set_index(["model", "seed", "label"]).roc
        x = x[x.inj != "none"].copy()
        x["delta"] = [r.roc - base[(r.model, r.seed, r.label)] for r in x.itertuples()]
        g = x.groupby(["model", "inj", "label"]).delta.mean().reset_index()
        g["dataset"] = d
        out.append(g)
    return pd.concat(out)


def lof_k():
    """Per dataset x k x contamination x seed x label: change in that type's
    ROC-AUC vs clean training, and how many copies of it LOF's fit sample held."""
    rows = []
    for d in DS:
        R_ = [json.loads(l) for l in open(os.path.join(R, "ablations", f"lof_k{ABL_SFX[d]}.jsonl"))]
        base = {(r["variant"], r["seed"]): r for r in R_ if r["contamination"] == 0}
        for r in R_:
            if r["contamination"] == 0:
                continue
            b = base[(r["variant"], r["seed"])]
            for lab, v in r["per_label"].items():
                rows.append((d, int(r["variant"][1:]), r["contamination"], r["seed"], lab,
                             r["seen_counts"].get(lab, 0), v["roc_auc"] - b["per_label"][lab]["roc_auc"]))
    return pd.DataFrame(rows, columns=["dataset", "k", "c", "seed", "label", "seen", "delta"])


def fig_mechanism(st, lk):
    """(a) LOF per attack type, CIC-IDS2017. (b) Loss of the injected type per
    detector and dataset. (c) LOF masking onset vs k, CIC datasets pooled."""
    t = pd.read_csv(os.path.join(R, "tables", "per_attack.csv"))
    t = t[(t.dataset == "original") & (t.model == "lof")]
    fig, axes = plt.subplots(1, 3, figsize=(COL2, 2.25), gridspec_kw={"width_ratios": [1, 1.25, 1]})
    ax = axes[0]
    x = np.arange(len(LEVELS))
    for lab, name, mk, ls in (("DoS Hulk", "DoS Hulk", "o", "-"), ("DDoS", "DDoS", "s", "-"),
                              ("FTP-Patator", "FTP-Patator", "^", "--"), ("Web Attack - XSS", "XSS", "D", ":")):
        s = t[t.label == lab].set_index("contamination").roc_auc.reindex(LEVELS)
        ax.plot(x, s.values, marker=mk, ls=ls, color="black", mfc="white", label=name)
    ax.axhline(0.5, color="0.5", lw=0.6, ls=":")
    ax.set_xticks(x, XT, fontsize=6)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("Training contamination (%)")
    ax.set_ylabel("ROC-AUC vs benign")
    ax.set_title("(a) LOF per attack type, CIC-IDS2017")
    ax.legend(frameon=False, loc="lower left", fontsize=6)
    # (b) injected-type loss, mean over injected types, per detector, four datasets as bar shades.
    ax = axes[1]
    own = st[st.inj == st.label].groupby(["dataset", "model"]).delta.mean()
    shades = {"original": ("0.0", ""), "corrected": ("0.35", ""), "unsw": ("white", "////"), "cse2018": ("0.7", "")}
    w = 0.2
    for i, d in enumerate(DS):
        col, hatch = shades[d]
        ax.bar(np.arange(len(MODELS)) + (i - 1.5) * w, [own[(d, m)] for m in MODELS], w, color=col, hatch=hatch,
               edgecolor="black", lw=0.4, label=DS_NAME[d].replace("CIC-IDS2017 (corrected)", "CIC-17 corr.")
               .replace("CIC-IDS2017", "CIC-17").replace("CSE-CIC-IDS2018", "CIC-18"))
    ax.axhline(0, color="black", lw=0.5)
    ax.set_xticks(range(len(MODELS)), [NAME[m].replace("Isolation Forest", "IF").replace("Autoencoder", "AE")
                                        for m in MODELS], fontsize=6.5, rotation=30, ha="right")
    ax.set_ylabel("Δ ROC-AUC of injected type")
    ax.set_title("(b) Injecting one type (1%) masks that type")
    ax.legend(frameon=False, fontsize=6, loc="upper center", bbox_to_anchor=(0.5, -0.32), ncol=4, handlelength=1.2,
              columnspacing=0.8)
    # (c) onset vs k, pooled over the three CIC datasets.
    ax = axes[2]
    bins, blab = [0, 5, 20, 50, 100, np.inf], ["≤5", "6–20", "21–50", "51–100", ">100"]
    c = lk[lk.dataset != "unsw"].copy()
    c["bin"] = pd.cut(c.seen, bins, labels=blab, include_lowest=True)
    for k, mk, col in ((5, "o", "0.0"), (20, "s", "0.3"), (50, "^", "0.55"), (100, "D", "0.75")):
        mu = c[c.k == k].groupby("bin", observed=False).delta.mean().reindex(blab)
        ax.plot(range(len(blab)), mu.values, marker=mk, color=col, mfc="white", mec=col, label=f"k = {k}")
    ax.axhline(0, color="0.5", lw=0.6, ls=":")
    ax.set_xticks(range(len(blab)), blab, fontsize=6.5)
    ax.set_xlabel("Copies in LOF's fit sample")
    ax.set_ylabel("Δ ROC-AUC of that type")
    ax.set_title("(c) Onset moves with k (CIC data)")
    ax.legend(frameon=False, fontsize=6, loc="upper center", bbox_to_anchor=(0.5, -0.32), ncol=4, handlelength=1.4,
              columnspacing=0.8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "mechanism.pdf"), bbox_inches="tight")
    plt.close(fig)


def single_table(st):
    """Injected-type loss (mean) and share of other types within ±0.02."""
    rows = []
    for m in MODELS:
        cells = []
        for d in DS:
            g = st[(st.dataset == d) & (st.model == m)]
            own = g[g.inj == g.label].delta.mean()
            oth = (g[g.inj != g.label].delta.abs() <= 0.02).mean()
            o = 0.0 if abs(own) < 0.005 else own  # no "-0.00"
            cells.append((f"${o:+.2f}$" if o else "$0.00$") + f" / {oth * 100:.0f}")
        rows.append(f"{NAME[m]} & " + " & ".join(cells) + r" \\")
    write("single.tex", "\n".join(rows))


OF_ORDER = {
    "autoencoder": (["e10", "early", "e50", "e200"], ["10", "ES*", "50", "200"], "epochs"),
    "isolation_forest": (["ms64", "ms256", "ms1024", "ms4096", "ms16384"], ["64", "256*", "1k", "4k", "16k"], "flows per tree"),
    "lof": (["k100", "k50", "k20", "k5"], ["100", "50", "20*", "5"], "neighbours k"),
    "kmeans": (["c5", "c20", "c100", "c500"], ["5", "20*", "100", "500"], "clusters"),
    "ocsvm": (["g0.1", "g1", "g10", "g100"], ["0.1", "1*", "10", "100"], "γ multiplier"),
    "hbos": (["b5", "b10", "b50", "b200"], ["5", "10*", "50", "200"], "bins"),
}


def overfit_runs():
    rows, seen = [], set()
    for f in os.listdir(os.path.join(R, "overfit")):
        for l in open(os.path.join(R, "overfit", f)):
            r = json.loads(l)
            if r["key"] not in seen:
                seen.add(r["key"])
                rows.append({k: r.get(k) for k in ("dataset", "model", "variant", "contamination", "seed",
                                                   "pr_auc", "gap_auc", "mem_gap")})
    return pd.DataFrame(rows)


def fig_overfit(of):
    """Top: PR-AUC vs capacity (mean over datasets). Bottom: memorisation gap at 10%."""
    ms = list(OF_ORDER)
    fig, axes = plt.subplots(2, len(ms), figsize=(COL2, 3.3), sharey="row")
    lv = [(0.0, "clean", "o", "0.65"), (0.01, "1%", "s", "0.35"), (0.10, "10%", "D", "0.0")]
    for j, m in enumerate(ms):
        order, ticks, xl = OF_ORDER[m]
        sub = of[of.model == m]
        x = np.arange(len(order))
        for c, lab, mk, col in lv:
            # mean over datasets of per-dataset means over seeds
            mu = sub[sub.contamination == c].groupby(["dataset", "variant"]).pr_auc.mean().groupby("variant").mean()
            axes[0, j].plot(x, mu.reindex(order).values, marker=mk, color=col, mfc="white", mec=col, label=lab)
        for c, lab, mk, col in lv[1:]:
            mg = sub[sub.contamination == c].groupby(["dataset", "variant"]).mem_gap.mean().groupby("variant").mean()
            axes[1, j].plot(x, mg.reindex(order).values, marker=mk, color=col, mfc="white", mec=col, label=lab)
        axes[0, j].set_title(NAME[m])
        axes[1, j].axhline(0, color="0.5", lw=0.6, ls=":")
        for i in (0, 1):
            axes[i, j].set_xticks(x, ticks, fontsize=6.5)
            axes[i, j].grid(axis="y", lw=0.3, color="0.85")
        axes[1, j].set_xlabel(xl + " →", fontsize=7)
    axes[0, 0].set_ylabel("Test PR-AUC")
    axes[1, 0].set_ylabel("Memorisation gap")
    axes[0, 0].set_ylim(0, 1)
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, ncol=3, loc="upper center", frameon=False, bbox_to_anchor=(0.5, 1.03), title=None)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(FIG, "overfit.pdf"), bbox_inches="tight")
    plt.close(fig)


def fig_thresholds(df):
    sub = df[(df.dataset == "original") & (df.contamination == 0.10)]
    g = sub.groupby("model")[["pct99_fpr", "mad3_fpr"]].mean().reindex(MODELS)
    fig, ax = plt.subplots(figsize=(COL1, 1.9))
    x = np.arange(len(MODELS))
    ax.bar(x - 0.2, g.pct99_fpr * 100, 0.38, color="0.25", label="99th percentile")
    ax.bar(x + 0.2, g.mad3_fpr * 100, 0.38, color="white", edgecolor="black", hatch="////", lw=0.6,
           label="median + 3·MAD")
    ax.set_xticks(x, [NAME[m].replace("Isolation Forest", "IF") for m in MODELS], fontsize=6.5)
    ax.set_ylabel("Test FPR (%)")
    ax.legend(frameon=False)
    ax.grid(axis="y", lw=0.3, color="0.85")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "thresholds.pdf"), bbox_inches="tight")
    plt.close(fig)


def write(name, s):
    open(os.path.join(TAB, name), "w").write(s)


def tables(df, of, M, mask):
    f = lambda v: f"{v:.3f}"
    # T: PR-AUC mean ± SD at four levels, all datasets.
    lv = [0.0, 0.0025, 0.01, 0.10]
    g = df.groupby(["dataset", "model", "contamination"]).pr_auc.agg(["mean", "std"])
    lines = []
    for d in DS:
        lines.append(rf"\multicolumn{{5}}{{l}}{{\textit{{{DS_NAME[d]}}} (chance $=$ {df[df.dataset == d].test_attack_rate.iloc[0]:.3f})}} \\")
        best = {c: g.loc[d].xs(c, level="contamination")["mean"].idxmax() for c in lv}
        for m in MODELS:
            cells = []
            for c in lv:
                mu, sd = g.loc[(d, m, c)]
                s = f"{mu:.2f}\\,$\\pm$\\,{sd:.2f}"
                cells.append(rf"\textbf{{{s}}}" if best[c] == m else s)
            lines.append(f"\\quad {NAME[m]} & " + " & ".join(cells) + r" \\")
        lines.append(r"\addlinespace")
    write("prauc.tex", "\n".join(lines[:-1]))
    # Paired deltas at 1%: how many detector x dataset cells are significant.
    pdl = pd.read_csv(os.path.join(R, "tables", "paired_deltas.csv"))
    sig = pdl[(pdl.metric == "pr_auc")]
    # Overfitting summary.
    s = pd.read_csv(os.path.join(R, "tables", "overfit_summary.csv")).groupby("model").mean(numeric_only=True)
    rows = []
    for m in ["autoencoder", "isolation_forest", "lof", "kmeans", "ocsvm", "hbos", "ecod"]:
        r = s.loc[m]
        z = lambda v: f"{0.0 if abs(v) < 5e-4 else v:+.3f}".replace("+0.000", "0.000")  # no "-0.000"
        rows.append(f"{NAME[m]} & {r['pr_def_0']:.2f} $\\to$ {r['pr_hi_0']:.2f} & {r['pr_def_0.1']:.2f} $\\to$ {r['pr_hi_0.1']:.2f}"
                    f" & {r['gap_hi_0']:.2f} & {z(r['mem_def_0.1'])} & {z(r['mem_hi_0.1'])} \\\\")
    write("overfit.tex", "\n".join(rows))
    # Thresholds over everything.
    rng = df.groupby("model")[["pct99_fpr", "mad3_fpr"]].agg(["min", "max"]).reindex(MODELS)
    rows = [f"{NAME[m]} & {rng.loc[m, ('pct99_fpr', 'min')] * 100:.1f}--{rng.loc[m, ('pct99_fpr', 'max')] * 100:.1f}"
            f" & {rng.loc[m, ('mad3_fpr', 'min')] * 100:.1f}--{rng.loc[m, ('mad3_fpr', 'max')] * 100:.1f} \\\\" for m in MODELS]
    write("thresholds.tex", "\n".join(rows))
    # RQ2: clean-best vs contaminated-best detector, paired over seeds, at 0%
    # and 10%; Holm correction over every comparison made. Paired t-tests
    # because with 5 seeds a Wilcoxon test cannot fall below p = 0.0625.
    from scipy import stats
    tests = []
    for d in DS:
        g = df[df.dataset == d]
        m0 = g[g.contamination == 0].groupby("model").pr_auc.mean().idxmax()
        m10 = g[g.contamination == 0.1].groupby("model").pr_auc.mean().idxmax()
        for c in (0.0, 0.1):
            a = g[(g.model == m0) & (g.contamination == c)].sort_values("seed").pr_auc.values
            b = g[(g.model == m10) & (g.contamination == c)].sort_values("seed").pr_auc.values
            p = stats.ttest_rel(a, b).pvalue if m0 != m10 else np.nan
            tests.append([d, c, m0, m10, a.mean(), b.mean(), p])
    t = pd.DataFrame(tests, columns=["d", "c", "m0", "m10", "a", "b", "p"])
    v = t.dropna()
    order = np.argsort(v.p.values)
    adj, run = np.empty(len(v)), 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (len(v) - i) * v.p.values[k]))
        adj[k] = run
    t.loc[v.index, "holm"] = adj
    rows = []
    for d in DS:
        r0, r1 = t[(t.d == d) & (t.c == 0)].iloc[0], t[(t.d == d) & (t.c == 0.1)].iloc[0]
        if r0.m0 == r0.m10:
            rows.append(f"{SHORT[d]} & {NAME[r0.m0]} & \\multicolumn{{2}}{{c}}{{same detector}} & -- \\\\")
            continue
        fmt = lambda p: "$<$0.001" if p < 0.001 else f"{p:.3f}"
        rows.append(f"{SHORT[d]} & {NAME[r0.m0]} vs {NAME[r0.m10]} & {r0.a:.2f} vs {r0.b:.2f} & {r1.a:.2f} vs {r1.b:.2f}"
                    f" & {fmt(max(r0.holm, r1.holm))} \\\\")
    write("ranking.tex", "\n".join(rows))
    # Training-set size: PR-AUC at 0% and 10%, mean over datasets of per-dataset
    # means over seeds (3 seeds; 200k reproduces the main grid exactly).
    sz = pd.DataFrame([json.loads(l) for l in open(os.path.join(R, "overfeed", "size.jsonl"))]).drop_duplicates("key")
    g = sz.groupby(["model", "variant", "contamination", "dataset"]).pr_auc.mean().groupby(["model", "variant", "contamination"]).mean()
    order = ["n25000", "n50000", "n100000", "n200000", "n400000"]
    rows = []
    for m in ("autoencoder", "isolation_forest"):
        for c, lab in ((0.0, "clean"), (0.10, "\\pct{10}")):
            rows.append(f"{NAME[m]}, {lab} & " + " & ".join(f"{g[(m, v, c)]:.2f}" for v in order) + " \\\\")
    write("size.tex", "\n".join(rows))
    return sig


if __name__ == "__main__":
    df = runs()
    of = overfit_runs()
    fig_grid(df)
    M, mask = fig_heat(df)
    st, lk = single_type(), lof_k()
    fig_mechanism(st, lk)
    single_table(st)
    fig_overfit(of)
    fig_thresholds(df)
    sig = tables(df, of, M, mask)
    print("figures:", sorted(os.listdir(FIG)))
    print("tables:", sorted(os.listdir(TAB)))
    print("overfit runs:", len(of), "main runs:", len(df))
