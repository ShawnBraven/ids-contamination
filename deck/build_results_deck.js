// Results deck: every result in results/RESULTS.md, one finding per slide,
// ending with a single slide on what is left. Run from deck/: node build_results_deck.js
// Native charts where PowerPoint can draw the chart; the heatmaps and
// multi-panel plots come from results/figures (scripts/analyze*.py).
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");

const FIG = (f) => path.join(__dirname, "..", "results", "figures", f);
const aspect = (f) => { const b = fs.readFileSync(FIG(f)); return b.readUInt32BE(16) / b.readUInt32BE(20); };

const NAVY = "003466", TEAL = "0F8B8D", ORANGE = "D9622B", INK = "1E293B", MUTED = "5B6675",
  CARD = "F1F4F7", RULE = "D5DBE2", TEAL_LT = "E3F2F2", WHITE = "FFFFFF", ICE = "A9C1DC", MINT = "7FC8C9";
// Same series colours as results/figures, so a model looks the same everywhere.
const S1 = "2A78D6", S2 = "EB6834", S3 = "1BAF7A", S4 = "EDA100";
const FONT = "Calibri";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.author = "Aditya Mehta, Joshua Zacharia";
pres.title = "Contamination robustness of unsupervised intrusion detection: results to date";
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
pres.defineSlideMaster({
  title: "CONTENT", background: { color: WHITE },
  objects: [{ text: { text: "Mehta & Zacharia  |  NAU SICCS  |  CS 572  |  Results to date",
    options: { x: 0.5, y: 7.05, w: 8, h: 0.3, fontFace: FONT, fontSize: 9, color: "8A94A3", margin: 0 } } }],
  slideNumber: { x: 12.33, y: 7.05, w: 0.5, h: 0.3, fontFace: FONT, fontSize: 9, color: "8A94A3", align: "right" },
});

const W = 13.333, MX = 0.5, CW = W - 2 * MX;
const tb = (o) => ({ fontFace: FONT, margin: 0, isTextBox: true, valign: "top", ...o });
function slide(t, sub, notes) {
  const s = pres.addSlide({ masterName: "CONTENT" });
  s.addText(t, tb({ x: MX, y: 0.32, w: CW, h: 0.75, fontSize: 28, bold: true, color: NAVY, fit: "shrink" }));
  if (sub) s.addText(sub, tb({ x: MX, y: 1.02, w: CW, h: 0.4, fontSize: 15, color: TEAL }));
  if (notes) s.addNotes(notes);
  return s;
}
const card = (s, x, y, w, h, fill = CARD) => s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill } });
function callout(s, label, text, y, h = 0.7, x = MX, w = CW) {
  card(s, x, y, w, h, TEAL_LT);
  s.addText([{ text: label + "   ", options: { bold: true, color: TEAL } }, { text, options: { color: INK } }],
    tb({ x: x + 0.22, y, w: w - 0.44, h, fontSize: 14, valign: "middle" }));
}
function bullets(s, items, x, y, w, h, size = 14) {
  s.addText(items.map((it, i) => {
    const runs = Array.isArray(it) ? it : [{ text: it }];
    return runs.map((r, j) => ({ text: r.text, options: { bold: !!r.b, color: INK,
      bullet: j === 0 ? { indent: 14 } : undefined, breakLine: j === runs.length - 1 && i < items.length - 1 } }));
  }).flat(), tb({ x, y, w, h, fontSize: size, color: INK, paraSpaceAfter: 8 }));
}
function sideCard(s, x, y, w, h, head, items, size = 13.5) {
  card(s, x, y, w, h);
  s.addText(head, tb({ x: x + 0.22, y: y + 0.15, w: w - 0.44, h: 0.35, fontSize: 15, bold: true, color: NAVY }));
  bullets(s, items, x + 0.22, y + 0.6, w - 0.44, h - 0.75, size);
}
function figure(s, f, x, y, maxW, maxH) {
  const a = aspect(f); let w = maxW, h = w / a; if (h > maxH) { h = maxH; w = h * a; }
  s.addImage({ path: FIG(f), x, y, w, h, altText: f });
  return { w, h };
}
function table(s, rows, x, y, w, colW, opts = {}) {
  const hdr = rows[0].map((t, j) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY }, align: j ? "center" : "left" } }));
  const body = rows.slice(1).map((r, i) => r.map((c, j) => ({ text: c, options: {
    bold: j === 0 || (opts.boldCells || []).includes(`${i},${j}`), color: INK, align: j ? "center" : "left",
    fill: { color: i % 2 ? WHITE : CARD } } })));
  s.addTable([hdr, ...body], { x, y, w, colW, fontFace: FONT, fontSize: opts.size || 13,
    border: { type: "solid", pt: 0.75, color: RULE }, rowH: opts.rowH || 0.38, valign: "middle", margin: 0.06 });
}
const chartBase = {
  catAxisLabelColor: MUTED, valAxisLabelColor: MUTED, catAxisLabelFontFace: FONT, valAxisLabelFontFace: FONT,
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 11, valGridLine: { color: "E4E3DF", size: 0.75 },
  catGridLine: { style: "none" }, showLegend: true, legendPos: "t", legendFontSize: 12, legendFontFace: FONT,
  legendColor: INK, catAxisLineColor: "8A94A3", valAxisLineShow: false, titleFontFace: FONT, titleFontSize: 14,
  titleColor: INK, valAxisTitleColor: MUTED, valAxisTitleFontSize: 11, valAxisTitleFontFace: FONT,
  catAxisTitleColor: MUTED, catAxisTitleFontSize: 11, catAxisTitleFontFace: FONT,
};
const lineOpts = { lineSize: 3, lineDataSymbol: "circle", lineDataSymbolSize: 9, valAxisLabelFormatCode: "0.0" };
const LV = ["0%", "1%", "5%", "10%"];
const series = (pairs) => pairs.map(([name, values]) => ({ name, labels: LV, values }));

