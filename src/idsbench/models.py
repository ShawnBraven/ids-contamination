"""The detectors behind one interface: fit(X), score(X).

score() is ALIGNED: higher always means more anomalous. sklearn's
score_samples is higher for MORE normal points (IF, LOF), so those are
negated; AE reconstruction error already points the right way.
"""
from __future__ import annotations

import numpy as np
import torch
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.svm import OneClassSVM
from torch import nn


class IFDetector:
    name = "Isolation Forest"

    def __init__(self, n_estimators: int, max_samples: int, seed: int):
        self.m = IsolationForest(n_estimators=n_estimators, max_samples=max_samples,
                                 random_state=seed, n_jobs=-1)

    def fit(self, X):
        self.m.fit(X)
        return self

    def score(self, X):
        return -self.m.score_samples(X)


class LOFDetector:
    name = "LOF"

    def __init__(self, n_neighbors: int, fit_subsample: int, seed: int):
        self.n_neighbors, self.fit_subsample, self.seed = n_neighbors, fit_subsample, seed
        # brute force: in ~80 dims tree indexes degrade to brute anyway, and
        # brute uses BLAS across all cores.
        self.m = LocalOutlierFactor(n_neighbors=n_neighbors, novelty=True,
                                    algorithm="brute", n_jobs=-1)

    def fit(self, X):
        rng = np.random.default_rng(self.seed)
        n = min(self.fit_subsample, len(X))
        # Kept so callers can count which training rows LOF actually saw: the
        # masking analysis needs per-type counts in THIS sample, not the full set.
        self.fit_idx_ = rng.choice(len(X), size=n, replace=False)
        Xs = X[self.fit_idx_]
        # LOF has no notion of ties; duplicated points give zero k-distance
        # and infinite density. Tiny jitter-free fix: dedupe the subsample.
        Xs = np.unique(Xs, axis=0)
        self.m.fit(Xs)
        return self

    def score(self, X, chunk: int = 100_000):
        return np.concatenate([-self.m.score_samples(X[i:i + chunk]) for i in range(0, len(X), chunk)])


class _AE(nn.Module):
    def __init__(self, d: int, hidden: list[int]):
        super().__init__()
        enc, prev = [], d
        for h in hidden:
            enc += [nn.Linear(prev, h), nn.ReLU()]
            prev = h
        dec = []
        for h in list(reversed(hidden[:-1])):
            dec += [nn.Linear(prev, h), nn.ReLU()]
            prev = h
        dec += [nn.Linear(prev, d)]
        self.net = nn.Sequential(*enc, *dec)

    def forward(self, x):
        return self.net(x)


class AEDetector:
    name = "Autoencoder"

    def __init__(self, hidden, lr, batch_size, max_epochs, patience, val_fraction, seed, early_stop=True):
        self.hidden, self.lr, self.bs = hidden, lr, batch_size
        self.max_epochs, self.patience, self.val_fraction, self.seed = max_epochs, patience, val_fraction, seed
        # early_stop=False trains exactly max_epochs and keeps the LAST weights:
        # the overfeeding test needs a model allowed to memorise its data.
        self.early_stop = early_stop
        self.dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    def fit(self, X):
        torch.manual_seed(self.seed)
        rng = np.random.default_rng(self.seed)
        perm = rng.permutation(len(X))
        n_val = int(len(X) * self.val_fraction)
        # Early stopping on an UNLABELED slice of the (possibly contaminated)
        # training set: the only validation an unsupervised user really has.
        Xv = torch.from_numpy(X[perm[:n_val]]).to(self.dev)
        Xt = torch.from_numpy(X[perm[n_val:]]).to(self.dev)
        self.model = _AE(X.shape[1], self.hidden).to(self.dev)
        opt = torch.optim.Adam(self.model.parameters(), lr=self.lr)
        best, best_state, bad = np.inf, None, 0
        g = torch.Generator(device=self.dev).manual_seed(self.seed)
        self.epochs_run = 0
        for _ in range(self.max_epochs):
            self.model.train()
            order = torch.randperm(len(Xt), device=self.dev, generator=g)
            for i in range(0, len(Xt), self.bs):
                xb = Xt[order[i:i + self.bs]]
                loss = ((self.model(xb) - xb) ** 2).mean()
                opt.zero_grad()
                loss.backward()
                opt.step()
            self.epochs_run += 1
            if not self.early_stop:
                continue
            v = float(self._err(Xv).mean())
            if v < best - 1e-6:
                best, bad = v, 0
                best_state = {k: t.detach().clone() for k, t in self.model.state_dict().items()}
            else:
                bad += 1
                if bad >= self.patience:
                    break
        if self.early_stop:
            self.model.load_state_dict(best_state)
        return self

    @torch.no_grad()
    def _err(self, Xd, chunk: int = 65536):
        self.model.eval()
        return torch.cat([((self.model(Xd[i:i + chunk]) - Xd[i:i + chunk]) ** 2).mean(dim=1)
                          for i in range(0, len(Xd), chunk)])

    def score(self, X):
        return self._err(torch.from_numpy(X).to(self.dev)).cpu().numpy().astype(np.float64)


