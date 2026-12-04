"""Leakage-aware dev/test split by contiguous time blocks.

A random row split puts flows from the same session, often near-identical,
on both sides and inflates every metric. Whole blocks go to one side instead.
Blocks are stratified by the rarest label they contain so every attack type
(Heartbleed has 11 flows) still appears in both dev and test.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def assign_blocks(df: pd.DataFrame, minutes: int) -> pd.Series:
    t = pd.to_datetime(df["ts"]).dt.floor(f"{minutes}min")
    return t.dt.strftime("%Y-%m-%d %H:%M")


def time_block_split(df: pd.DataFrame, minutes: int, test_fraction: float, seed: int) -> pd.Series:
    blocks = assign_blocks(df, minutes)
    label_freq = df["label"].value_counts()
    # rank: lower = rarer. A block's stratum is its rarest label.
    rank = {lab: i for i, lab in enumerate(label_freq.sort_values().index)}
    per_block = (pd.DataFrame({"block": blocks, "r": df["label"].map(rank)})
                 .groupby("block")["r"].min())
    inv = {i: lab for lab, i in rank.items()}
    stratum = per_block.map(inv)

    rng = np.random.default_rng(seed)
    test_blocks = set()
    for _, members in stratum.groupby(stratum):
        ids = members.index.to_numpy()
        rng.shuffle(ids)
        n_test = int(round(len(ids) * test_fraction))
        if len(ids) >= 2:
            n_test = min(max(n_test, 1), len(ids) - 1)
        else:
            # A type confined to one block (SQL injection: 3 minutes) cannot
            # be on both sides. In dev it would be a speck of contamination;
            # in test it is at least evaluated. Test wins.
            n_test = 1
        test_blocks.update(ids[:n_test])
    return pd.Series(np.where(blocks.isin(test_blocks), "test", "dev"), index=df.index), blocks
