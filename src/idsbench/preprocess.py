"""Feature transform fitted on a training set only, never on test.

Flow features span ~10 orders of magnitude (bytes/s up to 1e9, flags 0/1), so
a signed log compresses them before standardisation. Without it, distance
(LOF) and reconstruction (AE) are decided by two or three rate features.
"""
from __future__ import annotations

import numpy as np


class FlowTransform:
    def __init__(self, clip_sigma: float = 20.0):
        self.clip_sigma = clip_sigma

    @staticmethod
    def _slog(x: np.ndarray) -> np.ndarray:
        return np.sign(x) * np.log1p(np.abs(x))

    def fit(self, X: np.ndarray) -> "FlowTransform":
        Z = self._slog(X)
        self.median_ = np.nanmedian(Z, axis=0)
        Z = np.where(np.isnan(Z), self.median_, Z)
        self.mean_ = Z.mean(axis=0)
        std = Z.std(axis=0)
        # Constant in THIS training set: keep the column but neutralise it, so
        # every condition shares one feature layout and no test value of a
        # dead feature can produce a division blow-up.
        self.keep_ = std > 1e-12
        self.std_ = np.where(self.keep_, std, 1.0)
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        Z = self._slog(X)
        Z = np.where(np.isnan(Z), self.median_, Z)
        Z = (Z - self.mean_) / self.std_
        Z[:, ~self.keep_] = 0.0
        return np.clip(Z, -self.clip_sigma, self.clip_sigma).astype(np.float32)