// ---------------- 1. Title ----------------
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  s.addImage({ path: path.join(__dirname, "network_bg.png"), x: 6.14, y: 0, w: 7.4, h: 7.5, transparency: 10 });
  s.addText("CS 572  —  Results to Date", tb({ x: MX, y: 0.8, w: 6, h: 0.3, fontSize: 13, color: ICE }));
  s.addText([{ text: "Unsupervised Network Intrusion Detection under ", options: { color: WHITE } },
    { text: "Training-Data Contamination", options: { color: MINT } }], tb({ x: MX, y: 1.4, w: 6.0, h: 2.5, fontSize: 34, bold: true }));
  s.addText("Main study (120 runs) and three follow-up tests (150 runs): what we found and what is left",
    tb({ x: MX, y: 4.0, w: 5.8, h: 0.8, fontSize: 16, color: ICE }));
  s.addText("Aditya Mehta   ·   Joshua Zacharia", tb({ x: MX, y: 5.3, w: 6, h: 0.4, fontSize: 18, bold: true, color: WHITE }));
  s.addText("Northern Arizona University  ·  SICCS", tb({ x: MX, y: 5.75, w: 6, h: 0.3, fontSize: 12, color: ICE }));
  s.addNotes("Results to date: the main contamination study and three follow-up tests of our explanations, then what is left.");
}

// ---------------- 2. Study at a glance ----------------
{
  const s = slide("The study at a glance", "One test set per dataset, one pipeline, one factor varied at a time",
    "Context for every result that follows. Two versions of CIC-IDS2017; a leakage-checked split by 5-minute blocks; nested training sets so contamination is the only thing that changes; three detectors; nothing tuned on test labels.");
  const cols = [
    ["Data", ["CIC-IDS2017 original + corrected (Engelen et al.)", "2.23M / 1.71M flows after cleaning, 78 features",
      "28% of original rows removed: blank, duplicate or contradictory labels"]],
    ["Split", ["Whole 5-minute blocks to dev or test (70/30)", "Test: 688k / 552k flows, ~18% attack",
      "Checked in code: no block or identical flow on both sides"]],
    ["Design", ["200k-flow training sets at 0 / 1 / 5 / 10% attacks", "Nested: same benign base; 1% ⊂ 5% ⊂ 10%",
      "5 seeds → 120 main runs, + 150 follow-up runs"]],
    ["Detectors & metrics", ["Isolation Forest, autoencoder (GPU), LOF", "PR-AUC (primary), ROC-AUC, recall at 1% FPR",
      "Label-free thresholds: 99th percentile vs median + 3·MAD"]],
  ];
  const cw = (CW - 0.9) / 4;
  cols.forEach(([h, items], i) => sideCard(s, MX + i * (cw + 0.3), 1.65, cw, 4.25, h, items, 13.5));
  callout(s, "Rule", "Labels are used only to build training sets and to evaluate. Every choice is in configs/default.yaml; nothing was tuned on test labels.", 6.1, 0.7);
}

