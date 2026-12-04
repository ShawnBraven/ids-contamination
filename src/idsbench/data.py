"""Load the two CIC-IDS2017 versions into one schema: features + ts + label.

Each loader returns the raw-but-parsed frame plus an audit dict, so every row
that disappears is accounted for in reports/data_audit.md.
"""
from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd

# Columns that identify a flow rather than describe it. IPs and ports are
# leakage-prone in a lab capture: every FTP-Patator flow hits port 21 on one
# victim, so a model keyed on them learns the testbed, not the attack.
ID_COLUMNS = {
    "Flow ID", "Source IP", "Src IP", "Source Port", "Src Port",
    "Destination IP", "Dst IP", "Destination Port", "Dst Port", "Timestamp",
}

FAMILY = {
    "BENIGN": "Benign",
    "DoS Hulk": "DoS", "DoS GoldenEye": "DoS", "DoS slowloris": "DoS",
    "DoS Slowhttptest": "DoS", "Heartbleed": "Heartbleed",
    "DDoS": "DDoS", "PortScan": "PortScan",
    "FTP-Patator": "Brute Force", "SSH-Patator": "Brute Force",
    "Web Attack - Brute Force": "Web Attack", "Web Attack - XSS": "Web Attack",
    "Web Attack - Sql Injection": "Web Attack",
    "Bot": "Bot", "Infiltration": "Infiltration",
}


def _normalise_label(s: pd.Series) -> pd.Series:
    # The original files encode the en dash as cp1252 0x96; read as latin-1 it
    # arrives as U+0096. Map every dash variant to '-' so labels match FAMILY.
    s = s.astype(str).str.strip()
    s = s.str.replace("\x96", "-", regex=False).str.replace("–", "-", regex=False)
    s = s.str.replace(r"\s+", " ", regex=True)
    return s


def _parse_original_ts(ts: pd.Series) -> pd.Series:
    """Original timestamps are local time in two formats and a 12-hour clock
    WITHOUT an AM/PM marker. Capture ran 08:00-17:30, so any hour below 8 is
    afternoon and gets +12h. Verified against the published attack schedule:
    DDoS is documented at 15:56-16:16 and appears here as 3:56-4:16."""
    ts = ts.astype(str).str.strip()
    a = pd.to_datetime(ts, format="%d/%m/%Y %H:%M:%S", errors="coerce")
    b = pd.to_datetime(ts, format="%d/%m/%Y %H:%M", errors="coerce")
    t = a.fillna(b)
    pm = t.dt.hour < 8
    return t + pd.to_timedelta(np.where(pm, 12, 0), unit="h")


def load_original(root: str) -> tuple[pd.DataFrame, dict]:
    frames = []
    for f in sorted(glob.glob(os.path.join(root, "*", "*.csv"))):
        d = pd.read_csv(f, encoding="latin-1", low_memory=False, skipinitialspace=True)
        d.columns = d.columns.str.strip()
        d["source_file"] = os.path.basename(f)
        frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    audit = {"rows_read": len(df)}

    blank = df["Label"].isna()
    audit["blank_rows_dropped"] = int(blank.sum())
    df = df.loc[~blank].copy()

    # Byte-identical duplicate of 'Fwd Header Length' (a CICFlowMeter bug).
    if "Fwd Header Length.1" in df:
        same = (df["Fwd Header Length.1"] == df["Fwd Header Length"]).mean()
        audit["fwd_header_length_dup_identical_frac"] = float(same)
        df = df.drop(columns=["Fwd Header Length.1"])

    df["label"] = _normalise_label(df.pop("Label"))
    df["ts"] = _parse_original_ts(df["Timestamp"])
    audit["unparsed_timestamps"] = int(df["ts"].isna().sum())
    df = df.loc[df["ts"].notna()]
    return df, audit


