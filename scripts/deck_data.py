"""Every chart and table value on the final deck, computed from the result
files into deck/deck_data.json, which deck/build_deck_final.js reads. No value
on a slide is typed in by hand.
Run: python scripts/deck_data.py
"""
import json
import os

import pandas as pd

R = "results"
DS = ["original", "corrected", "unsw", "cse2018"]
LV = [0.0, 0.001, 0.0025, 0.005, 0.01, 0.02, 0.05, 0.10]
rows = [json.loads(l) for d in DS for l in open(os.path.join(R, f"runs_{d}.jsonl"))]
df = pd.DataFrame(rows)
for k in ("pct99", "mad3"):
    df[f"{k}_fpr"] = df.thresholds.map(lambda t: t[k]["fpr"])
p = df.groupby(["dataset", "model", "contamination"]).pr_auc.mean()
out = {}

# Slide 3: datasets, from the cleaning audits.
out["datasets"] = {}
for d in DS:
    a = json.load(open(os.path.join(R, f"audit_{d}.json")))
    sc = a["split_counts"]
    te = sum(v.get("test", 0) for v in sc.values())
    ta = sum(v.get("test", 0) for k, v in sc.items() if k != "BENIGN")
    out["datasets"][d] = {"flows": a["rows_final"], "test_rate": ta / te}

# Slide 5: PR-AUC vs contamination, CIC-IDS2017.
out["grid"] = {m: [round(p[("original", m, c)], 3) for c in LV] for m in df.model.unique()}

# Slide 6: share of clean PR-AUC lost at 1% / 10%; null where a detector is
# below chance even on clean data (loss share meaningless).
roc0 = df[df.contamination == 0].groupby(["dataset", "model"]).roc_auc.mean()
out["loss"] = {m: [None if roc0[(d, m)] < 0.5 else
                   [round(1 - p[(d, m, c)] / p[(d, m, 0.0)], 3) for c in (0.01, 0.10)] for d in DS]
               for m in df.model.unique()}

# Slide 7: best detector clean vs at 10%, and chance.
out["ranking"] = {}
for d in DS:
    g0 = p.xs(0.0, level="contamination").loc[d]
    g1 = p.xs(0.10, level="contamination").loc[d]
    out["ranking"][d] = {"clean": [g0.idxmax(), round(g0.max(), 2)], "c10": [g1.idxmax(), round(g1.max(), 2)],
                         "all_below_chance": bool((g1 < out["datasets"][d]["test_rate"]).all()),
                         "chance": round(out["datasets"][d]["test_rate"], 2)}

# Slide 8: LOF per attack type, CIC-IDS2017.
t = pd.read_csv(os.path.join(R, "tables", "per_attack.csv"))
t = t[(t.dataset == "original") & (t.model == "lof")]
out["mechanism"] = {lab: [round(v, 3) for v in t[t.label == lab].set_index("contamination").roc_auc.reindex(LV).values]
                    for lab in ("DoS Hulk", "DDoS", "FTP-Patator", "Web Attack - XSS")}

# Slide 11: test FPR at 10% contamination, CIC-IDS2017.
s = df[(df.dataset == "original") & (df.contamination == 0.10)].groupby("model")[["pct99_fpr", "mad3_fpr"]].mean()
out["thresholds"] = {m: [round(s.loc[m, "pct99_fpr"], 4), round(s.loc[m, "mad3_fpr"], 4)] for m in s.index}

# Slide 8 and slide 16: the mechanism tests on all four datasets.
import importlib.util
spec = importlib.util.spec_from_file_location("pf", os.path.join("scripts", "results_figures.py"))
pf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pf)
st, lk = pf.single_type(), pf.lof_k()
own = st[st.inj == st.label].groupby(["dataset", "model"]).delta.mean()
oth = st[st.inj != st.label].assign(w=lambda x: x.delta.abs() <= 0.02).groupby(["dataset", "model"]).w.mean()
cic = ["original", "corrected", "cse2018"]
n_runs = sum(len({json.loads(l)["key"] for l in open(os.path.join(R, "ablations", f)) if l.strip()})
             for f in os.listdir(os.path.join(R, "ablations")) if f.startswith(("single_type", "lof_k")) and f.endswith(".jsonl"))
out["mech"] = {
    "runs": n_runs,
    # Loss of the injected type on the CIC datasets, as a positive range.
    "lof_own": [round(min(-own[(d, "lof")] for d in cic), 2), round(max(-own[(d, "lof")] for d in cic), 2)],
    "ae_own": [round(min(-own[(d, "autoencoder")] for d in cic), 2), round(max(-own[(d, "autoencoder")] for d in cic), 2)],
    "others": [round(min(oth[(d, m)] for d in cic for m in ("lof", "autoencoder")) * 100), round(max(oth[(d, m)] for d in cic for m in ("lof", "autoencoder")) * 100)],
    "robust_max": round(max(-own[(d, m)] for d in pf.DS for m in ("isolation_forest", "hbos", "ecod")), 2),
    "unsw_lof_own": round(-own[("unsw", "lof")], 2), "unsw_lof_others": round(oth[("unsw", "lof")] * 100),
}
json.dump(out, open(os.path.join("deck", "deck_data.json"), "w"), indent=1)
print("wrote deck/deck_data.json:", ", ".join(out))
