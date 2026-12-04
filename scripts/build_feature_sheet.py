"""Excel record of how each dataset was cleaned and which features the models
see. Reads the audit JSONs written by prepare.py and the processed parquet
schemas, so the sheet cannot drift from what the pipeline actually did.
Run: python scripts/build_feature_sheet.py
"""
import json
import os
import re

import pyarrow.compute as pc
import pyarrow.parquet as pq
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "results", "tables", "features_and_cleaning.xlsx")
DS = ["original", "corrected", "unsw", "unsw_ttl", "cse2018"]
NAME = {"original": "CIC-IDS2017 (original)", "corrected": "CIC-IDS2017 (corrected, Engelen 2021)",
        "unsw": "UNSW-NB15 (TTL removed, main)", "unsw_ttl": "UNSW-NB15 (TTL kept, check)",
        "cse2018": "CSE-CIC-IDS2018 (improved, Engelen 2022; 94-block sample)"}
BOOK = {"label", "family", "ts", "day", "split", "block"}

FONT = "Arial"
HEAD = PatternFill("solid", fgColor="003466")
BAND = PatternFill("solid", fgColor="F1F4F7")
THIN = Side(style="thin", color="D5DBE2")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

audit = {d: json.load(open(os.path.join(ROOT, "results", f"audit_{d}.json"))) for d in DS}


def parquet_for(d):
    return os.path.join(ROOT, "data", "processed", f"{d}.parquet")


def feature_stats(d):
    """Per feature: constant over the whole processed dataset, and missing
    count. Column-at-a-time so the 5.5M-row 2018 file never sits in RAM."""
    pf = pq.ParquetFile(parquet_for(d))
    out = {}
    for c in pf.schema_arrow.names:
        if c in BOOK:
            continue
        col = pf.read(columns=[c]).column(0)
        mm = pc.min_max(col).as_py()
        out[c] = {"constant": mm["min"] == mm["max"], "missing": col.null_count + int(pc.sum(pc.is_nan(col)).as_py() or 0)}
    return out


def style_header(ws, row, ncol):
    for j in range(1, ncol + 1):
        c = ws.cell(row=row, column=j)
        c.font = Font(name=FONT, bold=True, color="FFFFFF")
        c.fill = HEAD
        c.alignment = Alignment(wrap_text=True, vertical="center")
        c.border = BOX


def style_body(ws, r0, r1, ncol, wrap_cols=()):
    for i in range(r0, r1 + 1):
        for j in range(1, ncol + 1):
            c = ws.cell(row=i, column=j)
            c.font = Font(name=FONT, bold=c.font.bold if c.font else False)
            c.border = BOX
            c.alignment = Alignment(wrap_text=j in wrap_cols, vertical="top")
            if (i - r0) % 2 == 1:
                c.fill = BAND


def widths(ws, w):
    for j, x in enumerate(w, 1):
        ws.column_dimensions[get_column_letter(j)].width = x


def title(ws, text, sub=None):
    ws["A1"] = text
    ws["A1"].font = Font(name=FONT, bold=True, size=14, color="003466")
    if sub:
        ws["A2"] = sub
        ws["A2"].font = Font(name=FONT, italic=True, color="5B6675")