def load_corrected(root: str) -> tuple[pd.DataFrame, dict]:
    frames = []
    for f in sorted(glob.glob(os.path.join(root, "*.csv"))):
        d = pd.read_csv(f, low_memory=False)
        d.columns = d.columns.str.strip()
        d["source_file"] = os.path.basename(f)
        frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    audit = {"rows_read": len(df)}

    df["label"] = _normalise_label(df.pop("Label"))
    # "X - Attempted": attack flows that carried no payload (Engelen et al.).
    # Neither clean benign nor an effective attack, so both labels would be
    # noise; excluded by decision, counted here so the exclusion is visible.
    attempted = df["label"].str.endswith("- Attempted")
    audit["attempted_dropped"] = int(attempted.sum())
    audit["attempted_by_label"] = df.loc[attempted, "label"].value_counts().to_dict()
    df = df.loc[~attempted].copy()

    # Corrected timestamps carry an explicit AM/PM but sit 5h after the
    # original's local clock. The offset was measured, not assumed: Heartbleed,
    # DDoS, Infiltration and SQLi start times all align at exactly -5h. Shifting
    # only aligns the two versions for reporting; the split is offset-invariant.
    df["ts"] = pd.to_datetime(df["Timestamp"], format="%d/%m/%Y %I:%M:%S %p", errors="coerce")
    df["ts"] = df["ts"] - pd.Timedelta(hours=5)
    audit["unparsed_timestamps"] = int(df["ts"].isna().sum())
    df = df.loc[df["ts"].notna()]
    return df, audit


UNSW_FAMILY = {"Generic": "Generic", "Exploits": "Exploits", "Fuzzers": "Fuzzers", "DoS": "DoS",
               "Reconnaissance": "Reconnaissance", "Analysis": "Analysis", "Backdoor": "Backdoor",
               "Shellcode": "Shellcode", "Worms": "Worms"}
FAMILY.update(UNSW_FAMILY)
# Improved CSE-CIC-IDS2018 names (Engelen et al., CNS 2022). Its FTP brute
# force and SlowHTTPTest never succeeded, so they exist only as "Attempted".
FAMILY.update({"DDoS-HOIC": "DDoS", "DDoS-LOIC-HTTP": "DDoS", "DDoS-LOIC-UDP": "DDoS",
               "Botnet Ares": "Bot", "SSH-BruteForce": "Brute Force", "DoS Slowloris": "DoS",
               "Web Attack - SQL": "Web Attack", "Infiltration - NMAP Portscan": "Infiltration",
               "Infiltration - Communication Victim Attacker": "Infiltration",
               "Infiltration - Dropbox Download": "Infiltration"})
# TTL identifies the sending machine, not the behaviour: in UNSW-NB15 sttl
# alone scores ROC-AUC 0.991 and a 3-rule tree on these three hits 98.6%
# accuracy (sttl=31 is 0% attack over 1.94M flows, sttl=254 is 90% attack).
UNSW_TTL = ["sttl", "dttl", "ct_state_ttl"]


def load_unsw(root: str, keep_ttl: bool) -> tuple[pd.DataFrame, dict]:
    """UNSW-NB15 (Moustafa & Slay, 2015): four header-less CSVs, names in
    NUSW-NB15_features.csv. Categorical columns become one-hot so every model
    sees the same numeric layout as the CIC datasets."""
    names = (pd.read_csv(os.path.join(root, "NUSW-NB15_features.csv"), encoding="latin-1")["Name"]
             .str.strip().str.replace(" ", "").tolist())
    files = sorted(glob.glob(os.path.join(root, "UNSW-NB15_[1-4].csv")))
    df = pd.concat([pd.read_csv(f, header=None, names=names, encoding="latin-1", low_memory=False)
                    .assign(source_file=os.path.basename(f)) for f in files], ignore_index=True)
    audit = {"rows_read": len(df), "ttl_kept": keep_ttl}

    cat = df["attack_cat"].fillna("").astype(str).str.strip()
    # "Backdoor" and "Backdoors" are one category spelt two ways in the release.
    cat = cat.replace({"Backdoors": "Backdoor", "": "BENIGN"})
    lab = pd.to_numeric(df["Label"], errors="coerce").fillna(0).astype(int)
    audit["label_category_disagreements"] = int(((cat == "BENIGN") != (lab == 0)).sum())
    df["label"] = cat
    df["ts"] = pd.to_datetime(pd.to_numeric(df["Stime"], errors="coerce"), unit="s")

    proto = df["proto"].astype(str).str.strip().str.lower()
    df["Protocol"] = proto.map({"tcp": 6, "udp": 17}).fillna(0)
    for col, top in (("state", 6), ("service", 8)):
        v = df[col].astype(str).str.strip()
        for k in v.value_counts().index[:top]:
            df[f"{col}_{k}"] = (v == k).astype("float64")
    # stcpb/dtcpb are random TCP initial sequence numbers: noise by design.
    drop = ["srcip", "sport", "dstip", "dsport", "Stime", "Ltime", "attack_cat", "Label",
            "proto", "state", "service", "stcpb", "dtcpb"] + ([] if keep_ttl else UNSW_TTL)
    df = df.drop(columns=drop)
    audit["unparsed_timestamps"] = int(df["ts"].isna().sum())
    return df.loc[df["ts"].notna()], audit


