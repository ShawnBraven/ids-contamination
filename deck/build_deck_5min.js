// Five-minute progress update. Run from deck/: node build_deck_5min.js
// Seven slides, one message each: progress, collapse, ranking, mechanism,
// thresholds, research questions, takeaway. Speaker notes come from script_5min.json, the same
// file build_script_docx.py turns into the printed script, so the two never
// drift apart. Chart values are copied from results/tables/summary_mean.csv
// and results/tables/per_attack.csv (mean of 5 seeds).
const pptxgen = require("pptxgenjs");
const path = require("path");

const SCRIPT = require("./script_5min.json");
const notes = (n) => {
  const s = SCRIPT.slides.find((x) => x.n === n);
  return `[${s.time}]  ${s.text}`;
};

// Proposal deck palette, so the update reads as the sequel to the proposal.
const NAVY = "003466", TEAL = "0F8B8D", ORANGE = "D9622B", INK = "1E293B", MUTED = "5B6675",
  CARD = "F1F4F7", TEAL_LT = "E3F2F2", WHITE = "FFFFFF", ICE = "A9C1DC", MINT = "7FC8C9";
// Data series: the validated categorical slots used in every results figure,
// so a model has the same colour here as in results/figures.
const S_IF = "2A78D6", S_AE = "EB6834", S_LOF = "1BAF7A", S_4 = "EDA100";
const FONT = "Calibri";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.author = "Aditya Mehta, Joshua Zacharia";
pres.title = "Progress update: contamination robustness of unsupervised intrusion detection";
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };

pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: WHITE },
  objects: [{ text: { text: "Mehta & Zacharia  |  NAU SICCS  |  CS 572 progress update",
    options: { x: 0.5, y: 7.05, w: 8, h: 0.3, fontFace: FONT, fontSize: 9, color: "8A94A3", margin: 0 } } }],
  slideNumber: { x: 12.33, y: 7.05, w: 0.5, h: 0.3, fontFace: FONT, fontSize: 9, color: "8A94A3", align: "right" },
});

const W = 13.333, MX = 0.5, CW = W - 2 * MX;
const tb = (o) => ({ fontFace: FONT, margin: 0, isTextBox: true, valign: "top", ...o });

function title(s, t, sub) {
  s.addText(t, tb({ x: MX, y: 0.32, w: CW, h: 0.75, fontSize: 30, bold: true, color: NAVY, fit: "shrink" }));
  if (sub) s.addText(sub, tb({ x: MX, y: 1.05, w: CW, h: 0.4, fontSize: 16, color: TEAL }));
}
const card = (s, x, y, w, h, fill = CARD) =>
  s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill } });
function callout(s, label, text, y, h = 0.7, x = MX, w = CW) {
  card(s, x, y, w, h, TEAL_LT);
  s.addText([{ text: label + "   ", options: { bold: true, color: TEAL } }, { text, options: { color: INK } }],
    tb({ x: x + 0.22, y, w: w - 0.44, h, fontSize: 15, valign: "middle" }));
}
function numbered(s, x, y, n, head, body, w, color = TEAL, textColor = INK, size = 14) {
  s.addShape(pres.shapes.OVAL, { x, y, w: 0.45, h: 0.45, fill: { color }, line: { color } });
  s.addText(String(n), tb({ x, y, w: 0.45, h: 0.45, fontSize: 15, bold: true, color: WHITE, align: "center", valign: "middle" }));
  s.addText([{ text: head + (body ? ": " : ""), options: { bold: true } }, { text: body || "" }],
    tb({ x: x + 0.62, y: y - 0.02, w: w - 0.62, h: 1.2, fontSize: size, color: textColor }));
}

// Shared chart frame: quiet axes, light grid, same label styling on every chart.
const chartBase = {
  catAxisLabelColor: MUTED, valAxisLabelColor: MUTED, catAxisLabelFontFace: FONT, valAxisLabelFontFace: FONT,
  catAxisLabelFontSize: 13, valAxisLabelFontSize: 12, valGridLine: { color: "E4E3DF", size: 0.75 },
  catGridLine: { style: "none" }, showLegend: true, legendPos: "t", legendFontSize: 13, legendFontFace: FONT,
  legendColor: INK, catAxisLineColor: "8A94A3", valAxisLineShow: false, showTitle: false,
  valAxisTitleColor: MUTED, valAxisTitleFontSize: 12, catAxisTitleColor: MUTED, catAxisTitleFontSize: 12,
  valAxisTitleFontFace: FONT, catAxisTitleFontFace: FONT,
};
const LEVELS = ["0%", "1%", "5%", "10%"];
const DATASETS = ["CIC-IDS2017", "CIC-IDS2017 (corrected)", "UNSW-NB15", "CSE-CIC-IDS2018"];