# ---------------------------------------------------------------- CIC features
def cic_describe(n):
    """Short meaning of a CICFlowMeter feature. Forward = from the host that
    opened the flow; backward = the reply direction."""
    d = n.lower()
    side = "forward" if d.startswith("fwd") or " fwd" in d else ("backward" if d.startswith("bwd") or " bwd" in d else "")
    stat = next((s for s in ["max", "min", "mean", "std", "variance", "total"] if d.endswith(" " + s)), "")
    stat_txt = {"max": "maximum", "min": "minimum", "mean": "mean", "std": "standard deviation",
                "variance": "variance", "total": "total"}.get(stat, "")
    fixed = {
        "proto_tcp": "1 if the flow is TCP (derived by us from the Protocol number)",
        "proto_udp": "1 if the flow is UDP (derived by us from the Protocol number)",
        "flow duration": "Length of the flow, microseconds",
        "flow bytes/s": "Bytes per second over the flow",
        "flow packets/s": "Packets per second over the flow",
        "fwd packets/s": "Forward packets per second",
        "bwd packets/s": "Backward packets per second",
        "down/up ratio": "Backward-to-forward packet ratio",
        "average packet size": "Mean packet size over the flow",
        "fwd header length": "Total header bytes in the forward direction",
        "bwd header length": "Total header bytes in the backward direction",
        "fwd init win bytes": "Initial TCP window size sent forward",
        "init_win_bytes_forward": "Initial TCP window size sent forward",
        "bwd init win bytes": "Initial TCP window size sent backward",
        "init_win_bytes_backward": "Initial TCP window size sent backward",
        "fwd act data pkts": "Forward packets carrying at least 1 byte of payload",
        "act_data_pkt_fwd": "Forward packets carrying at least 1 byte of payload",
        "fwd seg size min": "Smallest forward segment (header) size",
        "min_seg_size_forward": "Smallest forward segment (header) size",
        "icmp code": "ICMP code (added in the improved 2018 release)",
        "icmp type": "ICMP type (added in the improved 2018 release)",
        "total tcp flow time": "Total TCP flow time (added in the improved 2018 release)",
    }
    if d in fixed:
        return fixed[d]
    if d.startswith("total fwd") or d.startswith("total bwd"):
        return f"Number of packets, {side}"
    if d.startswith("total length of"):
        return f"Total payload bytes, {side}"
    if "packet length" in d and side:
        return f"Packet size {stat_txt}, {side}"
    if d.startswith("packet length") or d in ("min packet length", "max packet length"):
        s = stat_txt or ("minimum" if d.startswith("min") else "maximum")
        return f"Packet size {s}, both directions"
    if "iat" in d:
        where = side or "whole flow"
        return f"Inter-arrival time between packets ({where}), {stat_txt}"
    if d.endswith(" flags") and side:
        return f"Packets with the {d.split()[1].upper()} flag set, {side}"
    if d.endswith("flag count"):
        flag = d.split()[0].upper()
        note = " (spelled CWE in the original release, a CICFlowMeter typo)" if flag in ("CWE", "CWR") else ""
        return f"Packets with the TCP {flag} flag set{note}"
    if "segment size" in d:
        return f"Mean segment size, {side}"
    if "bulk" in d:
        what = "bytes" if "bytes" in d else ("packets" if "packet" in d else "rate")
        return f"Bulk-transfer {what} average, {side}"
    if d.startswith("subflow"):
        what = "bytes" if "bytes" in d else "packets"
        return f"Mean {what} per subflow, {side}"
    if d.startswith("active"):
        return f"Time the flow was active before going idle, {stat_txt}"
    if d.startswith("idle"):
        return f"Time the flow was idle before becoming active, {stat_txt}"
    return ""


def cic_group(n):
    d = n.lower()
    if d.startswith("proto_") or d.startswith("icmp"):
        return "Protocol"
    if "iat" in d or d.startswith("active") or d.startswith("idle") or "duration" in d or "flow time" in d:
        return "Timing"
    if "flag" in d:
        return "TCP flags"
    if "bulk" in d or d.startswith("subflow"):
        return "Bulk / subflow"
    if "/s" in d:
        return "Rates"
    if "win" in d or "header" in d or "seg size min" in d or "min_seg" in d or "act" in d:
        return "TCP header / window"
    return "Size and counts"


# --------------------------------------------------------------- UNSW features
UNSW_DESC = {}
with open(os.path.join(ROOT, "data/raw/unsw_nb15/extracted/NUSW-NB15_features.csv"), encoding="latin-1") as f:
    next(f)
    import csv
    for row in csv.reader(f):
        UNSW_DESC[row[1].strip().replace(" ", "")] = re.sub(r"\s+", " ", row[3].replace("?", "fl")).strip()