// ---------------- 3. RQ1 ----------------
{
  const s = slide("RQ1: just 1% contamination does most of the damage", "PR-AUC on the held-out test set, mean of 5 seeds (SD ≤ 0.03 everywhere)",
    "Performance falls for every detector on both datasets, and every change at 5% and 10% is significant. The size of the first step is the finding: one percent costs the autoencoder 0.36 PR-AUC on the original data and 0.29 on the corrected. LOF drops to roughly chance. Isolation Forest does not change measurably at 1% on the original data.");
  const half = (CW - 0.3) / 2;
  const mk = (title, vals, x) => s.addChart(pres.charts.LINE, series(vals), { ...chartBase, ...lineOpts, x, y: 1.55, w: half, h: 4.35,
    chartColors: [S2, S3, S1], valAxisMinVal: 0, valAxisMaxVal: 1, valAxisMajorUnit: 0.2, showTitle: true, title,
    altText: `PR-AUC versus contamination, ${title}` });
  mk("Original CIC-IDS2017", [["Autoencoder", [0.901, 0.543, 0.323, 0.258]], ["LOF", [0.773, 0.229, 0.253, 0.232]], ["Isolation Forest", [0.511, 0.509, 0.439, 0.342]]], MX);
  mk("Corrected (Engelen et al.)", [["Autoencoder", [0.686, 0.395, 0.267, 0.231]], ["LOF", [0.756, 0.233, 0.210, 0.182]], ["Isolation Forest", [0.429, 0.409, 0.334, 0.255]]], MX + half + 0.3);
  callout(s, "Finding", "At 1%: autoencoder −0.36 (orig.) / −0.29 (corr.); LOF to ~chance (ROC-AUC 0.51 / 0.48); Isolation Forest unchanged on the original (Δ −0.003 ± 0.039). Chance PR-AUC ≈ 0.18.", 6.05, 0.8);
}

// ---------------- 4. RQ2 ranking ----------------
{
  const s = slide("RQ2: the detectors respond so differently that the ranking flips", "PR-AUC on clean vs 10%-contaminated training data, mean of 5 seeds",
    "On clean data the autoencoder leads on the original dataset and LOF on the corrected one; Isolation Forest is last on both. By 5 to 10 percent, Isolation Forest is first on both. A detector chosen on a clean benchmark would be the wrong choice for realistic, unlabeled training data.");
  const half = (CW - 0.3) / 2;
  const mk = (title, vals, x) => s.addChart(pres.charts.BAR, [
    { name: "Clean (0%)", labels: ["Isolation Forest", "Autoencoder", "LOF"], values: vals[0] },
    { name: "10% contamination", labels: ["Isolation Forest", "Autoencoder", "LOF"], values: vals[1] },
  ], { ...chartBase, x, y: 1.55, w: half, h: 4.3, barDir: "col", barGrouping: "clustered", barGapWidthPct: 55,
    chartColors: ["9FB3C8", ORANGE], valAxisMinVal: 0, valAxisMaxVal: 1, valAxisMajorUnit: 0.2, valAxisLabelFormatCode: "0.0",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", dataLabelColor: INK, dataLabelFontSize: 12,
    dataLabelFontFace: FONT, showTitle: true, title, altText: `PR-AUC clean vs 10%, ${title}` });
  mk("Original CIC-IDS2017", [[0.511, 0.901, 0.773], [0.342, 0.258, 0.232]], MX);
  mk("Corrected (Engelen et al.)", [[0.429, 0.686, 0.756], [0.255, 0.231, 0.182]], MX + half + 0.3);
  callout(s, "Ranking", "Clean: autoencoder > LOF > IF (original); LOF > autoencoder > IF (corrected).   At 5–10%: Isolation Forest first on both. Crossover ≈ 1%.", 6.05, 0.8);
}

