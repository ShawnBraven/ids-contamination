"""Invariants the study's validity rests on. Run: python -m pytest tests -q

Fast (synthetic data, no dataset, CPU only).
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from idsbench import metrics, thresholds  # noqa: E402
from idsbench.contamination import build_training_indices  # noqa: E402
from idsbench.data import _parse_original_ts  # noqa: E402
from idsbench.models import (AEDetector, ECODDetector, HBOSDetector, IFDetector,  # noqa: E402
                             KMeansDetector, LOFDetector, OCSVMDetector)
from idsbench.preprocess import FlowTransform  # noqa: E402
from idsbench.split import time_block_split  # noqa: E402


def _blobs(seed=0):
    rng = np.random.default_rng(seed)
    normal = rng.normal(0, 1, (3000, 8)).astype(np.float32)
    outliers = rng.normal(6, 1, (60, 8)).astype(np.float32)
    return normal, outliers


def test_scores_aligned_higher_is_more_anomalous():
    # sklearn's score_samples points the other way; each wrapper must flip it.
    normal, outliers = _blobs()
    for det in (IFDetector(100, 256, seed=0), LOFDetector(20, 2000, seed=0),
                AEDetector([8, 4], 1e-2, 256, 30, 3, 0.1, seed=0), KMeansDetector(20, 3, seed=0),
                OCSVMDetector(0.1, "scale", 2000, seed=0), ECODDetector(seed=0), HBOSDetector(10, seed=0)):
        det.fit(normal)
        assert det.score(outliers).mean() > det.score(normal).mean(), det.name


def test_contamination_levels_exact_and_nested():
    benign, attack = np.arange(0, 10_000), np.arange(10_000, 12_000)
    sets = build_training_indices(benign, attack, 1000, [0.0, 0.01, 0.05, 0.10], seed=3)
    att = {c: set(ix[ix >= 10_000]) for c, ix in sets.items()}
    assert [len(att[c]) for c in (0.0, 0.01, 0.05, 0.10)] == [0, 10, 50, 100]
    assert att[0.01] <= att[0.05] <= att[0.10]
    ben = {c: set(ix[ix < 10_000]) for c, ix in sets.items()}
    assert ben[0.10] <= ben[0.05] <= ben[0.01] <= ben[0.0]  # same benign base, sliced
    assert all(len(ix) == 1000 for ix in sets.values())


def test_appended_levels_leave_original_sets_unchanged():
    # The finer grid was added after the first round of runs. Appending its
    # levels must reproduce the 0/1/5/10% sets exactly, or the old runs and
    # the new ones would not share training data.
    benign, attack = np.arange(0, 10_000), np.arange(10_000, 12_000)
    old = build_training_indices(benign, attack, 1000, [0.0, 0.01, 0.05, 0.10], seed=3)
    new = build_training_indices(benign, attack, 1000, [0.0, 0.01, 0.05, 0.10, 0.001, 0.0025, 0.005, 0.02], seed=3)
    assert all(np.array_equal(old[c], new[c]) for c in old)
    att = {c: set(ix[ix >= 10_000]) for c, ix in new.items()}
    assert att[0.001] <= att[0.0025] <= att[0.005] <= att[0.01] <= att[0.02] <= att[0.05]


def test_time_block_split_keeps_blocks_whole_and_every_type_both_sides():
    ts = pd.date_range("2017-07-05 09:00", periods=6000, freq="3s")
    lab = np.array(["BENIGN"] * 6000, dtype=object)
    lab[100:400], lab[3000:3300] = "DoS", "DoS"
    lab[5000:5004] = "Rare"  # confined to one block -> must go to test
    df = pd.DataFrame({"ts": ts, "label": lab})
    split, blocks = time_block_split(df, 5, 0.3, seed=0)
    assert (pd.DataFrame({"b": blocks, "s": split}).groupby("b")["s"].nunique() == 1).all()
    assert set(split[df.label == "DoS"]) == {"dev", "test"}
    assert set(split[df.label == "Rare"]) == {"test"}


def test_original_timestamps_afternoon_fix():
    t = _parse_original_ts(pd.Series(["7/7/2017 3:56", "03/07/2017 08:55:58", "6/7/2017 12:59"]))
    assert [x.hour for x in t] == [15, 8, 12]


def test_transform_fitted_on_train_only_and_survives_dead_feature():
    X = np.c_[np.random.default_rng(0).lognormal(5, 2, 500), np.ones(500)]
    ft = FlowTransform(clip_sigma=20).fit(X)
    Z = ft.transform(np.array([[1e12, 1e9]]))
    assert np.isfinite(Z).all() and Z[0, 1] == 0.0 and abs(Z[0, 0]) <= 20


def test_thresholds_and_metrics():
    s = np.r_[np.zeros(99), 10.0]
    assert thresholds.percentile_threshold(s, 99) < 10
    assert thresholds.mad_threshold(np.array([1, 1, 1, 1, 5.0]), 3) == 1.0
    y = np.r_[np.zeros(90), np.ones(10)]
    sc = np.r_[np.zeros(90), np.ones(10)]
    assert metrics.threshold_free(y, sc, 0.01)["pr_auc"] == 1.0
    assert metrics.at_threshold(y, sc, 0.5)["f1"] == 1.0