// ---------- 1. Title + progress ----------
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  s.addImage({ path: path.join(__dirname, "network_bg.png"), x: 6.14, y: 0, w: 7.4, h: 7.5, transparency: 10 });
  s.addText("CS 572  —  Progress Update  ·  11/12/2026", tb({ x: MX, y: 0.6, w: 6, h: 0.3, fontSize: 13, color: ICE }));
  s.addText([{ text: "Unsupervised Network Intrusion Detection: ", options: { color: WHITE } },
    { text: "What Contaminated Training Data Does", options: { color: MINT } }],
    tb({ x: MX, y: 1.1, w: 6.0, h: 2.5, fontSize: 34, bold: true }));
  s.addText("Aditya Mehta   ·   Joshua Zacharia   ·   NAU SICCS", tb({ x: MX, y: 3.55, w: 6, h: 0.4, fontSize: 15, bold: true, color: WHITE }));
  s.addText("Since the proposal: Weeks 1–5 done, on schedule", tb({ x: MX, y: 4.45, w: 6, h: 0.35, fontSize: 15, bold: true, color: MINT }));
  const stats = [["426", "training runs"], ["3", "detectors\n(+ LOF)"], ["4", "datasets\n(3 added)"], ["3.3M", "test flows,\nleakage-checked"]];
  const sw = 6.2 / 4;
  stats.forEach(([b, t], i) => {
    const x = MX + i * sw;
    s.addText(b, tb({ x, y: 4.95, w: sw - 0.1, h: 0.6, fontSize: 32, bold: true, color: i === 0 ? "F0A57A" : WHITE }));
    s.addText(t, tb({ x, y: 5.6, w: sw - 0.1, h: 0.6, fontSize: 12, color: ICE }));
  });
  s.addText("Week 6 next: paper", tb({ x: MX, y: 6.45, w: 6, h: 0.3, fontSize: 12, italic: true, color: ICE }));
  s.addNotes(notes(1));
}

// ---------- 2. The collapse is universal ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "1% contamination breaks the best detectors, on every dataset",
    "Share of clean-data PR-AUC lost when 1% of the training data is attacks · mean of 5 seeds");
  s.addChart(pres.charts.BAR, [
    { name: "Autoencoder", labels: DATASETS, values: [0.397, 0.424, 0.309, 0.391] },
    { name: "LOF", labels: DATASETS, values: [0.703, 0.692, 0.346, 0.509] },
    { name: "Isolation Forest", labels: DATASETS, values: [0.006, 0.045, 0.002, 0.096] },
  ], { ...chartBase, x: MX, y: 1.55, w: CW, h: 4.5, barDir: "col", barGrouping: "clustered", barGapWidthPct: 45,
    chartColors: [S_AE, S_LOF, S_IF], valAxisMinVal: 0, valAxisMaxVal: 0.8, valAxisMajorUnit: 0.2,
    valAxisLabelFormatCode: "0%", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0%",
    dataLabelColor: INK, dataLabelFontSize: 12, dataLabelFontFace: FONT, showValAxisTitle: true,
    valAxisTitle: "PR-AUC lost at 1% contamination",
    altText: "Bar chart: at 1% contamination the autoencoder loses 31 to 42% and LOF 35 to 70% of its clean PR-AUC on all four datasets, while Isolation Forest loses under 10%." });
  callout(s, "Finding", "Autoencoder −31 to −42%, LOF −35 to −70%, Isolation Forest under −10%, on all four datasets. One percent of hidden attacks is enough.", 6.2, 0.65);
  s.addNotes(notes(2));
}

