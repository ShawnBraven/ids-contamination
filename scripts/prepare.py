"""Week 1-2: load, audit, clean, dedupe, and split both dataset versions.

Writes data/processed/<dataset>.parquet (features + label + split) and
results/audit_<dataset>.json. Run once; every experiment reads the parquet.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import pandas as pd
import yaml

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from idsbench.data import (feature_columns, load_corrected, load_cse2018, load_original, load_unsw,  # noqa: E402
                           to_model_frame)
from idsbench.split import time_block_split  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--datasets", nargs="*", help="subset of the config's datasets")
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))
    P = cfg["paths"]
    os.makedirs(P["processed"], exist_ok=True)
    os.makedirs(P["results"], exist_ok=True)

    sc = cfg["split"]
    c18 = cfg["cse2018"]
    loaders = {"original": (load_original, P["raw_original"]),
               "corrected": (load_corrected, P["raw_corrected"]),
               "unsw": (lambda r: load_unsw(r, keep_ttl=False), P["raw_unsw"]),
               "unsw_ttl": (lambda r: load_unsw(r, keep_ttl=True), P["raw_unsw"]),
               "cse2018": (lambda r: load_cse2018(r, sc["block_minutes"], c18["target_rows"], c18["sample_seed"]),
                           P["raw_cse2018"])}
    for name in args.datasets or cfg["datasets"]:
        fn, root = loaders[name]
        print(f"[{name}] loading {root}")
        raw, audit = fn(root)
        audit["labels_before_dedup"] = raw["label"].value_counts().to_dict()
        df, a2 = to_model_frame(raw)
        audit.update(a2)
        del raw

        df["split"], df["block"] = time_block_split(df, sc["block_minutes"], sc["test_fraction"], sc["seed"])

        # Leakage checks, asserted rather than hoped for.
        both = df.groupby("block")["split"].nunique()
        assert (both == 1).all(), "a time block landed on both sides"
        fc = feature_columns(df)
        h = pd.util.hash_pandas_object(df[fc], index=False)
        cross = len(set(h[df.split == "dev"]) & set(h[df.split == "test"]))
        assert cross == 0, f"{cross} identical feature vectors in dev and test"
        audit["leakage_checks"] = {"blocks_on_both_sides": 0, "cross_split_exact_duplicates": cross}

        tab = pd.crosstab(df["label"], df["split"])
        audit["split_counts"] = tab.to_dict(orient="index")
        audit["n_blocks"] = {s: int(df.loc[df.split == s, "block"].nunique()) for s in ("dev", "test")}
        missing = tab.index[(tab.get("dev", 0) == 0) | (tab.get("test", 0) == 0)].tolist()
        audit["labels_missing_from_a_side"] = missing
        print(tab)
        if missing:
            print(f"[{name}] WARNING labels missing from a side: {missing}")

        df.to_parquet(os.path.join(P["processed"], f"{name}.parquet"), index=False)
        with open(os.path.join(P["results"], f"audit_{name}.json"), "w") as f:
            json.dump(audit, f, indent=2, default=str)
        print(f"[{name}] {len(df):,} rows, {len(fc)} features -> parquet")


if __name__ == "__main__":
    main()