UNSW_DESC.update({"proto_tcp": "1 if the flow is TCP (one-hot of proto, by us)",
                  "proto_udp": "1 if the flow is UDP (one-hot of proto, by us)"})


def unsw_describe(n):
    if n in UNSW_DESC:
        return UNSW_DESC[n]
    if n.startswith("state_"):
        return f"1 if connection state is {n[6:]} (one-hot of state, top 6 values, by us)"
    if n.startswith("service_"):
        v = n[8:]
        return f"1 if service is {'none/other' if v == '-' else v} (one-hot of service, top 8 values, by us)"
    return ""


def unsw_group(n):
    if n.startswith(("proto_", "state_", "service_")):
        return "Categorical (one-hot)"
    if n.startswith("ct_") or n.startswith("is_"):
        return "Connection context (last 100 connections)"
    if n in ("dur", "Sjit", "Djit", "Sintpkt", "Dintpkt", "tcprtt", "synack", "ackdat"):
        return "Timing"
    if n in ("trans_depth", "res_bdy_len"):
        return "HTTP content"
    if n in ("sttl", "dttl"):
        return "TTL (removed in main runs)"
    return "Size, counts and window"


wb = Workbook()

# ------------------------------------------------------------------- Overview
ws = wb.active
ws.title = "Overview"
title(ws, "Datasets, cleaning and features", "CS-572 contamination study. Generated by scripts/build_feature_sheet.py from the pipeline's own audit files.")
rows = [
    ("Where the features come from",
     "We did not extract features from packets. Each dataset is published with flow features already computed from its packet captures: "
     "CICFlowMeter for CIC-IDS2017 and CSE-CIC-IDS2018, Argus and Bro (Zeek) for UNSW-NB15. "
     "Every study we compare against uses these same published features, so results stay comparable."),
    ("What we did instead", "Cleaning, column selection, encoding and scaling, applied the same way to all four datasets. See the 'Cleaning' and 'Preprocessing' sheets."),
    ("Why the corrected versions", "Engelen et al. found labelling and flow-construction errors in the original CICFlowMeter output and re-extracted the flows. "
     "We use both CIC-IDS2017 versions to show the result does not depend on those errors, and the improved 2018 release for the same reason."),
    ("Sheets", "Cleaning: rows in and out per step. Preprocessing: the transform the models see. CIC features / UNSW features: every model input with its meaning. "
     "Removed columns: what was dropped and why. Split by attack: training-pool vs test counts."),
    ("Leakage checks", "On every dataset: 0 time blocks on both sides of the split and 0 identical flows across the split (from the audit files)."),
]
for i, (k, v) in enumerate(rows, start=4):
    ws.cell(row=i, column=1, value=k).font = Font(name=FONT, bold=True)
    ws.cell(row=i, column=2, value=v).font = Font(name=FONT)
    ws.cell(row=i, column=2).alignment = Alignment(wrap_text=True, vertical="top")
    ws.cell(row=i, column=1).alignment = Alignment(vertical="top")
widths(ws, [28, 110])

# ------------------------------------------------------------------- Cleaning
ws = wb.create_sheet("Cleaning")
title(ws, "Cleaning, step by step (rows)", "Blue = counts from the audit files; black = formulas. Steps run top to bottom.")
steps = [
    # 2018's effective_rows_full already excludes attempted flows, so add them
    # back here and subtract them on their own row, like the corrected 2017.
    ("Rows in the published CSVs", lambda a: a["effective_rows_full"] + a["attempted_dropped_full"] if "effective_rows_full" in a else a["rows_read"]),
    ("Blank rows (original only)", lambda a: a.get("blank_rows_dropped", 0)),
    ("'Attempted' attacks excluded (no payload delivered)", lambda a: a.get("attempted_dropped", a.get("attempted_dropped_full", 0))),
    ("Rows outside the sampled time blocks (2018 only)", lambda a: a["effective_rows_full"] - a["rows_in_kept_blocks"] if "effective_rows_full" in a else 0),
    ("Unparseable timestamps", lambda a: a["unparsed_timestamps"]),
    ("Same features, different labels (all copies dropped)", lambda a: a["label_conflict_rows_dropped"]),
    ("Exact duplicate flows (one copy kept)", lambda a: a["exact_duplicate_rows_dropped"]),
]
hdr = ["Step"] + [NAME[d] for d in DS]
for j, h in enumerate(hdr, 1):
    ws.cell(row=4, column=j, value=h)