// ---------- 3. The ranking flips, with one instructive exception ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "The ranking flips on three of four datasets; the exception explains why",
    "Best detector by PR-AUC on clean training data vs 10% contamination · mean of 5 seeds");
  const rows = [
    ["CIC-IDS2017", "Autoencoder 0.90", "Isolation Forest 0.34", true],
    ["CIC-IDS2017 (corrected)", "LOF 0.76", "Isolation Forest 0.26", true],
    ["UNSW-NB15 (independent lab)", "Autoencoder 0.52", "Isolation Forest 0.27", true],
    ["CSE-CIC-IDS2018", "LOF 0.82", "LOF 0.29 (all below chance 0.34)", false],
  ];
  const lw = 7.6, y0 = 1.65, rh = 0.88;
  s.addText("Dataset", tb({ x: MX + 0.2, y: y0, w: 2.9, h: 0.3, fontSize: 13, bold: true, color: MUTED }));
  s.addText("Best, clean", tb({ x: MX + 3.1, y: y0, w: 2.0, h: 0.3, fontSize: 13, bold: true, color: MUTED }));
  s.addText("Best at 10%", tb({ x: MX + 5.25, y: y0, w: 2.3, h: 0.3, fontSize: 13, bold: true, color: MUTED }));
  rows.forEach(([d, a, b, flips], i) => {
    const y = y0 + 0.4 + i * rh;
    card(s, MX, y, lw, rh - 0.12, flips ? CARD : "FBE9E1");
    s.addText(d, tb({ x: MX + 0.2, y, w: 2.85, h: rh - 0.12, fontSize: 14, bold: true, color: INK, valign: "middle" }));
    s.addText(a, tb({ x: MX + 3.1, y, w: 1.95, h: rh - 0.12, fontSize: 14, color: INK, valign: "middle" }));
    s.addText("→", tb({ x: MX + 4.85, y, w: 0.35, h: rh - 0.12, fontSize: 18, color: MUTED, valign: "middle" }));
    s.addText(b, tb({ x: MX + 5.25, y, w: 2.25, h: rh - 0.12, fontSize: 14, bold: true,
      color: flips ? S_IF : ORANGE, valign: "middle" }));
  });
  const rx = MX + lw + 0.35, rw = W - MX - rx;
  const cardTop = y0 + 0.4, cardH = 4 * rh - 0.12;  // spans exactly the four dataset rows
  card(s, rx, cardTop, rw, cardH);
  s.addText("The exception: CSE-CIC-IDS2018", tb({ x: rx + 0.22, y: cardTop + 0.2, w: rw - 0.44, h: 0.35, fontSize: 15, bold: true, color: NAVY }));
  s.addText([
    { text: "One attack, DoS Hulk, is ", options: {} }, { text: "80% of what leaks into training", options: { bold: true } },
    { text: " and 91% of the test attacks.", options: { breakLine: true } },
    { text: " ", options: { breakLine: true } },
    { text: "With ~16,000 Hulk flows in training, even Isolation Forest learns it as normal: ", options: {} },
    { text: "Hulk 0.61 → 0.14 ROC-AUC.", options: { bold: true } },
  ], tb({ x: rx + 0.22, y: cardTop + 0.6, w: rw - 0.44, h: cardH - 0.8, fontSize: 15, color: INK, valign: "middle" }));
  callout(s, "Finding", "Isolation Forest is more robust, but only while no single attack type dominates the contamination.", 6.2, 0.65);
  s.addNotes(notes(3));
}

// ---------- 4. Mechanism ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Why: whatever leaks into training becomes \"normal\"",
    "LOF detection of four attack types (ROC-AUC vs benign; 0.5 = chance) · CIC-IDS2017");
  s.addChart(pres.charts.LINE, [
    { name: "DoS Hulk (common)", labels: LEVELS, values: [0.969, 0.501, 0.606, 0.612] },
    { name: "DDoS (common)", labels: LEVELS, values: [0.822, 0.429, 0.382, 0.428] },
    { name: "FTP-Patator (rare)", labels: LEVELS, values: [0.897, 0.799, 0.639, 0.229] },
    { name: "XSS (very rare)", labels: LEVELS, values: [0.976, 0.974, 0.971, 0.953] },
  ], { ...chartBase, x: MX, y: 1.55, w: 7.6, h: 4.45, chartColors: [S_IF, S_AE, S_LOF, S_4], lineSize: 3,
    lineDataSymbol: "circle", lineDataSymbolSize: 10, valAxisMinVal: 0, valAxisMaxVal: 1, valAxisMajorUnit: 0.2,
    valAxisLabelFormatCode: "0.0", showValAxisTitle: true, valAxisTitle: "ROC-AUC",
    showCatAxisTitle: true, catAxisTitle: "Contamination", legendFontSize: 12,
    altText: "Line chart: LOF loses DoS Hulk and DDoS at 1% contamination, loses rare FTP-Patator only at 10%, and keeps very rare XSS at 0.95." });
  const rx = 8.45, rw = W - MX - rx;
  s.addText("Confirmed by 3 follow-up tests (150 runs)", tb({ x: rx, y: 1.6, w: rw, h: 0.35, fontSize: 15, bold: true, color: NAVY }));
  [["Inject one type at a time", "only that type is masked: LOF −0.37 to −0.46, every other type within ±0.02"],
    ["Vary LOF's k", "masking starts later with larger k: k = 100 holds 0.55 PR-AUC at 1% vs 0.24 at k = 20"],
    ["Vary IF's sample size", "small samples drive its robustness, which is why one huge attack type can still overwhelm it"],
  ].forEach(([h, t], i) => numbered(s, rx, 2.1 + i * 1.3, i + 1, h, t, rw, TEAL, INK, 13.5));
  callout(s, "Mechanism", "Once dozens of one attack type are in training they form a dense \"normal\" cluster. LOF and the autoencoder learn it quickly; Isolation Forest only when it is large.", 6.15, 0.7);
  s.addNotes(notes(4));
}

