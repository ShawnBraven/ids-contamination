"""Weeks 2-4: train every (dataset, contamination, model, seed) and score the
fixed test set. One JSON line per run in results/runs.jsonl; re-running skips
finished runs, so a crash costs one run, not the grid.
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

MODELS = ["isolation_forest", "autoencoder", "lof", "kmeans", "ocsvm", "ecod", "hbos"]


def done_keys(path):
    if not os.path.exists(path):
        return set()
    with open(path) as f:
        return {(r["dataset"], r["contamination"], r["model"], r["seed"]) for r in map(json.loads, f)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--datasets", nargs="*")
    ap.add_argument("--models", nargs="*", default=MODELS)
    ap.add_argument("--seeds", nargs="*", type=int)
    ap.add_argument("--n-train", type=int, help="override, for smoke tests only")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    cfg = yaml.safe_load(open(args.config))
    P, T, TH = cfg["paths"], cfg["training"], cfg["thresholds"]
    n_train = args.n_train or T["n_train"]
    seeds = args.seeds if args.seeds is not None else T["seeds"]
    out = args.out or os.path.join(P["results"], "runs.jsonl")
    score_dir = os.path.join(P["results"], "scores")
    os.makedirs(score_dir, exist_ok=True)
    finished = done_keys(out)
    fixed_fpr = cfg["evaluation"]["fixed_fpr"]

    for ds in args.datasets or cfg["datasets"]:
        df = pd.read_parquet(os.path.join(P["processed"], f"{ds}.parquet"))
        fc = feature_columns(df)
        X = df[fc].to_numpy(dtype=np.float64)
        labels = df["label"].to_numpy()
        is_attack = (labels != "BENIGN").astype(np.int8)
        dev = (df["split"] == "dev").to_numpy()
        test_idx = np.flatnonzero(~dev)
        y_test, lab_test = is_attack[test_idx], labels[test_idx]
        dev_b = np.flatnonzero(dev & (is_attack == 0))
        dev_a = np.flatnonzero(dev & (is_attack == 1))
        print(f"[{ds}] test {len(test_idx):,} ({y_test.mean():.2%} attack) | dev benign {len(dev_b):,} attack {len(dev_a):,}")

        for seed in seeds:
            sets = build_training_indices(dev_b, dev_a, n_train, T["contamination"], seed)
            for c, tr in sets.items():
                todo = [m for m in args.models if (ds, c, m, seed) not in finished]
                if not todo:
                    continue
                n_cal = int(len(tr) * T["calibration_fraction"])
                cal, fit = tr[:n_cal], tr[n_cal:]  # tr is already shuffled
                ft = FlowTransform(cfg["preprocess"]["clip_sigma"]).fit(X[fit])
                Xf, Xc, Xt = ft.transform(X[fit]), ft.transform(X[cal]), ft.transform(X[test_idx])
                train_mix = pd.Series(labels[tr]).value_counts().to_dict()

                for m in todo:
                    det = models.make(m, cfg["models"][m], seed)
                    t0 = time.perf_counter(); det.fit(Xf); t_fit = time.perf_counter() - t0
                    s_cal = det.score(Xc)
                    t0 = time.perf_counter(); s_test = det.score(Xt); t_score = time.perf_counter() - t0

                    rec = {"dataset": ds, "contamination": c, "model": m, "seed": seed,
                           "n_fit": len(fit), "n_cal": len(cal), "n_test": len(test_idx),
                           "test_attack_rate": float(y_test.mean()),
                           "train_attack_rate": float(is_attack[tr].mean()),
                           "train_mix": train_mix,
                           "fit_seconds": t_fit, "score_seconds": t_score,
                           "score_us_per_flow": 1e6 * t_score / len(test_idx),
                           "epochs": getattr(det, "epochs_run", None),
                           **metrics.threshold_free(y_test, s_test, fixed_fpr)}
                    rules = {}
                    for p in TH["sweep_percentile"]:
                        rules[f"pct{p:g}"] = thresholds.percentile_threshold(s_cal, p)
                    for k in TH["sweep_mad_k"]:
                        rules[f"mad{k:g}"] = thresholds.mad_threshold(s_cal, k)
                    rec["thresholds"] = {r: metrics.at_threshold(y_test, s_test, t) for r, t in rules.items()}
                    prim = {"percentile": rules[f"pct{TH['primary_percentile']:g}"],
                            "mad": rules[f"mad{TH['primary_mad_k']:g}"]}
                    rec["per_label"] = metrics.per_label(lab_test, s_test, prim)

                    if seed == seeds[0]:
                        np.savez_compressed(os.path.join(score_dir, f"{ds}_{m}_c{c:g}_s{seed}.npz"),
                                            test=s_test.astype(np.float32), cal=s_cal.astype(np.float32),
                                            y=y_test, cal_attack=is_attack[cal])
                    with open(out, "a") as f:
                        f.write(json.dumps(rec) + "\n")
                    print(f"  {ds} c={c:<5g} {m:17s} s={seed} PR-AUC {rec['pr_auc']:.3f} "
                          f"ROC {rec['roc_auc']:.3f} R@1%FPR {rec['recall_at_fpr0.01']:.3f} "
                          f"fit {t_fit:6.1f}s score {t_score:5.1f}s", flush=True)


if __name__ == "__main__":
    main()
