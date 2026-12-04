"""Follow-up tests of the masking explanation, on any dataset (fixed test set).

  lof_k        LOF k in {5, 20, 50, 100} x contamination. If "a type is masked
               once it has ~k neighbours of its own kind", masking of a type
               should start when its count in LOF's fit sample approaches k.
  single_type  Inject 2,000 flows (1%) of ONE attack type. If injected types
               become "normal", only that type's detectability should drop.
  if_samples   Isolation Forest max_samples in {64, 256, 1024, 4096}. Tests
               whether IF's robustness comes from each tree seeing few flows.

One JSON line per run in results/ablations/<test>.jsonl (CIC-IDS2017, the
original location) or <test>_<dataset>.jsonl; resumable.

Single-type injection uses the five most common attack types with at least
2,000 development flows; on CIC-IDS2017 that is the original fixed list, so
existing runs resume rather than repeat.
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

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from idsbench import metrics, models, thresholds  # noqa: E402
from idsbench.contamination import build_training_indices  # noqa: E402
from idsbench.data import feature_columns  # noqa: E402
from idsbench.preprocess import FlowTransform  # noqa: E402

SINGLE_TYPES = ["DoS Hulk", "DDoS", "DoS GoldenEye", "FTP-Patator", "SSH-Patator"]
SINGLE_COUNT = 2000  # 1% of 200k; every type above has more than this in dev
# The four levels the first ablation round used; the builder keeps them
# byte-identical regardless of what else the config lists.
BASE_LEVELS = [0.0, 0.01, 0.05, 0.10]
ALL_MODELS = ("isolation_forest", "autoencoder", "lof", "kmeans", "ocsvm", "hbos", "ecod")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("test", choices=["lof_k", "single_type", "if_samples"])
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--dataset", default="original")
    ap.add_argument("--seeds", nargs="*", type=int, default=[0, 1, 2, 3, 4])
    ap.add_argument("--n-train", type=int, help="override, for smoke tests only")
    ap.add_argument("--out")
    args = ap.parse_args()

    cfg = yaml.safe_load(open(args.config))
    P, T, TH = cfg["paths"], cfg["training"], cfg["thresholds"]
    n_train = args.n_train or T["n_train"]
    suffix = "" if args.dataset == "original" else f"_{args.dataset}"
    out = args.out or os.path.join(P["results"], "ablations", f"{args.test}{suffix}.jsonl")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    done = set()
    if os.path.exists(out):
        done = {r["key"] for r in map(json.loads, open(out))}

    df = pd.read_parquet(os.path.join(P["processed"], f"{args.dataset}.parquet"))
    X = df[feature_columns(df)].to_numpy(dtype=np.float64)
    labels = df["label"].to_numpy()
    is_attack = (labels != "BENIGN").astype(np.int8)
    dev = (df["split"] == "dev").to_numpy()
    test_idx = np.flatnonzero(~dev)
    y_test, lab_test = is_attack[test_idx], labels[test_idx]
    dev_b = np.flatnonzero(dev & (is_attack == 0))
    dev_a = np.flatnonzero(dev & (is_attack == 1))
    fixed_fpr = cfg["evaluation"]["fixed_fpr"]
    if args.dataset == "original":
        types = SINGLE_TYPES
    else:
        vc = pd.Series(labels[dev_a]).value_counts()
        types = list(vc[vc >= SINGLE_COUNT].index[:5])
    print(f"{args.dataset}: single-type candidates {types}", flush=True)

    def training_sets(seed):
        """(variant_name, contamination, training indices). Variants share
        one benign base and one shuffle per seed so they differ ONLY in the
        injected rows, exactly as in the main grid."""
        if args.test in ("lof_k", "if_samples"):
            for c, tr in build_training_indices(dev_b, dev_a, n_train, BASE_LEVELS, seed).items():
                yield "natural", c, tr
            return
        rng = np.random.default_rng(seed)
        benign = rng.choice(dev_b, size=n_train, replace=False)
        slots = rng.permutation(n_train)
        perm = rng.permutation(n_train)
        k = int(round(SINGLE_COUNT * n_train / 200_000))
        yield "none", 0.0, benign[perm]
        for i, t in enumerate(types):
            pool = dev_a[labels[dev_a] == t]
            idx = benign.copy()
            idx[slots[:k]] = np.random.default_rng([seed, i]).choice(pool, size=k, replace=False)
            yield t, k / n_train, idx[perm]

    def variants():
        if args.test == "lof_k":
            for k in (5, 20, 50, 100):
                yield f"k{k}", "lof", {**cfg["models"]["lof"], "n_neighbors": k}
        elif args.test == "if_samples":
            for ms in (64, 256, 1024, 4096):
                yield f"ms{ms}", "isolation_forest", {**cfg["models"]["isolation_forest"], "max_samples": ms}
        else:
            for m in ALL_MODELS:
                yield m, m, cfg["models"][m]

    for seed in args.seeds:
        for inj, c, tr in training_sets(seed):
            todo = [v for v in variants() if f"{v[0]}|{inj}|{c}|{seed}" not in done]
            if not todo:
                continue
            n_cal = int(len(tr) * T["calibration_fraction"])
            cal, fit = tr[:n_cal], tr[n_cal:]
            ft = FlowTransform(cfg["preprocess"]["clip_sigma"]).fit(X[fit])
            Xf, Xc, Xt = ft.transform(X[fit]), ft.transform(X[cal]), ft.transform(X[test_idx])
            for vname, mname, mcfg in todo:
                det = models.make(mname, mcfg, seed)
                t0 = time.perf_counter(); det.fit(Xf); t_fit = time.perf_counter() - t0
                s_cal, s_test = det.score(Xc), det.score(Xt)
                # Per-type counts in what the model actually trained on: LOF
                # sees only its subsample, the others see the whole fit set.
                seen = labels[fit][det.fit_idx_] if hasattr(det, "fit_idx_") else labels[fit]
                p99 = thresholds.percentile_threshold(s_cal, TH["primary_percentile"])
                rec = {"key": f"{vname}|{inj}|{c}|{seed}", "test": args.test, "variant": vname, "model": mname,
                       "injected": inj, "contamination": c, "seed": seed, "fit_seconds": t_fit,
                       "seen_counts": pd.Series(seen).value_counts().to_dict(),
                       **metrics.threshold_free(y_test, s_test, fixed_fpr),
                       "p99": metrics.at_threshold(y_test, s_test, p99),
                       "per_label": metrics.per_label(lab_test, s_test, {"p99": p99})}
                with open(out, "a") as f:
                    f.write(json.dumps(rec) + "\n")
                print(f"  {args.test} {vname:16s} inj={inj:14s} c={c:<5g} s={seed} PR-AUC {rec['pr_auc']:.3f} "
                      f"ROC {rec['roc_auc']:.3f} fit {t_fit:5.1f}s", flush=True)


if __name__ == "__main__":
    main()
