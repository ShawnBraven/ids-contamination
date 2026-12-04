"""Label-free alert thresholds, computed from calibration scores only.

The calibration slice is part of the training set and therefore carries the
same contamination. That is deliberate: a real deployment cannot calibrate on
clean data it does not have.
"""
from __future__ import annotations

import numpy as np


def percentile_threshold(cal_scores: np.ndarray, p: float) -> float:
    return float(np.percentile(cal_scores, p))


def mad_threshold(cal_scores: np.ndarray, k: float) -> float:
    med = np.median(cal_scores)
    # 1.4826 makes MAD a consistent estimator of sigma under normality, so k
    # reads as "k standard deviations" the way people expect.
    mad = 1.4826 * np.median(np.abs(cal_scores - med))
    return float(med + k * mad)