def load_cse2018(zip_path: str, block_minutes: int, target_rows: int, seed: int) -> tuple[pd.DataFrame, dict]:
    """Improved CSE-CIC-IDS2018 (Engelen et al., CNS 2022): 36 GB of CSV,
    ~65M flows, more than RAM. Read straight from the zip in two passes and
    keep a stratified sample of WHOLE time blocks (decision: ~2M flows, full
    data deferred to future work). Sampling whole blocks, never single rows,
    keeps the leakage argument of the split intact: a block that survives
    keeps every one of its flows."""
    import zipfile

    zf = zipfile.ZipFile(zip_path)
    names = sorted(n for n in zf.namelist() if n.endswith(".csv"))
    audit = {"files": names}

    def chunks(usecols=None):
        for n in names:
            yield from pd.read_csv(zf.open(n), usecols=usecols, chunksize=2_000_000, low_memory=False)

    # Pass 1: flows per (block, label), effective flows only. Cached next to
    # the zip: it costs a full parse of 36 GB and nothing about it changes.
    cache = zip_path + f".blocks{block_minutes}.parquet"
    if os.path.exists(cache):
        per = pd.read_parquet(cache).set_index(["block", "label"])["n"]
    else:
        counts = []
        for c in chunks(["Timestamp", "Label", "Attempted Category"]):
            c = c[c["Attempted Category"] == -1]
            blk = pd.to_datetime(c["Timestamp"], errors="coerce").dt.floor(f"{block_minutes}min")
            counts.append(pd.DataFrame({"block": blk, "label": _normalise_label(c["Label"])})
                          .groupby(["block", "label"]).size())
        per = pd.concat(counts).groupby(level=[0, 1]).sum().rename("n")
        per.reset_index().to_parquet(cache, index=False)
    # Fail before the expensive second pass, not after it.
    unknown = sorted(set(per.index.get_level_values(1)) - set(FAMILY))
    if unknown:
        raise ValueError(f"CSE-CIC-IDS2018 labels without a family: {unknown}")
    total = int(per.sum())
    audit["effective_rows_full"] = total
    audit["labels_full"] = per.groupby(level=1).sum().sort_values(ascending=False).to_dict()

    # Stratify blocks by their rarest label, as the split does, and keep the
    # same fraction of each stratum, but never fewer than 4 blocks of a
    # stratum (or all of it) so rare attack types survive the sampling.
    freq = per.groupby(level=1).sum()
    rank = {lab: i for i, lab in enumerate(freq.sort_values().index)}
    blocks = per.reset_index().assign(r=lambda d: d["label"].map(rank))
    stratum = blocks.groupby("block")["r"].min()
    size = per.groupby(level=0).sum()
    frac = min(1.0, target_rows / total)
    rng = np.random.default_rng(seed)
    keep = []
    for _, members in stratum.groupby(stratum):
        ids = members.index.to_numpy().copy()  # datetime index views are read-only
        rng.shuffle(ids)
        keep.extend(ids[:min(len(ids), max(4, int(round(len(ids) * frac))))])
    keep = set(keep)
    audit["blocks_total"] = int(len(stratum))
    audit["blocks_kept"] = int(len(keep))
    audit["rows_in_kept_blocks"] = int(size[list(keep)].sum())

    # Pass 2: every column, kept blocks only. Also cached: it is the other
    # full parse of 36 GB, and a failure downstream must not repeat it.
    cache2 = zip_path + f".sample{block_minutes}_{target_rows}_{seed}.parquet"
    if os.path.exists(cache2):
        df = pd.read_parquet(cache2)
        attempted = int(df.attrs.get("attempted", -1))
    else:
        parts, attempted = [], 0
        for c in chunks():
            att = c["Attempted Category"] != -1
            attempted += int(att.sum())
            c = c.loc[~att]
            blk = pd.to_datetime(c["Timestamp"], errors="coerce").dt.floor(f"{block_minutes}min")
            parts.append(c.loc[blk.isin(keep).values])
        df = pd.concat(parts, ignore_index=True)
        df.columns = df.columns.str.strip()
        df.attrs["attempted"] = attempted
        df.to_parquet(cache2, index=False)
    audit["attempted_dropped_full"] = attempted
    audit["rows_read"] = len(df)
    df["label"] = _normalise_label(df.pop("Label"))
    df["ts"] = pd.to_datetime(df["Timestamp"], errors="coerce")
    audit["unparsed_timestamps"] = int(df["ts"].isna().sum())
    df = df.loc[df["ts"].notna()].drop(columns=["id", "Attempted Category"])
    return df, audit