// ---------------- 5. Mechanism ----------------
{
  const s = slide("Why: attack types that leak into training become \"normal\"", "ROC-AUC of three attack types vs benign, by detector · original dataset",
    "Each line is one attack type. DoS Hulk and DDoS dominate the injected attacks and are lost first by LOF and the autoencoder. FTP-Patator is rare: LOF loses it only at 10%, when about 39 of its flows sit in LOF's 20k fit sample, comparable to k = 20. Isolation Forest barely moves.");
  figure(s, "masking_original.png", MX, 1.55, CW, 4.3);
  callout(s, "Mechanism", "LOF (k = 20) treats a type as normal once tens of its flows are in the fit sample: FTP-Patator 0.90 → 0.23 at ~39 flows. The autoencoder learns to reconstruct injected traffic (DDoS 0.98 → 0.61). Isolation Forest's random splits barely react.", 6.0, 0.85);
}

// ---------------- 6. Per-attack ----------------
{
  const s = slide("Which attacks get masked depends on what leaked into training", "ROC-AUC per attack type vs benign, mean of 5 seeds · original dataset",
    "Read across a row. Under LOF, the types that turn pale are the ones that dominated the contamination, in order of how many were injected. Rare types keep their scores. Isolation Forest is nearly flat. SQL injection and Bot are hard for every model even on clean data.");
  const { w } = figure(s, "per_attack_original.png", MX, 1.5, 8.6, 5.35);
  const rx = MX + w + 0.3;
  sideCard(s, rx, 1.5, W - MX - rx, 5.35, "Reading the heatmap", [
    [{ text: "LOF loses types in order of injected count: ", b: true }, { text: "DoS Hulk and DDoS at 1%; GoldenEye, SSH and FTP by 10%." }],
    [{ text: "Rare types survive: ", b: true }, { text: "XSS, Heartbleed and Infiltration barely change." }],
    [{ text: "Isolation Forest is flat ", b: true }, { text: "on most types even at 10%." }],
    [{ text: "Hard for everyone: ", b: true }, { text: "SQL injection (21 flows) and Bot stay at 0.6–0.75 even on clean data." }],
    [{ text: "Exception: ", b: true }, { text: "slowloris, ~30 flows in LOF's sample, only falls to 0.89; a trend, not a hard cutoff." }],
  ], 13);
}

// ---------------- 7. RQ3 thresholds ----------------
{
  const s = slide("RQ3: percentile thresholds hold false alarms; MAD thresholds do not", "Test false-positive rate at 10% contamination · original dataset",
    "Both rules are fitted on an unlabeled calibration slice that is as contaminated as the training set. The 99th percentile gives 0.8 to 1.2 percent false positives for every model at every level on both datasets. Contamination costs recall instead. Median plus 3 MAD is not comparable across models.");
  s.addChart(pres.charts.BAR, [
    { name: "99th percentile", labels: ["Isolation Forest", "Autoencoder", "LOF"], values: [0.0105, 0.0093, 0.0109] },
    { name: "median + 3·MAD", labels: ["Isolation Forest", "Autoencoder", "LOF"], values: [0.0, 0.125, 0.1344] },
  ], { ...chartBase, x: MX, y: 1.55, w: 7.0, h: 4.35, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60,
    chartColors: [S1, S2], valAxisMinVal: 0, valAxisMaxVal: 0.16, valAxisMajorUnit: 0.04, valAxisLabelFormatCode: "0%",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0%", dataLabelColor: INK, dataLabelFontSize: 12,
    dataLabelFontFace: FONT, showValAxisTitle: true, valAxisTitle: "Benign flows flagged", altText: "False-positive rate by threshold rule and detector" });
  const rx = 7.85, rw = W - MX - rx;
  sideCard(s, rx, 1.55, rw, 2.05, "Percentile rule: predictable", [
    "FPR 0.8–1.2% for every model, every level, both datasets",
    "Contamination costs recall: autoencoder 58% → 6%, LOF 58% → 2% at 1%"], 13);
  sideCard(s, rx, 3.8, rw, 2.1, "MAD rule: not comparable", [
    "Autoencoder 12–25%, LOF 12–13% false alarms: too many to triage",
    "Isolation Forest: 0%, because it never fires (bounded, bimodal scores)"], 13);
  callout(s, "Finding", "A percentile threshold keeps its false-alarm promise under contamination; a MAD threshold's behaviour depends on the model's score shape.", 6.1, 0.7);
}

