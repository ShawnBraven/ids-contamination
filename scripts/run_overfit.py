"""Overfitting tests (professor's review), for every detector.

Each detector gets one capacity knob, swept from underfit to overfit; the
main-grid setting is always one point of the sweep, so it reproduces the
grid's score:

  autoencoder       epochs 10, 50, 200 with early stopping OFF (last weights
                    kept), plus the early-stopped default
  isolation_forest  max_samples 64 .. 16,384 (tree depth = log2 of it)
  lof               n_neighbors 5 .. 100 (small k fits local noise)
  kmeans            n_clusters 5 .. 500 (many centroids sit on single points)
  ocsvm             gamma x {0.1, 1, 10, 100} of "scale" (narrow kernels)
  hbos              n_bins 5 .. 200 (fine bins memorise training values)
  ecod              no knob; one run, for its overfitting measures

Test PR-AUC alone cannot show overfitting, so every run also records two
direct measures. Both compare flows the model was FITTED on with held-out
flows from the SAME dev blocks that it never saw, so the only difference
between the two sides is "seen in training" (comparing against the test
blocks instead would mix in the shift between time periods):

  gap_auc   ROC-AUC separating unseen dev benign flows (positives) from seen
            benign flows, using the model's own score. 0.5 = it scores unseen
            normal traffic exactly like what it trained on (no overfitting);
            higher = unseen normal traffic looks more anomalous.
  mem_gap   memorisation of the hidden attacks, per injected attack type:
            ROC-AUC (vs unseen dev benign) of that type's UNSEEN dev flows
            minus the same for the exact flows it was trained on, averaged
            over types weighted by how many were seen (types need >= 10 on
            each side). > 0 = the very flows it saw are scored more normal
            than unseen flows of the same type: memorised, not generalised.

LOF scores a training point with that point among its own neighbours, so its
gap_auc and mem_gap include that self-match. It is a real property of the
model as deployed (it would score a repeated flow the same way), and is
reported, not corrected.

Contamination 0, 1 and 10%, 5 seeds, all four datasets; training sets come
from the same nested builder as round 1. One JSON line per run in
results/overfit/<model>.jsonl; resumable.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np
import pandas as pd
import yaml
from sklearn.metrics import roc_auc_score

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from idsbench import metrics, models, thresholds  # noqa: E402
from idsbench.contamination import build_training_indices  # noqa: E402
from idsbench.data import feature_columns  # noqa: E402
from idsbench.preprocess import FlowTransform  # noqa: E402

BASE_LEVELS = [0.0, 0.01, 0.05, 0.10]  # builder levels: keeps sets identical to round 1
RUN_LEVELS = [0.0, 0.01, 0.10]
GAP_SAMPLE = 20_000  # flows per side (per type for attacks) in the overfitting measures
MIN_PER_TYPE = 10


def variants(model, cfg, d, Xf):
    """(name, model config); the main-grid default is always included."""
    base = cfg["models"][model]
    if model == "autoencoder":
        yield "early", base
        for e in (10, 50, 200):
            yield f"e{e}", {**base, "max_epochs": e, "early_stop": False}
    elif model == "isolation_forest":
        for v in (64, 256, 1024, 4096, 16384):
            yield f"ms{v}", {**base, "max_samples": v}
    elif model == "lof":
        for v in (5, 20, 50, 100):
            yield f"k{v}", {**base, "n_neighbors": v}
    elif model == "kmeans":
        for v in (5, 20, 100, 500):
            yield f"c{v}", {**base, "n_clusters": v}
    elif model == "ocsvm":
        # g1 is the untouched default ("scale"), so it reproduces the main grid.
        for m in (0.1, 1, 10, 100):
            yield f"g{m:g}", base if m == 1 else {**base, "gamma_mult": m}
    elif model == "hbos":
        for v in (5, 10, 50, 200):
            yield f"b{v}", {**base, "n_bins": v}
    else:
        yield "default", base


def auc(neg, pos):
    if len(neg) == 0 or len(pos) == 0:
        return None
    return float(roc_auc_score(np.r_[np.zeros(len(neg)), np.ones(len(pos))], np.r_[neg, pos]))


def sample(rng, idx, n):
    return idx if len(idx) <= n else rng.choice(idx, size=n, replace=False)


def overfit_measures(det, fit, tr, dev_b, dev_a, labels, X, Xf, ft, seed):
    """gap_auc and mem_gap (see module docstring). fit indexes X; Xf = transformed X[fit]."""
    rng = np.random.default_rng(seed)
    # Rows the model actually saw (LOF and OC-SVM fit a subsample of fit).
    seen = det.fit_idx_ if hasattr(det, "fit_idx_") else np.arange(len(fit))
    seen_lab = labels[fit[seen]]
    seen_ben = sample(rng, seen[seen_lab == "BENIGN"], GAP_SAMPLE)
    # Unseen = dev flows in no part of this training set (fit or calibration).
    unseen_ben = sample(rng, np.setdiff1d(dev_b, tr), GAP_SAMPLE)
    s_unseen_ben = det.score(ft.transform(X[unseen_ben]))
    out = {"gap_auc": auc(det.score(Xf[seen_ben]), s_unseen_ben),
           "n_attacks_seen": int((seen_lab != "BENIGN").sum())}
    unseen_att = np.setdiff1d(dev_a, tr)
    diffs, weights, per_type = [], [], {}
    for t in np.unique(seen_lab[seen_lab != "BENIGN"]):
        s_idx = seen[seen_lab == t]
        u_idx = unseen_att[labels[unseen_att] == t]
        if len(s_idx) < MIN_PER_TYPE or len(u_idx) < MIN_PER_TYPE:
            continue
        a_seen = auc(s_unseen_ben, det.score(Xf[sample(rng, s_idx, GAP_SAMPLE)]))
        a_unseen = auc(s_unseen_ben, det.score(ft.transform(X[sample(rng, u_idx, GAP_SAMPLE)])))
        per_type[str(t)] = {"n_seen": int(len(s_idx)), "n_unseen": int(len(u_idx)),
                            "auc_seen": a_seen, "auc_unseen": a_unseen}
        diffs.append(a_unseen - a_seen)
        weights.append(len(s_idx))
    if diffs:
        out["mem_gap"] = float(np.average(diffs, weights=weights))
        out["mem_per_type"] = per_type
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=["isolation_forest", "autoencoder", "lof", "kmeans",
                                                     "ocsvm", "hbos", "ecod"])
    ap.add_argument("--datasets", nargs="*", default=["original", "corrected", "unsw", "cse2018"])
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--seeds", nargs="*", type=int, default=[0, 1, 2, 3, 4])
    ap.add_argument("--scale", type=float, default=1.0, help="shrink n_train, for smoke tests only")
    ap.add_argument("--outdir")
    args = ap.parse_args()

    cfg = yaml.safe_load(open(args.config))
    P, T, TH = cfg["paths"], cfg["training"], cfg["thresholds"]
    outdir = args.outdir or os.path.join(P["results"], "overfit")
    os.makedirs(outdir, exist_ok=True)
    done = set()
    for m in args.models:
        f = os.path.join(outdir, f"{m}.jsonl")
        if os.path.exists(f):
            done |= {r["key"] for r in map(json.loads, open(f))}
    fixed_fpr = cfg["evaluation"]["fixed_fpr"]
    n_train = int(T["n_train"] * args.scale)

    for ds in args.datasets:
        df = pd.read_parquet(os.path.join(P["processed"], f"{ds}.parquet"))
        X = df[feature_columns(df)].to_numpy(dtype=np.float64)
        labels = df["label"].to_numpy()
        is_attack = (labels != "BENIGN").astype(np.int8)
        dev = (df["split"] == "dev").to_numpy()
        test_idx = np.flatnonzero(~dev)
        y_test, lab_test = is_attack[test_idx], labels[test_idx]
        dev_b = np.flatnonzero(dev & (is_attack == 0))
        dev_a = np.flatnonzero(dev & (is_attack == 1))
        del df

        for seed in args.seeds:
            sets = build_training_indices(dev_b, dev_a, n_train, BASE_LEVELS, seed)
            for c in RUN_LEVELS:
                tr = sets[c]
                n_cal = int(len(tr) * T["calibration_fraction"])
                cal, fit = tr[:n_cal], tr[n_cal:]
                ft = None
                for mname in args.models:
                    out = os.path.join(outdir, f"{mname}.jsonl")
                    if ft is None:  # one transform per training set, shared by every detector
                        ft = FlowTransform(cfg["preprocess"]["clip_sigma"]).fit(X[fit])
                        Xf, Xc, Xt = ft.transform(X[fit]), ft.transform(X[cal]), ft.transform(X[test_idx])
                    for vname, mcfg in variants(mname, cfg, Xf.shape[1], Xf):
                        key = f"{ds}|{mname}|{vname}|{c}|{seed}"
                        if key in done:
                            continue
                        det = models.make(mname, mcfg, seed)
                        t0 = time.perf_counter(); det.fit(Xf); t_fit = time.perf_counter() - t0
                        s_cal, s_test = det.score(Xc), det.score(Xt)
                        p99 = thresholds.percentile_threshold(s_cal, TH["primary_percentile"])
                        rec = {"key": key, "dataset": ds, "model": mname, "variant": vname, "contamination": c,
                               "seed": seed, "fit_seconds": t_fit, "epochs": getattr(det, "epochs_run", None),
                               **metrics.threshold_free(y_test, s_test, fixed_fpr),
                               "p99": metrics.at_threshold(y_test, s_test, p99),
                               **overfit_measures(det, fit, tr, dev_b, dev_a, labels, X, Xf, ft, seed)}
                        with open(out, "a") as f:
                            f.write(json.dumps(rec) + "\n")
                        print(f"  {ds:9s} {mname:16s} {vname:7s} c={c:<4g} s={seed} PR-AUC {rec['pr_auc']:.3f} "
                              f"gap {rec['gap_auc']:.3f} mem {rec.get('mem_gap', float('nan')):+.3f} fit {t_fit:6.1f}s",
                              flush=True)


if __name__ == "__main__":
    main()