style_header(ws, 4, len(hdr))
r = 5
for label, fn in steps:
    ws.cell(row=r, column=1, value=label)
    for j, d in enumerate(DS, 2):
        c = ws.cell(row=r, column=j, value=int(fn(audit[d])))
        c.number_format = "#,##0"
    r += 1
first, last = 5, r - 1
ws.cell(row=r, column=1, value="Rows kept for the study")
for j in range(2, len(DS) + 2):
    col = get_column_letter(j)
    ws.cell(row=r, column=j, value=f"={col}{first}-SUM({col}{first + 1}:{col}{last})").number_format = "#,##0"
kept = r
r += 1
ws.cell(row=r, column=1, value="Share of published rows removed")
for j in range(2, len(DS) + 2):
    col = get_column_letter(j)
    ws.cell(row=r, column=j, value=f"=IF({col}{first}=0,0,1-{col}{kept}/{col}{first})").number_format = "0.0%"
r += 1
ws.cell(row=r, column=1, value="Check: matches rows_final in the audit file")
for j, d in enumerate(DS, 2):
    col = get_column_letter(j)
    ws.cell(row=r, column=j, value=f'=IF({col}{kept}={audit[d]["rows_final"]},"OK","MISMATCH")')
r += 1
extra = [
    ("Values that were infinite (set to missing)", lambda a: a["inf_values"]),
    ("Values that were missing (filled with training median later)", lambda a: a["nan_values"]),
    ("Model input features", lambda a: a["n_features"]),
    ("Time blocks in training pool", lambda a: a["n_blocks"]["dev"]),
    ("Time blocks in test", lambda a: a["n_blocks"]["test"]),
    ("Blocks on both sides of the split", lambda a: a["leakage_checks"]["blocks_on_both_sides"]),
    ("Identical flows across the split", lambda a: a["leakage_checks"]["cross_split_exact_duplicates"]),
]
for label, fn in extra:
    ws.cell(row=r, column=1, value=label)
    for j, d in enumerate(DS, 2):
        ws.cell(row=r, column=j, value=int(fn(audit[d]))).number_format = "#,##0"
    r += 1
style_body(ws, 5, r - 1, len(hdr), wrap_cols=(1,))
for i in range(5, r):
    for j in range(2, len(DS) + 2):
        c = ws.cell(row=i, column=j)
        is_formula = isinstance(c.value, str) and c.value.startswith("=")
        c.font = Font(name=FONT, color="000000" if is_formula else "0000FF", bold=i in (kept,))
    ws.cell(row=i, column=1).font = Font(name=FONT, bold=i == kept)
r += 1
notes = [
    "Notes",
    "Original CIC-IDS2017 also had a byte-identical duplicate column 'Fwd Header Length.1' (a CICFlowMeter bug); 100% identical, dropped.",
    "Original timestamps use a 12-hour clock without AM/PM; hours below 8 were shifted +12h (capture ran 08:00-17:30), checked against the published attack schedule.",
    "Corrected timestamps sit 5 hours after the original's; the offset was measured from four attacks' start times, not assumed.",
    "UNSW-NB15: 'Backdoor' and 'Backdoors' merged (one category spelt two ways). Its many missing values are mostly empty HTTP/FTP fields on non-HTTP/FTP flows.",
    "CSE-CIC-IDS2018: ~62.9M effective flows after 'Attempted' removal; 94 of 1,580 five-minute blocks were sampled whole, so the split stays leak-free. Full data is future work.",
]
for k, t in enumerate(notes):
    c = ws.cell(row=r + k, column=1, value=t)
    c.font = Font(name=FONT, bold=k == 0, italic=k > 0, color="5B6675" if k else "003466")