// ---------- 5. Thresholds ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Label-free thresholds: percentiles hold, MAD does not",
    "False-positive rate on the test set at 10% contamination · CIC-IDS2017");
  s.addChart(pres.charts.BAR, [
    { name: "99th percentile", labels: ["Isolation Forest", "Autoencoder", "LOF"], values: [0.0105, 0.0093, 0.0109] },
    { name: "median + 3·MAD", labels: ["Isolation Forest", "Autoencoder", "LOF"], values: [0.0, 0.125, 0.1344] },
  ], { ...chartBase, x: MX, y: 1.55, w: 7.0, h: 4.4, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60,
    chartColors: [S_IF, S_AE], valAxisMinVal: 0, valAxisMaxVal: 0.16, valAxisMajorUnit: 0.04,
    valAxisLabelFormatCode: "0%", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0%",
    dataLabelColor: INK, dataLabelFontSize: 13, dataLabelFontFace: FONT, showValAxisTitle: true,
    valAxisTitle: "False-positive rate (benign flows flagged)",
    altText: "Bar chart: the 99th-percentile rule flags about 1% of benign flows for all three detectors; median plus 3 MAD flags 0% for Isolation Forest and 12.5% and 13.4% for the autoencoder and LOF." });
  const rx = 7.85, rw = W - MX - rx;
  [["Percentile rule: predictable", "False alarms stay at ~1% for every detector at every contamination level. Contamination costs recall instead: the autoencoder catches 58% of attacks on clean data, 6% at 1%."],
    ["MAD rule: not comparable", "13% false alarms for the autoencoder and LOF, which nobody could triage; 0% for Isolation Forest, because it never fires at all."],
  ].forEach(([h, t], i) => {
    const y = 1.6 + i * 2.1;
    card(s, rx, y, rw, 1.9);
    s.addText(h, tb({ x: rx + 0.22, y: y + 0.15, w: rw - 0.44, h: 0.35, fontSize: 16, bold: true, color: NAVY }));
    s.addText(t, tb({ x: rx + 0.22, y: y + 0.55, w: rw - 0.44, h: 1.3, fontSize: 14, color: INK }));
  });
  callout(s, "Lesson", "Threshold choice matters as much as model choice: Isolation Forest F1 is 0.03 at p99, 0.62 at p90.", 6.15, 0.65);
  s.addNotes(notes(5));
}

