"""Round 2 "overfeeding" tests (professor's review). The term was not defined,
so it is read as "feeding a model so much that it memorises the hidden
attacks", tested three ways on all four main datasets:

  size     training-set size in {25k, 50k, 100k, 200k, 400k}, Isolation
           Forest and autoencoder. More data = more copies of each attack.
  epochs   autoencoder trained for exactly {10, 50, 200} epochs with early
           stopping OFF, keeping the last weights. Overtraining is how an
           autoencoder memorises its training data.
  samples  Isolation Forest max_samples in {64, 256, 1024, 4096, 16384}:
           how much data each tree is fed.

Contamination 0, 1 and 10%. Training sets come from the same nested builder
as the main grid with its original four levels, so the 200k / 256 / early-
stopped points reproduce main-grid runs exactly. One JSON line per run in
results/overfeed/<test>.jsonl; resumable.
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

BASE_LEVELS = [0.0, 0.01, 0.05, 0.10]  # builder levels: keeps sets identical to round 1
RUN_LEVELS = [0.0, 0.01, 0.10]
SIZES = [25_000, 50_000, 100_000, 200_000, 400_000]
EPOCHS = [10, 50, 200]
MAX_SAMPLES = [64, 256, 1024, 4096, 16384]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("test", choices=["size", "epochs", "samples"])
    ap.add_argument("--datasets", nargs="*", default=["original", "corrected", "unsw", "cse2018"])
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--seeds", nargs="*", type=int, default=[0, 1, 2])
    ap.add_argument("--scale", type=float, default=1.0, help="shrink every size, for smoke tests only")
    ap.add_argument("--out")
    args = ap.parse_args()

    cfg = yaml.safe_load(open(args.config))
    P, T, TH = cfg["paths"], cfg["training"], cfg["thresholds"]
    out = args.out or os.path.join(P["results"], "overfeed", f"{args.test}.jsonl")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    done = {r["key"] for r in map(json.loads, open(out))} if os.path.exists(out) else set()
    fixed_fpr = cfg["evaluation"]["fixed_fpr"]

    def variants():
        """(name, n_train, model, model config)"""
        n0 = int(T["n_train"] * args.scale)
        if args.test == "size":
            for n in SIZES:
                for m in ("isolation_forest", "autoencoder"):
                    yield f"n{n}", int(n * args.scale), m, cfg["models"][m]
        elif args.test == "epochs":
            for e in EPOCHS:
                yield f"e{e}", n0, "autoencoder", {**cfg["models"]["autoencoder"], "max_epochs": e, "early_stop": False}
        else:
            for ms in MAX_SAMPLES:
                yield f"ms{ms}", n0, "isolation_forest", {**cfg["models"]["isolation_forest"], "max_samples": ms}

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
        by_n = {}
        for v in variants():
            by_n.setdefault(v[1], []).append(v)

        for seed in args.seeds:
            for n, vs in by_n.items():
                sets = build_training_indices(dev_b, dev_a, n, BASE_LEVELS, seed)
                for c in RUN_LEVELS:
                    todo = [v for v in vs if f"{ds}|{v[0]}|{v[2]}|{c}|{seed}" not in done]
                    if not todo:
                        continue
                    tr = sets[c]
                    n_cal = int(len(tr) * T["calibration_fraction"])
                    cal, fit = tr[:n_cal], tr[n_cal:]
                    ft = FlowTransform(cfg["preprocess"]["clip_sigma"]).fit(X[fit])
                    Xf, Xc, Xt = ft.transform(X[fit]), ft.transform(X[cal]), ft.transform(X[test_idx])
                    for vname, _, mname, mcfg in todo:
                        det = models.make(mname, mcfg, seed)
                        t0 = time.perf_counter(); det.fit(Xf); t_fit = time.perf_counter() - t0
                        s_cal, s_test = det.score(Xc), det.score(Xt)
                        p99 = thresholds.percentile_threshold(s_cal, TH["primary_percentile"])
                        rec = {"key": f"{ds}|{vname}|{mname}|{c}|{seed}", "test": args.test, "dataset": ds,
                               "variant": vname, "model": mname, "n_train": n, "contamination": c, "seed": seed,
                               "n_attacks_in_fit": int(is_attack[fit].sum()), "fit_seconds": t_fit,
                               "epochs": getattr(det, "epochs_run", None),
                               **metrics.threshold_free(y_test, s_test, fixed_fpr),
                               "p99": metrics.at_threshold(y_test, s_test, p99),
                               "per_label": metrics.per_label(lab_test, s_test, {"p99": p99})}
                        with open(out, "a") as f:
                            f.write(json.dumps(rec) + "\n")
                        print(f"  {args.test} {ds:9s} {vname:8s} {mname:17s} c={c:<4g} s={seed} "
                              f"PR-AUC {rec['pr_auc']:.3f} ROC {rec['roc_auc']:.3f} fit {t_fit:6.1f}s", flush=True)


if __name__ == "__main__":
    main()