widths(ws, [52] + [24] * len(DS))
ws.freeze_panes = "B5"

# -------------------------------------------------------------- Preprocessing
ws = wb.create_sheet("Preprocessing")
title(ws, "What the models actually see", "Fitted on each training set only, then applied unchanged to calibration and test data.")
hdr = ["#", "Step", "What it does", "Why"]
prep = [
    ("Remove identifiers", "Drop flow ID, IP addresses, ports and timestamps (and UNSW TCP sequence numbers).",
     "They name machines, not behaviour. A model could memorise 'this IP is the attacker' and look accurate for the wrong reason."),
    ("Remove TTL (UNSW main runs)", "Drop sttl, dttl, ct_state_ttl.",
     "TTL alone separates attacks with ROC-AUC 0.991 because it reveals which lab machine sent the traffic. Kept in a separate check run (unsw_ttl)."),
    ("Encode categories", "Protocol -> proto_tcp, proto_udp. UNSW state (top 6) and service (top 8) -> yes/no columns.",
     "All three detectors need numbers; one-hot keeps every dataset in the same numeric form."),
    ("Signed log", "x -> sign(x) * log(1 + |x|).",
     "Features span ~10 orders of magnitude (flags 0/1, bytes/s up to 1e9). Without it, two or three rate features decide every distance."),
    ("Fill missing values", "Infinite values become missing; missing values get the training-set median.",
     "Median is robust to the outliers we are trying to detect."),
    ("Standardise", "Subtract the training mean, divide by the training standard deviation. Constant columns are set to 0.",
     "Puts features on one scale for LOF distances and autoencoder reconstruction error. Constant columns are kept so every run shares one layout."),
    ("Clip", "Cap every value at +/-20 standard deviations.",
     "Stops one extreme flow from dominating the autoencoder's error or LOF's distances."),
]
for j, h in enumerate(hdr, 1):
    ws.cell(row=4, column=j, value=h)
style_header(ws, 4, 4)
for i, (s, w, y) in enumerate(prep, start=5):
    for j, v in enumerate([i - 4, s, w, y], 1):
        ws.cell(row=i, column=j, value=v)
style_body(ws, 5, 4 + len(prep), 4, wrap_cols=(2, 3, 4))
for i in range(5, 5 + len(prep)):
    ws.cell(row=i, column=2).font = Font(name=FONT, bold=True)
widths(ws, [5, 26, 60, 70])

# --------------------------------------------------------------- CIC features
stats = {d: feature_stats(d) for d in ["original", "corrected", "cse2018", "unsw"]}
names = {d: [c for c in pq.read_schema(parquet_for(d)).names if c not in BOOK] for d in stats}

ws = wb.create_sheet("CIC features")
title(ws, "CIC-IDS2017 and CSE-CIC-IDS2018 model inputs (CICFlowMeter)",
      "Original and corrected list the same 78 features in the same order under different names. 2018 adds 5. 'const' = one value across the whole processed dataset (carries no information).")
hdr = ["#", "Group", "Feature (corrected / 2018 name)", "Original 2017 name", "Meaning",
       "In 2017 original", "In 2017 corrected", "In 2018", "Constant in original", "Constant in corrected", "Constant in 2018"]
for j, h in enumerate(hdr, 1):
    ws.cell(row=4, column=j, value=h)
style_header(ws, 4, len(hdr))
orig_of = dict(zip(names["corrected"], names["original"]))  # same order, verified by length
assert len(names["corrected"]) == len(names["original"]) == 78
canon = names["cse2018"]
assert set(names["corrected"]) <= set(canon)
yn = lambda b: "yes" if b else "no"
for i, n in enumerate(canon, start=5):
    o = orig_of.get(n, "")
    vals = [i - 4, cic_group(n), n, o if o != n else "(same)" if o else "-", cic_describe(n),
            yn(bool(o)), yn(n in orig_of), "yes",
            yn(stats["original"][o]["constant"]) if o else "-",
            yn(stats["corrected"][n]["constant"]) if n in stats["corrected"] else "-",
            yn(stats["cse2018"][n]["constant"])]
    for j, v in enumerate(vals, 1):
        ws.cell(row=i, column=j, value=v)
    assert vals[4], f"no description for {n}"