// ---------------- 8. Threshold choice ----------------
{
  const s = slide("The threshold choice can matter as much as the model", "F1 on the test set, clean training data · original dataset",
    "Isolation Forest ranks attacks above most benign flows, but its top 1 percent is benign outliers, so any threshold above the 95th percentile throws its ranking away: F1 0.62 at p90, 0.03 at p99. The score histograms show why.");
  table(s, [["F1 (0%)", "p90", "p95", "p99", "MAD·3"],
    ["Isolation Forest", "0.62", "0.22", "0.03", "0.00"],
    ["Autoencoder", "0.79", "0.81", "0.71", "0.73"],
    ["LOF", "0.72", "0.75", "0.71", "0.70"]], MX, 1.6, 4.7, [1.7, 0.75, 0.75, 0.75, 0.75], { size: 14, rowH: 0.45 });
  bullets(s, [
    [{ text: "Isolation Forest: ", b: true }, { text: "0.62 → 0.03 just by moving from p90 to p99." }],
    [{ text: "Why: ", b: true }, { text: "a thin tail of benign outliers outscores the attacks, and a strict threshold lands in it (right, top-left panel)." }],
    [{ text: "At 10% contamination ", b: true }, { text: "the autoencoder reconstructs attacks: both classes collapse toward zero (right, middle-bottom)." }],
  ], MX, 3.65, 4.7, 2.6, 13.5);
  figure(s, "scores_original.png", 5.45, 1.55, W - MX - 5.45, 4.9);
}

// ---------------- 9. Follow-up 1 ----------------
{
  const s = slide("Follow-up 1: LOF's k moves where masking begins (prediction confirmed)", "Original dataset, 3 seeds · prediction: a type is masked once its count in LOF's fit sample approaches k",
    "We varied k from 5 to 100. Left: larger k delays the collapse; k = 100 holds 0.55 PR-AUC at 1 percent but collapses at 5. Right: the mean drop in each attack type's ROC-AUC, by how many of its flows LOF saw. The onset moves right as k grows, which is exactly what the mechanism predicts.");
  s.addChart(pres.charts.LINE, series([["k = 5", [0.838, 0.290, 0.255, 0.243]], ["k = 20 (main)", [0.773, 0.235, 0.256, 0.232]],
    ["k = 50", [0.794, 0.339, 0.274, 0.257]], ["k = 100", [0.723, 0.551, 0.190, 0.217]]]),
  { ...chartBase, ...lineOpts, x: MX, y: 1.6, w: 5.6, h: 4.3, chartColors: [S1, S2, S3, S4], valAxisMinVal: 0, valAxisMaxVal: 1,
    valAxisMajorUnit: 0.2, showTitle: true, title: "Overall PR-AUC", altText: "LOF PR-AUC by k and contamination" });
  const tx = 6.4;
  s.addText("Mean change in a type's ROC-AUC, by its flows in LOF's fit sample", tb({ x: tx, y: 1.65, w: W - MX - tx, h: 0.35, fontSize: 14, bold: true, color: NAVY }));
  table(s, [["", "≤5", "6–20", "21–50", "51–100", ">100"],
    ["k = 5", "−0.13", "−0.26", "−0.38", "−0.44", "−0.44"],
    ["k = 20", "−0.03", "−0.11", "−0.30", "−0.44", "−0.39"],
    ["k = 50", "−0.03", "−0.05", "−0.12", "−0.22", "−0.45"],
    ["k = 100", "−0.02", "−0.03", "−0.04", "−0.04", "−0.50"]], tx, 2.1, W - MX - tx, [1.03, 1.0, 1.0, 1.0, 1.0, 1.0], { size: 14, rowH: 0.46 });
  s.addText("Normalised by k: −0.03 below 0.25k, −0.13 just under k, −0.28 just above k, −0.43 beyond 4k.",
    tb({ x: tx, y: 4.6, w: W - MX - tx, h: 0.6, fontSize: 13, color: MUTED }));
  callout(s, "Result", "The onset of masking moves with k, as predicted. A larger k delays the collapse (0.55 vs 0.24 PR-AUC at 1%) but does not prevent it (0.19 at 5%).", 6.1, 0.75);
}

