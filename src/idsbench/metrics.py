"""Evaluation on the held-out test set. Labels are used HERE and nowhere upstream."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve


def threshold_free(y: np.ndarray, s: np.ndarray, fixed_fpr: float) -> dict:
    fpr, tpr, _ = roc_curve(y, s)
    return {
        "pr_auc": float(average_precision_score(y, s)),
        "roc_auc": float(roc_auc_score(y, s)),
        # best recall achievable while keeping false alarms at or under the cap
        f"recall_at_fpr{fixed_fpr:g}": float(tpr[fpr <= fixed_fpr].max()),
    }


def at_threshold(y: np.ndarray, s: np.ndarray, thr: float) -> dict:
    pred = s > thr
    tp = int((pred & (y == 1)).sum())
    fp = int((pred & (y == 0)).sum())
    fn = int((~pred & (y == 1)).sum())
    tn = int((~pred & (y == 0)).sum())
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"precision": prec, "recall": rec, "f1": f1,
            "fpr": fp / (fp + tn) if fp + tn else 0.0,
            "alert_rate": float(pred.mean()), "threshold": thr}


def per_label(labels: np.ndarray, s: np.ndarray, thrs: dict[str, float]) -> dict:
    """Per attack type: recall at the threshold, and ROC-AUC of that type vs
    benign. ROC-AUC is used here (not PR-AUC) because it does not depend on
    how rare the type is, so an 11-flow Heartbleed and a 100k-flow DoS Hulk
    are comparable on one axis."""
    out = {}
    benign = labels == "BENIGN"
    sb = s[benign]
    for lab in np.unique(labels):
        if lab == "BENIGN":
            continue
        m = labels == lab
        y = np.r_[np.zeros(benign.sum()), np.ones(m.sum())]
        out[lab] = {"n": int(m.sum()),
                    "roc_auc": float(roc_auc_score(y, np.r_[sb, s[m]])),
                    "median_score": float(np.median(s[m])),
                    **{f"recall_{r}": float((s[m] > t).mean()) for r, t in thrs.items()}}
    return out