end = 4 + len(canon)
style_body(ws, 5, end, len(hdr), wrap_cols=(5,))
r = end + 2
for k, (lab, col) in enumerate([("Features", None), ("Constant in original", "I"), ("Constant in corrected", "J"), ("Constant in 2018", "K")]):
    ws.cell(row=r + k, column=2, value=lab).font = Font(name=FONT, bold=True)
    f = f'=COUNTIF(C5:C{end},"<>")' if col is None else f'=COUNTIF({col}5:{col}{end},"yes")'
    ws.cell(row=r + k, column=3, value=f).font = Font(name=FONT)
widths(ws, [5, 18, 30, 26, 58, 10, 11, 9, 11, 12, 10])
ws.freeze_panes = "D5"
ws.auto_filter.ref = f"A4:{get_column_letter(len(hdr))}{end}"

# -------------------------------------------------------------- UNSW features
ws = wb.create_sheet("UNSW features")
title(ws, "UNSW-NB15 model inputs (Argus + Bro/Zeek)",
      "Descriptions from the dataset's own NUSW-NB15_features.csv. The TTL check run adds sttl, dttl, ct_state_ttl (listed at the bottom).")
hdr = ["#", "Group", "Feature", "Meaning", "Used in main runs", "Used in TTL check", "Constant in UNSW"]
for j, h in enumerate(hdr, 1):
    ws.cell(row=4, column=j, value=h)
style_header(ws, 4, len(hdr))
ttl_names = [c for c in pq.read_schema(parquet_for("unsw_ttl")).names if c not in BOOK] if os.path.exists(parquet_for("unsw_ttl")) else names["unsw"] + ["sttl", "dttl", "ct_state_ttl"]
rows = names["unsw"] + [c for c in ttl_names if c not in names["unsw"]]
for i, n in enumerate(rows, start=5):
    main = n in names["unsw"]
    vals = [i - 4, unsw_group(n) if main else "TTL (removed in main runs)", n, unsw_describe(n), yn(main), yn(n in ttl_names),
            yn(stats["unsw"][n]["constant"]) if main else "-"]
    for j, v in enumerate(vals, 1):
        ws.cell(row=i, column=j, value=v)
    assert vals[3], f"no description for {n}"
end = 4 + len(rows)
style_body(ws, 5, end, len(hdr), wrap_cols=(4,))
r = end + 2
ws.cell(row=r, column=2, value="Features in main runs").font = Font(name=FONT, bold=True)
ws.cell(row=r, column=3, value=f'=COUNTIF(E5:E{end},"yes")').font = Font(name=FONT)
ws.cell(row=r + 1, column=2, value="Features in TTL check").font = Font(name=FONT, bold=True)
ws.cell(row=r + 1, column=3, value=f'=COUNTIF(F5:F{end},"yes")').font = Font(name=FONT)
widths(ws, [5, 30, 20, 80, 12, 12, 12])
ws.freeze_panes = "D5"
ws.auto_filter.ref = f"A4:{get_column_letter(len(hdr))}{end}"