// ---------------- 10. Follow-up 2 ----------------
{
  const s = slide("Follow-up 2: inject one attack type, and only that type is masked", "2,000 injected flows (1%) of a single type; cell = change in each type's ROC-AUC vs no injection · 3 seeds",
    "This is the causal test. We injected one attack type at a time. The diagonal is the injected type itself: large drops for LOF and the autoencoder. Off the diagonal, and for the control types never injected, changes stay within 0.02. So the mechanism is causal, not just a correlation.");
  figure(s, "ablation_single_type.png", MX, 1.55, CW, 4.3);
  callout(s, "Result", "Injected type: LOF −0.37 to −0.46 (SSH −0.11), autoencoder −0.12 to −0.32, IF −0.01 to −0.09. Others within ±0.02, except FTP → SSH −0.06 (both brute force). Side effect: under LOF, DDoS/GoldenEye injection raises Slowhttptest (+0.16 / +0.14).", 5.95, 0.95);
}

// ---------------- 11. Follow-up 3 ----------------
{
  const s = slide("Follow-up 3: Isolation Forest trades clean accuracy for robustness", "max_samples (flows per tree) · original dataset, 3 seeds",
    "We varied how many flows each Isolation Forest tree sees. Larger samples are better on clean data but lose more under contamination; at 10 percent every setting lands between 0.31 and 0.38. So part of Isolation Forest's robustness is its small default sample size. With 4,096 samples it beats every main-grid detector at 1 percent.");
  s.addChart(pres.charts.LINE, series([["64", [0.456, 0.514, 0.480, 0.384]], ["256 (main)", [0.504, 0.505, 0.441, 0.345]],
    ["1,024", [0.598, 0.568, 0.407, 0.316]], ["4,096", [0.716, 0.598, 0.391, 0.311]]]),
  { ...chartBase, ...lineOpts, x: MX, y: 1.6, w: 6.0, h: 4.3, chartColors: [S1, S2, S3, S4], valAxisMinVal: 0, valAxisMaxVal: 0.8,
    valAxisMajorUnit: 0.2, showTitle: true, title: "PR-AUC by flows per tree", altText: "Isolation Forest PR-AUC by max_samples and contamination" });
  const tx = 6.85;
  table(s, [["max_samples", "0%", "1%", "10%", "10% / own 0%"],
    ["64", "0.46", "0.51", "0.38", "84%"], ["256 (main)", "0.50", "0.51", "0.35", "68%"],
    ["1,024", "0.60", "0.57", "0.32", "53%"], ["4,096", "0.72", "0.60", "0.31", "43%"]],
  tx, 1.65, W - MX - tx, [1.5, 1.05, 1.05, 1.05, 1.33], { size: 14, rowH: 0.46, boldCells: ["0,3", "3,1", "3,2"] });
  bullets(s, ["Larger samples: better on clean data, worse retention under contamination",
    "\"Isolation Forest is most robust\" is partly a property of its small default sample size",
    "4,096 flows/tree beats every main-grid detector at 1% (0.60 vs autoencoder 0.54)"], tx, 4.15, W - MX - tx, 1.8, 13);
  callout(s, "Result", "Prediction confirmed: a clean-accuracy vs robustness trade-off. At 10% all settings converge to 0.31–0.38 PR-AUC.", 6.1, 0.7);
}