// ---------- 6. Research questions: answered so far, and what could change them ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Research questions: answered so far, and what could change them",
    "Each answer is only as strong as the test that could overturn it");
  const hy = 1.6;
  [["Research question", MX + 0.2], ["Answer so far", MX + 4.35], ["Future step that could change it", MX + 8.5]]
    .forEach(([h, x]) => s.addText(h, tb({ x, y: hy, w: 3.8, h: 0.3, fontSize: 13, bold: true, color: MUTED })));
  const rqs = [
    ["RQ1", "How does performance change as contamination rises?", "Answered", TEAL,
      "It collapses at just 1% on all 4 datasets: the autoencoder loses up to 42% and LOF up to 70% of its accuracy.",
      "Full CSE-CIC-IDS2018 (~65M flows) and a day-based split with never-seen attacks could change how large the effect is."],
    ["RQ2", "Do Isolation Forest and the autoencoder respond differently?", "Answered, conditional", ORANGE,
      "Yes: the ranking flips on 3 of 4 datasets, but Isolation Forest is more robust only while no single attack type dominates.",
      "A dominance test (vary one type's share) and an autoencoder size check could move where the ranking flips."],
    ["RQ3", "How do label-free thresholds affect false alarms?", "Answered", TEAL,
      "Percentile rules keep false alarms between 0.4% and 1.3% on all 4 datasets; MAD ranges from 0% to 25% by model.",
      "Calibrating on clean data would show how much of the recall loss is the threshold rather than the model."],
  ];
  const y0 = hy + 0.4, rh = 1.42;
  rqs.forEach(([id, q, status, col, ans, change], i) => {
    const y = y0 + i * (rh + 0.12);
    card(s, MX, y, 8.0, rh);
    card(s, MX + 8.3, y, CW - 8.3, rh, TEAL_LT);
    s.addText([{ text: id + "  ", options: { color: NAVY } }, { text: q, options: { color: INK } }],
      tb({ x: MX + 0.2, y: y + 0.12, w: 3.9, h: 0.8, fontSize: 14, bold: true }));
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: MX + 0.2, y: y + rh - 0.5, w: 1.95, h: 0.36, rectRadius: 0.18,
      fill: { color: col }, line: { color: col } });
    s.addText(status, tb({ x: MX + 0.2, y: y + rh - 0.5, w: 1.95, h: 0.36, fontSize: 11.5, bold: true, color: WHITE,
      align: "center", valign: "middle" }));
    s.addText(ans, tb({ x: MX + 4.35, y: y + 0.1, w: 3.5, h: rh - 0.2, fontSize: 13.5, color: INK, valign: "middle" }));
    s.addText(change, tb({ x: MX + 8.5, y: y + 0.1, w: CW - 8.7, h: rh - 0.2, fontSize: 13.5, color: INK, valign: "middle" }));
  });
  s.addNotes(notes(6));
}

// ---------- 7. Takeaway + what is left ----------
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  s.addText("Takeaway", tb({ x: MX, y: 0.45, w: 6, h: 0.35, fontSize: 14, bold: true, color: MINT }));
  s.addText("Contamination breaks deep and density-based detectors on every dataset. Isolation Forest is more robust, but only while no single attack type dominates, and the threshold rule matters as much as the model.",
    tb({ x: MX, y: 0.82, w: CW, h: 1.3, fontSize: 22, bold: true, color: WHITE }));
  s.addText("What is left", tb({ x: MX, y: 2.3, w: 6, h: 0.35, fontSize: 14, bold: true, color: MINT }));
  const cols = [
    ["Rigour checks (next)", ["Model-vs-model test, Holm-corrected", "Autoencoder size / regularisation", "Two more train/test split seeds"]],
    ["Week 6 deliverables", ["Paper (results already written up)", "Clean re-run + public GitHub repo", "Final presentation"]],
    ["Data & extras", ["CSE-CIC-IDS2018 on all ~65M flows", "Finer grid: 0.1%, 0.5%, 2%", "Optional: PCA baseline, demo"]],
  ];
  const cw = (CW - 0.6) / 3;
  cols.forEach(([h, items], i) => {
    const x = MX + i * (cw + 0.3), y = 2.75;
    s.addShape(pres.shapes.RECTANGLE, { x, y, w: cw, h: 3.2, fill: { color: "0B4479" }, line: { color: "0B4479" } });
    s.addText(h, tb({ x: x + 0.25, y: y + 0.2, w: cw - 0.5, h: 0.4, fontSize: 17, bold: true, color: WHITE }));
    items.forEach((t, k) => {
      const yy = y + 0.85 + k * 0.75;
      s.addShape(pres.shapes.OVAL, { x: x + 0.25, y: yy + 0.02, w: 0.36, h: 0.36, fill: { color: TEAL }, line: { color: TEAL } });
      s.addText(String(k + 1), tb({ x: x + 0.25, y: yy + 0.02, w: 0.36, h: 0.36, fontSize: 12, bold: true, color: WHITE, align: "center", valign: "middle" }));
      s.addText(t, tb({ x: x + 0.75, y: yy, w: cw - 1.0, h: 0.6, fontSize: 14.5, color: ICE }));
    });
  });
  s.addText("Questions?", tb({ x: MX, y: 6.3, w: CW, h: 0.45, fontSize: 16, italic: true, color: MINT }));
  s.addNotes(notes(7));
}

pres.writeFile({ fileName: path.join(__dirname, "Update_5min_Mehta_Zacharia.pptx") }).then((f) => console.log("wrote", f));