# ------------------------------------------------------------ Removed columns
ws = wb.create_sheet("Removed columns")
title(ws, "Columns in the published files that the models never see")
hdr = ["Dataset", "Column(s)", "Why removed"]
removed = [
    ("CIC-IDS2017 (both), CSE-CIC-IDS2018", "Flow ID, Source/Src IP, Destination/Dst IP", "Identify machines, not behaviour; a model could memorise the attacker's address."),
    ("CIC-IDS2017 (both), CSE-CIC-IDS2018", "Source/Src Port, Destination/Dst Port", "Port numbers are identifiers; the attack scripts used fixed ports, so they leak the label."),
    ("CIC-IDS2017 (both), CSE-CIC-IDS2018", "Timestamp", "Used only to build the 5-minute blocks for the split, never as a model input."),
    ("CIC-IDS2017 (both), CSE-CIC-IDS2018", "Protocol", "Replaced by the proto_tcp / proto_udp yes/no columns."),
    ("CIC-IDS2017 (both), CSE-CIC-IDS2018", "Label", "The answer; used only to build training sets and to grade."),
    ("CIC-IDS2017 original", "Fwd Header Length.1", "Byte-identical copy of Fwd Header Length (CICFlowMeter bug)."),
    ("CSE-CIC-IDS2018", "id, Attempted Category", "Row number and the Engelen 'attempted' flag (attempted flows are excluded)."),
    ("UNSW-NB15", "srcip, sport, dstip, dsport", "Identifiers, as above."),
    ("UNSW-NB15", "Stime, Ltime", "Timestamps; Stime is used only for the split."),
    ("UNSW-NB15", "proto, state, service", "Replaced by one-hot yes/no columns."),
    ("UNSW-NB15", "stcpb, dtcpb", "Random TCP initial sequence numbers: noise by design."),
    ("UNSW-NB15", "attack_cat, Label", "The answer, as above."),
    ("UNSW-NB15 (main runs only)", "sttl, dttl, ct_state_ttl", "TTL reveals the sending lab machine: sttl alone gives ROC-AUC 0.991. Kept in the separate TTL check run."),
]
for j, h in enumerate(hdr, 1):
    ws.cell(row=4, column=j, value=h)
style_header(ws, 4, 3)
for i, row in enumerate(removed, start=5):
    for j, v in enumerate(row, 1):
        ws.cell(row=i, column=j, value=v)
style_body(ws, 5, 4 + len(removed), 3, wrap_cols=(2, 3))
widths(ws, [36, 40, 80])

# ------------------------------------------------------------ Split by attack
ws = wb.create_sheet("Split by attack")
title(ws, "Flows per attack type after cleaning: training pool vs test",
      "Training pool = blocks the training and calibration sets are drawn from. Blue = counts; black = formulas.")
hdr = ["Dataset", "Attack type", "Training pool", "Test", "Total", "Test share"]
for j, h in enumerate(hdr, 1):
    ws.cell(row=4, column=j, value=h)
style_header(ws, 4, len(hdr))
r = 5
for d in ["original", "corrected", "unsw", "cse2018"]:
    sc = audit[d]["split_counts"]
    for lab in ["BENIGN"] + sorted(k for k in sc if k != "BENIGN"):
        ws.cell(row=r, column=1, value=NAME[d])
        ws.cell(row=r, column=2, value=lab)
        ws.cell(row=r, column=3, value=sc[lab].get("dev", 0)).number_format = "#,##0"
        ws.cell(row=r, column=4, value=sc[lab].get("test", 0)).number_format = "#,##0"
        ws.cell(row=r, column=5, value=f"=C{r}+D{r}").number_format = "#,##0"
        ws.cell(row=r, column=6, value=f"=IF(E{r}=0,0,D{r}/E{r})").number_format = "0.0%"
        r += 1
end = r - 1
style_body(ws, 5, end, len(hdr))
for i in range(5, end + 1):
    for j in (3, 4):
        ws.cell(row=i, column=j).font = Font(name=FONT, color="0000FF")
ws.cell(row=end + 2, column=1, value="SQL injection in CIC-IDS2017 occurs in a single time block, so it can only be in test (0 in the training pool) and is still graded.").font = Font(name=FONT, italic=True, color="5B6675")
widths(ws, [44, 44, 15, 13, 13, 11])
ws.freeze_panes = "C5"
ws.auto_filter.ref = f"A4:F{end}"

wb.save(OUT)
print("wrote", OUT)
