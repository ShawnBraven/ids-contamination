"""Build the 0/1/5/10% training sets from the dev split.

Nested by design: for one seed, every level starts from the SAME benign
sample and replaces a slice of it with attacks. Contamination is then the only
thing that differs between levels, which is the whole point of the study.
Attacks are drawn in their natural dev-split proportions (decision recorded in
the README): the realistic case is hidden traffic, not a curated mix.
"""
from __future__ import annotations

import numpy as np


def build_training_indices(dev_benign_idx: np.ndarray, dev_attack_idx: np.ndarray,
                           n_train: int, levels: list[float], seed: int) -> dict[float, np.ndarray]:
    rng = np.random.default_rng(seed)
    benign = rng.choice(dev_benign_idx, size=n_train, replace=False)
    max_attacks = int(round(max(levels) * n_train))
    attacks = rng.choice(dev_attack_idx, size=max_attacks, replace=False)
    # Positions in the benign sample that get overwritten, in a fixed order so
    # the 1% attacks are a subset of the 5% attacks, which are a subset of 10%.
    slots = rng.permutation(n_train)
    out = {}
    for c in levels:
        k = int(round(c * n_train))
        idx = benign.copy()
        idx[slots[:k]] = attacks[:k]
        out[c] = rng.permutation(idx)
    return out