def to_model_frame(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Drop identifiers, one-hot protocol, coerce to float, and remove exact
    duplicate flows. Dedup runs BEFORE the split: an identical feature vector
    on both sides of the split is the leakage the proposal promises to avoid."""
    audit = {}
    unknown = sorted(set(df["label"]) - set(FAMILY))
    if unknown:
        raise ValueError(f"labels without a family: {unknown}")

    proto = pd.to_numeric(df["Protocol"], errors="coerce")
    feats = df.drop(columns=[c for c in df.columns if c in ID_COLUMNS]
                    + ["Protocol", "label", "ts"] + (["source_file"] if "source_file" in df else []))
    feats = feats.apply(pd.to_numeric, errors="coerce").astype("float64")
    feats.insert(0, "proto_tcp", (proto == 6).astype("float64").values)
    feats.insert(1, "proto_udp", (proto == 17).astype("float64").values)

    vals = feats.to_numpy()
    audit["inf_values"] = int(np.isinf(vals).sum())
    audit["nan_values"] = int(np.isnan(vals).sum())
    audit["rows_with_inf_or_nan"] = int((~np.isfinite(vals)).any(axis=1).sum())
    feats = feats.replace([np.inf, -np.inf], np.nan)

    out = feats.copy()
    out["label"] = df["label"].values
    out["family"] = out["label"].map(FAMILY)
    out["ts"] = df["ts"].values
    out["day"] = pd.to_datetime(out["ts"]).dt.day_name()

    fcols = list(feats.columns)
    key = pd.util.hash_pandas_object(out[fcols], index=False)
    # Identical features with DIFFERENT labels are unresolvable ground truth;
    # drop every copy rather than pick a winner.
    lab_per_key = out.groupby(key.values)["label"].nunique()
    conflicted = key.map(lab_per_key) > 1
    audit["label_conflict_rows_dropped"] = int(conflicted.sum())
    out, key = out.loc[~conflicted.values], key[~conflicted.values]
    dup = key.duplicated(keep="first").values
    audit["exact_duplicate_rows_dropped"] = int(dup.sum())
    audit["exact_duplicates_by_label"] = out.loc[dup, "label"].value_counts().to_dict()
    out = out.loc[~dup].reset_index(drop=True)
    audit["rows_final"] = len(out)
    audit["n_features"] = len(fcols)
    return out, audit


def feature_columns(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c not in {"label", "family", "ts", "day", "block", "split"}]