// ---------------- 12. Datasets + cost ----------------
{
  const s = slide("Original vs corrected dataset, and what each detector costs", "PR-AUC mean ± SD over 5 seeds; cost at 0% contamination",
    "Contamination sensitivity replicates on both dataset versions; absolute accuracy does not: the autoencoder scores 0.90 on the original but 0.69 on the corrected flows. Cost: Isolation Forest is cheap to train and run on CPU, the autoencoder is slow to train but cheapest to score, LOF is the most expensive to score.");
  table(s, [["PR-AUC", "0%", "1%", "5%", "10%", "Δ 0→10%"],
    ["Orig. · Autoencoder", "0.901 ± 0.011", "0.543 ± 0.016", "0.323 ± 0.020", "0.258 ± 0.019", "−0.643"],
    ["Orig. · LOF", "0.773 ± 0.010", "0.229 ± 0.016", "0.253 ± 0.013", "0.232 ± 0.012", "−0.540"],
    ["Orig. · Isolation Forest", "0.511 ± 0.030", "0.509 ± 0.019", "0.439 ± 0.029", "0.342 ± 0.021", "−0.170"],
    ["Corr. · Autoencoder", "0.686 ± 0.031", "0.395 ± 0.019", "0.267 ± 0.004", "0.231 ± 0.010", "−0.456"],
    ["Corr. · LOF", "0.756 ± 0.023", "0.233 ± 0.013", "0.210 ± 0.009", "0.182 ± 0.004", "−0.574"],
    ["Corr. · Isolation Forest", "0.429 ± 0.025", "0.409 ± 0.025", "0.334 ± 0.020", "0.255 ± 0.012", "−0.173"]],
  MX, 1.55, 8.3, [2.2, 1.3, 1.3, 1.3, 1.3, 0.9], { size: 12, rowH: 0.42 });
  const rx = 9.1, rw = W - MX - rx;
  card(s, rx, 1.55, rw, 2.94);
  s.addText("Cost", tb({ x: rx + 0.22, y: 1.7, w: rw - 0.44, h: 0.35, fontSize: 15, bold: true, color: NAVY }));
  [["Isolation Forest", "0.7 s train · 12 µs/flow"], ["Autoencoder (GPU)", "36 s train · 0.1 µs/flow"], ["LOF (20k sample)", "0.9 s train · 40 µs/flow"]]
    .forEach(([h, d], i) => {
      s.addText(h, tb({ x: rx + 0.22, y: 2.15 + i * 0.75, w: rw - 0.44, h: 0.3, fontSize: 13.5, bold: true, color: INK }));
      s.addText(d, tb({ x: rx + 0.22, y: 2.45 + i * 0.75, w: rw - 0.44, h: 0.3, fontSize: 13, color: MUTED }));
    });
  bullets(s, ["Contamination sensitivity replicates: steep autoencoder and LOF collapse, gradual IF decline, IF first by 5% on both",
    "Absolute accuracy does not: the corrected flows are harder (autoencoder 0.90 → 0.69 clean)"], MX, 4.75, CW, 1.2, 14);
  callout(s, "So", "Claims about absolute accuracy depend on the dataset version; claims about contamination sensitivity do not.", 6.15, 0.65);
}

// ---------------- 13. Limitations ----------------
{
  const s = slide("Limitations we will report", "What these results can and cannot support",
    "Data: one 2017 lab capture in two versions; a contamination mix dominated by two DoS types; principled exclusions. Design: hyperparameters fixed in advance, and the follow-ups show two of them matter; LOF uses a subsample; one train/test split; every test attack type also appears in training.");
  const half = (CW - 0.3) / 2;
  sideCard(s, MX, 1.6, half, 4.35, "Data", [
    "2017 lab traffic, 25 simulated users, one network: limited external validity",
    "Both versions come from the same capture; no third dataset",
    "Natural attack mix is mostly DoS Hulk and DDoS, so a different mix masks different types",
    "Excluded: ~76k PortScan flows identical to benign; 9,144 \"Attempted\" flows; SQL injection is test-only"], 15);
  sideCard(s, MX + half + 0.3, 1.6, half, 4.35, "Design", [
    "Hyperparameters fixed, never tuned (no labels exist); LOF's k and IF's max_samples are shown to matter; the autoencoder's size was not varied",
    "LOF is fitted on a 20k subsample (10× fewer injected flows than the others)",
    "One train/test split; seeds vary training data and initialisation only",
    "Every test attack type also appears in training: never-seen attacks are not measured"], 15);
  callout(s, "Not claimed", "No detector is \"best\" in general. The ranking depends on contamination, and clean benchmarks overstate deep and density-based detectors.", 6.1, 0.7);
}