class KMeansDetector:
    """Clustering as a detector: distance to the nearest of k centroids.
    k is fixed in advance; with no labels there is nothing to tune it on."""
    name = "k-means"

    def __init__(self, n_clusters: int, n_init: int, seed: int):
        self.m = KMeans(n_clusters=n_clusters, n_init=n_init, random_state=seed)

    def fit(self, X):
        self.m.fit(X)
        return self

    def score(self, X, chunk: int = 200_000):
        return np.concatenate([self.m.transform(X[i:i + chunk]).min(axis=1) for i in range(0, len(X), chunk)])


class OCSVMDetector:
    """RBF One-Class SVM. Kernel fitting is O(n^2) in memory and time, so like
    LOF it is fitted on a uniform subsample of the training set."""
    name = "One-Class SVM"

    def __init__(self, nu: float, gamma: str, fit_subsample: int, seed: int, gamma_mult: float | None = None):
        self.fit_subsample, self.seed = fit_subsample, seed
        # gamma_mult scales sklearn's "scale" value. It is computed on the SAME
        # subsample sklearn would use, so mult = 1 is exactly the default.
        self.gamma_mult = gamma_mult
        self.m = OneClassSVM(kernel="rbf", nu=nu, gamma=gamma, cache_size=2000)

    def fit(self, X):
        rng = np.random.default_rng(self.seed)
        self.fit_idx_ = rng.choice(len(X), size=min(self.fit_subsample, len(X)), replace=False)
        Xs = X[self.fit_idx_]
        if self.gamma_mult is not None:
            self.m.set_params(gamma=self.gamma_mult / (Xs.shape[1] * Xs.var()))
        self.m.fit(Xs)
        return self

    def score(self, X, chunk: int = 50_000):
        # libsvm scores on one core and dominated the whole grid's runtime;
        # chunks are independent, so spread them over processes. Same values.
        from joblib import Parallel, delayed
        parts = Parallel(n_jobs=8)(delayed(self.m.decision_function)(X[i:i + chunk])
                                   for i in range(0, len(X), chunk))
        return -np.concatenate(parts)


class ECODDetector:
    """ECOD (Li et al., TKDE 2022): per feature, -log of the rarer empirical
    tail probability, summed over features. This is PyOD's aggregation (the
    per-feature max subsumes its skewness term), checked to match PyOD to
    1e-14 on training data. Written here rather than taken from PyOD because
    PyOD re-estimates the CDFs on training AND scored data together, so test
    flows would shape their own scores; these CDFs come from training only.
    Tail counts are add-one smoothed so a value outside the training range
    gets a large finite score instead of log(0)."""
    name = "ECOD"

    def __init__(self, seed: int):
        self.seed = seed  # deterministic; kept for the common interface

    def fit(self, X):
        self.sorted_ = np.sort(X, axis=0)
        self.n_ = len(X)
        return self

    def score(self, X, chunk: int = 200_000):
        out = []
        for i in range(0, len(X), chunk):
            Xc = X[i:i + chunk]
            le = np.empty(Xc.shape, dtype=np.float64)
            ge = np.empty(Xc.shape, dtype=np.float64)
            for j in range(Xc.shape[1]):
                col = self.sorted_[:, j]
                le[:, j] = np.searchsorted(col, Xc[:, j], side="right")
                ge[:, j] = self.n_ - np.searchsorted(col, Xc[:, j], side="left")
            ol = -np.log((le + 1) / (self.n_ + 1))
            orr = -np.log((ge + 1) / (self.n_ + 1))
            out.append(np.maximum(ol, orr).sum(1))
        return np.concatenate(out)


class HBOSDetector:
    """Histogram-based outlier score (Goldstein & Dengel, 2012), via PyOD.
    Features are scored independently, so it is fast and parameter-light."""
    name = "HBOS"

    def __init__(self, n_bins: int, seed: int):
        from pyod.models.hbos import HBOS
        self.m = HBOS(n_bins=n_bins)

    def fit(self, X):
        self.m.fit(X)
        return self

    def score(self, X):
        return self.m.decision_function(X)


def make(name: str, cfg: dict, seed: int):
    cls = {"isolation_forest": IFDetector, "lof": LOFDetector, "autoencoder": AEDetector,
           "kmeans": KMeansDetector, "ocsvm": OCSVMDetector, "ecod": ECODDetector, "hbos": HBOSDetector}
    if name not in cls:
        raise ValueError(name)
    return cls[name](seed=seed, **cfg)