// ---------------- 14. What is left ----------------
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  s.addText("What is left", tb({ x: MX, y: 0.4, w: CW, h: 0.7, fontSize: 30, bold: true, color: WHITE }));
  s.addText("All three research questions are answered and the mechanism is confirmed; the remaining work hardens the evaluation and delivers the paper.",
    tb({ x: MX, y: 1.1, w: CW, h: 0.5, fontSize: 15, color: ICE }));
  const cols = [
    ["Rigour checks (next)", "~1.5 h compute", [
      ["Model-vs-model test", "IF vs AE vs LOF at each level, Holm-corrected (no new runs)"],
      ["Autoencoder sensitivity", "size and regularisation: does a smaller AE memorise less?"],
      ["Two more split seeds", "show the ranking flip is not tied to one split"]]],
    ["Week 6 deliverables", "required", [
      ["Paper", "turn RESULTS.md into the paper-style report"],
      ["Reproducibility pass", "clean re-run, then the public GitHub repository"],
      ["References", "complete the 2025 Mask-based NIDS citation"]]],
    ["Optional extensions", "if time allows", [
      ["Controls", "PCA-reconstruction baseline; clean vs contaminated calibration"],
      ["Finer grid", "0.1%, 0.5%, 2% to locate the crossover"],
      ["Scope", "follow-ups on corrected data; larger LOF fit; Streamlit demo"]]],
  ];
  const cw = (CW - 0.6) / 3;
  cols.forEach(([h, tag, items], i) => {
    const x = MX + i * (cw + 0.3), y = 1.9;
    s.addShape(pres.shapes.RECTANGLE, { x, y, w: cw, h: 4.55, fill: { color: "0B4479" }, line: { color: "0B4479" } });
    s.addText(h, tb({ x: x + 0.25, y: y + 0.2, w: cw - 0.5, h: 0.4, fontSize: 18, bold: true, color: WHITE }));
    s.addText(tag, tb({ x: x + 0.25, y: y + 0.62, w: cw - 0.5, h: 0.3, fontSize: 12, italic: true, color: MINT }));
    items.forEach(([t, d], k) => {
      const yy = y + 1.1 + k * 1.12;
      s.addShape(pres.shapes.OVAL, { x: x + 0.25, y: yy + 0.03, w: 0.36, h: 0.36, fill: { color: TEAL }, line: { color: TEAL } });
      s.addText(String(k + 1), tb({ x: x + 0.25, y: yy + 0.03, w: 0.36, h: 0.36, fontSize: 12, bold: true, color: WHITE, align: "center", valign: "middle" }));
      s.addText(t, tb({ x: x + 0.75, y: yy, w: cw - 1.0, h: 0.35, fontSize: 14.5, bold: true, color: WHITE }));
      s.addText(d, tb({ x: x + 0.75, y: yy + 0.36, w: cw - 1.0, h: 0.65, fontSize: 12.5, color: ICE }));
    });
  });
  s.addText("Known scope limits, reported rather than fixed: a third dataset (UNSW-NB15 / CSE-CIC-IDS2018) and a day-based split for never-seen attacks.",
    tb({ x: MX, y: 6.6, w: CW, h: 0.4, fontSize: 12.5, italic: true, color: MINT }));
  s.addNotes("Everything we set out to answer is answered, and the follow-ups confirmed the explanation. What is left: three rigour checks (a direct model-versus-model test with Holm correction, an autoencoder sensitivity check, and two more split seeds); the Week 6 deliverables (the paper, a reproducibility pass and the public repository, and completing one citation); and optional extensions if time allows.");
}

pres.writeFile({ fileName: path.join(__dirname, "Results_Mehta_Zacharia.pptx") }).then((f) => console.log("wrote", f));
