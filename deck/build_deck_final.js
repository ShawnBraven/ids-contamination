// Final 15-minute presentation. Run from deck/: node build_deck_final.js
// Sixteen slides: problem and questions, datasets, method, RQ1 (two), RQ2,
// mechanism, overfitting (two), RQ3, what the benchmarks hide, scorecard,
// conclusions, limitations, and what was delivered vs extra credit.
// Extra-credit slides carry a tag (see tag()). Speaker notes come from
// script_final.json; the overfitting slides read overfit_summary.csv.
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");

const SCRIPT = require("./script_final.json");
// Every chart and table value, computed from results/ by scripts/deck_data.py.
const D = require("./deck_data.json");
const MNAME = { autoencoder: "Autoencoder", lof: "LOF", ocsvm: "One-Class SVM", kmeans: "k-means",
  isolation_forest: "Isolation Forest", hbos: "HBOS", ecod: "ECOD" };
const fmtM = (n) => `${(n / 1e6).toFixed(2).replace(/0$/, "")}M flows`;
const fmtR = (r) => `${(r * 100).toFixed(r < 0.1 || r > 0.3 ? (r > 0.3 ? 0 : 1) : 1)}% attack`;
const notes = (n) => {
  const s = SCRIPT.slides.find((x) => x.n === n);
  return `[${s.time}]  ${s.text}`;
};

const NAVY = "003466", TEAL = "0F8B8D", ORANGE = "D9622B", INK = "1E293B", MUTED = "5B6675",
  CARD = "F1F4F7", TEAL_LT = "E3F2F2", WHITE = "FFFFFF", ICE = "A9C1DC", MINT = "7FC8C9";
// The seven validated categorical slots from scripts/analyze.py MODEL_STYLE,
// so each detector has the same colour here as in results/figures.
const S_IF = "2A78D6", S_AE = "EB6834", S_LOF = "1BAF7A", S_KM = "EDA100", S_SVM = "E87BA4",
  S_ECOD = "008300", S_HBOS = "6250D6";
// Contamination is ordered: one sequential hue, light to dark.
const L0 = "86B6EF", L1 = "2A78D6", L10 = "0D366B";
const FONT = "Calibri";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.author = "Aditya Mehta, Joshua Zacharia";
pres.title = "Unsupervised network intrusion detection: what contaminated training data does";
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };

pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: WHITE },
  objects: [{ text: { text: "Mehta & Zacharia  |  NAU SICCS  |  CS 572 final presentation",
    options: { x: 0.5, y: 7.05, w: 8, h: 0.3, fontFace: FONT, fontSize: 11, color: "8A94A3", margin: 0 } } }],
  slideNumber: { x: 12.33, y: 7.05, w: 0.5, h: 0.3, fontFace: FONT, fontSize: 11, color: "8A94A3", align: "right" },
});

const W = 13.333, MX = 0.5, CW = W - 2 * MX;
const tb = (o) => ({ fontFace: FONT, margin: 0, isTextBox: true, valign: "top", ...o });

function title(s, t, sub) {
  s.addText(t, tb({ x: MX, y: 0.32, w: CW, h: 0.75, fontSize: 30, bold: true, color: NAVY, fit: "shrink" }));
  if (sub) s.addText(sub, tb({ x: MX, y: 1.05, w: CW, h: 0.4, fontSize: 16, color: TEAL }));
}
// Extra-credit marker, top right above the title: which review item a slide's
// content comes from. Same orange pills as the closing deliverables slide.
const EC = { models: "More detectors", grid: "Finer grid", overfit: "Overfitting" };
function tag(s, ...keys) {
  const w = 1.95, gap = 0.1;
  let x = W - MX - keys.length * w - (keys.length - 1) * gap - 1.55;
  s.addText("EXTRA CREDIT", tb({ x, y: 0.06, w: 1.45, h: 0.3, fontSize: 11, bold: true, color: ORANGE, valign: "middle", charSpacing: 1 }));
  x += 1.55;
  keys.forEach((k) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 0.06, w, h: 0.3, rectRadius: 0.15, fill: { color: "FBE9E1" }, line: { color: ORANGE, width: 0.75 } });
    s.addText(EC[k], tb({ x, y: 0.06, w, h: 0.3, fontSize: 12, bold: true, color: ORANGE, align: "center", valign: "middle" }));
    x += w + gap;
  });
}
const card = (s, x, y, w, h, fill = CARD) =>
  s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill } });
function callout(s, label, text, y = 6.2, h = 0.65, x = MX, w = CW) {
  card(s, x, y, w, h, TEAL_LT);
  s.addText([{ text: label + "   ", options: { bold: true, color: TEAL } }, { text, options: { color: INK } }],
    tb({ x: x + 0.22, y, w: w - 0.44, h, fontSize: 15, valign: "middle" }));
}
function sideCard(s, x, y, w, h, head, body, size = 15) {
  card(s, x, y, w, h);
  s.addText(head, tb({ x: x + 0.22, y: y + 0.15, w: w - 0.44, h: 0.35, fontSize: 15, bold: true, color: NAVY }));
  s.addText(body, tb({ x: x + 0.22, y: y + 0.55, w: w - 0.44, h: h - 0.65, fontSize: size, color: INK }));
}
function numbered(s, x, y, n, head, body, w, size = 15, color = TEAL, textColor = INK) {
  s.addShape(pres.shapes.OVAL, { x, y, w: 0.45, h: 0.45, fill: { color }, line: { color } });
  s.addText(String(n), tb({ x, y, w: 0.45, h: 0.45, fontSize: 15, bold: true, color: WHITE, align: "center", valign: "middle" }));
  s.addText([{ text: head + (body ? ": " : ""), options: { bold: true } }, { text: body || "" }],
    tb({ x: x + 0.62, y: y - 0.02, w: w - 0.62, h: 1.1, fontSize: size, color: textColor }));
}

const chartBase = {
  catAxisLabelColor: MUTED, valAxisLabelColor: MUTED, catAxisLabelFontFace: FONT, valAxisLabelFontFace: FONT,
  catAxisLabelFontSize: 14.5, valAxisLabelFontSize: 14, valGridLine: { color: "E4E3DF", size: 0.75 },
  catGridLine: { style: "none" }, showLegend: true, legendPos: "t", legendFontSize: 14, legendFontFace: FONT,
  legendColor: INK, catAxisLineColor: "8A94A3", valAxisLineShow: false, showTitle: false,
  valAxisTitleColor: MUTED, valAxisTitleFontSize: 14, catAxisTitleColor: MUTED, catAxisTitleFontSize: 14,
  valAxisTitleFontFace: FONT, catAxisTitleFontFace: FONT,
};
const lineOpts = { lineSize: 2.5, lineDataSymbol: "circle", lineDataSymbolSize: 9, valAxisMinVal: 0,
  valAxisLabelFormatCode: "0.0", showValAxisTitle: true, valAxisTitle: "PR-AUC" };

// ---------- 1. Title ----------
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  s.addImage({ path: path.join(__dirname, "network_bg.png"), x: 6.14, y: 0, w: 7.4, h: 7.5, transparency: 10 });
  s.addText("CS 572  —  Final Presentation", tb({ x: MX, y: 0.6, w: 6, h: 0.3, fontSize: 14.5, color: ICE }));
  s.addText([{ text: "Unsupervised Network Intrusion Detection: ", options: { color: WHITE } },
    { text: "What Contaminated Training Data Does", options: { color: MINT } }],
    tb({ x: MX, y: 1.1, w: 6.0, h: 2.5, fontSize: 34, bold: true }));
  s.addText("Aditya Mehta   ·   Joshua Zacharia   ·   NAU SICCS", tb({ x: MX, y: 3.75, w: 6, h: 0.4, fontSize: 15, bold: true, color: WHITE }));
  // Run count is read from the result files, so it is always the real total.
  const R = path.join(__dirname, "..", "results");
  const lines = (f) => fs.existsSync(f) ? new Set(fs.readFileSync(f, "utf8").trim().split("\n").filter(Boolean)
    .map((l) => { const r = JSON.parse(l); return r.key || `${r.dataset}|${r.model}|${r.contamination}|${r.seed}|${r.variant || ""}|${r.k || ""}|${r.max_samples || ""}|${r.inject || ""}`; })).size : 0;
  const files = [...["original", "corrected", "unsw", "cse2018", "unsw_ttl"].map((d) => path.join(R, `runs_${d}.jsonl`)),
    ...fs.readdirSync(path.join(R, "ablations")).filter((f) => f.endsWith(".jsonl")).map((f) => path.join(R, "ablations", f)),
    ...fs.readdirSync(path.join(R, "overfit")).filter((f) => f.endsWith(".jsonl")).map((f) => path.join(R, "overfit", f))];
  const nRuns = files.reduce((a, f) => a + lines(f), 0);
  const stats = [[nRuns.toLocaleString("en-US"), "training runs"], ["7", "detectors,\n5 families"], ["4", "public\ndatasets"], ["3.3M", "test flows,\nleakage-checked"]];
  const sw = 6.2 / 4;
  stats.forEach(([b, t], i) => {
    const x = MX + i * sw;
    s.addText(b, tb({ x, y: 4.95, w: sw - 0.1, h: 0.6, fontSize: 32, bold: true, color: i === 0 ? "F0A57A" : WHITE }));
    s.addText(t, tb({ x, y: 5.6, w: sw - 0.1, h: 0.6, fontSize: 14, color: ICE }));
  });
  s.addNotes(notes(1));
}

// ---------- 2. Problem and questions ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "The problem: detectors trust training data nobody can check",
    "An unsupervised detector learns \"normal\" from unlabeled traffic, which may already hold attacks nobody noticed");
  const rq = [["RQ1", "How does detection change as the share of hidden attacks in training rises?"],
    ["RQ2", "Do detectors respond differently, and does that change which one to choose?"],
    ["RQ3", "How do label-free alarm thresholds behave when fitted on contaminated data?"],
    ["Review", "More detectors, a finer grid, and: do the models overfit to the hidden attacks?"]];
  rq.forEach(([id, q], i) => {
    const y = 1.75 + i * 1.08;
    card(s, MX, y, CW, 0.9, i === 3 ? TEAL_LT : CARD);
    s.addText(id, tb({ x: MX + 0.3, y, w: 1.4, h: 0.9, fontSize: 21, bold: true, color: i === 3 ? TEAL : NAVY, valign: "middle" }));
    s.addText(q, tb({ x: MX + 1.8, y, w: CW - 2.1, h: 0.9, fontSize: 18, color: INK, valign: "middle" }));
  });
  callout(s, "Setting", "No labels anywhere in training or thresholding: only what a real unsupervised user would have.");
  s.addNotes(notes(2));
}

// ---------- 3. Datasets ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Four public datasets, audited before use",
    "Flows after cleaning · share of attacks in each fixed test set");
  const ds = [["CIC-IDS2017", "original", "Canadian Inst. for Cybersecurity, 2017"],
    ["CIC-IDS2017 corrected", "corrected", "Engelen et al. fixes: TCP termination, labels"],
    ["UNSW-NB15", "unsw", "Different lab, generator and attacks"],
    ["CSE-CIC-IDS2018", "cse2018", "94 whole 5-minute blocks sampled from ~63M"]]
    .map(([n, k, d]) => [n, fmtM(D.datasets[k].flows), fmtR(D.datasets[k].test_rate), d]);
  ds.forEach(([n, f, a, d], i) => {
    const y = 1.6 + i * 1.08;
    card(s, MX, y, 7.3, 0.92);
    s.addText(n, tb({ x: MX + 0.2, y: y + 0.1, w: 3.2, h: 0.35, fontSize: 15, bold: true, color: NAVY }));
    s.addText(d, tb({ x: MX + 0.2, y: y + 0.48, w: 4.0, h: 0.35, fontSize: 14, color: MUTED }));
    s.addText(f, tb({ x: MX + 4.4, y, w: 1.5, h: 0.92, fontSize: 15, bold: true, color: INK, valign: "middle" }));
    s.addText(a, tb({ x: MX + 5.9, y, w: 1.3, h: 0.92, fontSize: 15, color: TEAL, bold: true, valign: "middle" }));
  });
  const rx = 8.1, rw = W - MX - rx;
  s.addText("Cleaning, in order", tb({ x: rx, y: 1.6, w: rw, h: 0.35, fontSize: 15, bold: true, color: NAVY }));
  [["Remove", "blank rows, exact duplicates, identical flows with conflicting labels"],
    ["Fix", "2017's 12-hour clock with no AM/PM"],
    ["Drop", "IPs, ports, timestamps: no memorising the attacker"],
    ["Flag", "UNSW's TTL shortcut (ROC-AUC 0.99 alone)"],
  ].forEach(([h, t], i) => numbered(s, rx, 2.1 + i * 0.98, i + 1, h, t, rw, 15));
  callout(s, "Record", "Every step and row count is in results/tables/features_and_cleaning.xlsx.");
  s.addNotes(notes(3));
}

// ---------- 4. Method ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  tag(s, "grid", "models");
  title(s, "One controlled experiment, repeated 1,120 times",
    "7 detectors × 8 contamination levels × 5 seeds × 4 datasets");
  const steps = [["Split by time", "Whole 5-minute blocks go to dev (70%) or test (30%): no attack burst crosses the split"],
    ["Build training set", "200,000 dev flows; replace a share of benign flows with attacks: 0, 0.1, 0.25, 0.5, 1, 2, 5, 10%"],
    ["Nest the sets", "The attacks at 1% are a subset of those at 2%: only the amount changes"],
    ["Train and score", "Fixed settings, never tuned on labels; every run scored on the same test set"]];
  steps.forEach(([h, t], i) => numbered(s, MX, 1.65 + i * 1.08, i + 1, h, t, 6.6, 15.5));
  const rx = 7.5, rw = W - MX - rx;
  card(s, rx, 1.6, rw, 4.4);
  s.addText("Seven detectors, five families", tb({ x: rx + 0.25, y: 1.75, w: rw - 0.5, h: 0.35, fontSize: 15, bold: true, color: NAVY }));
  const fam = [["Reconstruction", "Autoencoder", S_AE], ["Density", "LOF", S_LOF], ["Boundary", "One-Class SVM", S_SVM],
    ["Clustering", "k-means distance", S_KM], ["Isolation", "Isolation Forest", S_IF],
    ["Per-feature", "ECOD", S_ECOD], ["Per-feature", "HBOS", S_HBOS]];
  fam.forEach(([f, m, c], i) => {
    const y = 2.25 + i * 0.5;
    s.addShape(pres.shapes.OVAL, { x: rx + 0.3, y: y + 0.1, w: 0.2, h: 0.2, fill: { color: c }, line: { color: WHITE, width: 1.5 } });
    s.addText(m, tb({ x: rx + 0.65, y, w: 2.4, h: 0.4, fontSize: 14, bold: true, color: INK, valign: "middle" }));
    s.addText(f, tb({ x: rx + 3.1, y, w: rw - 3.3, h: 0.4, fontSize: 14.5, color: MUTED, valign: "middle" }));
  });
  callout(s, "Metric", "PR-AUC: how well attacks are ranked above benign flows. Chance = the test attack rate.");
  s.addNotes(notes(4));
}

// ---------- 5. RQ1 finer grid ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  tag(s, "grid","models");
  title(s, "RQ1: the damage starts far below 1%",
    "PR-AUC vs share of attacks hidden in training · CIC-IDS2017 · mean of 5 seeds");
  const LV = ["0%", "0.1%", "0.25%", "0.5%", "1%", "2%", "5%", "10%"];
  s.addChart(pres.charts.LINE, [
    ...["autoencoder", "lof", "ocsvm", "kmeans", "ecod", "hbos", "isolation_forest"]
      .map((m) => ({ name: MNAME[m], labels: LV, values: D.grid[m] })),
  ], { ...chartBase, ...lineOpts, x: MX, y: 1.55, w: 8.2, h: 4.5,
    chartColors: [S_AE, S_LOF, S_SVM, S_KM, S_ECOD, S_HBOS, S_IF],
    valAxisMaxVal: 1, valAxisMajorUnit: 0.2, showCatAxisTitle: true, catAxisTitle: "Contamination (not to scale)",
    altText: "Line chart of seven detectors over eight contamination levels. LOF falls from 0.77 to 0.36 by 0.5%; the autoencoder from 0.90 to 0.67; ECOD, HBOS and Isolation Forest stay nearly flat until 2%." });
  const rx = 9.0, rw = W - MX - rx;
  sideCard(s, rx, 1.6, rw, 1.45, "0.25% is enough for LOF", "500 attacks in 200,000 flows cost LOF a quarter of its score; at 1% it nears chance (0.23 vs 0.19).");
  sideCard(s, rx, 3.15, rw, 1.3, "Autoencoder: from step one", "−0.05 at 0.1%, −0.14 at 0.25%, −0.36 at 1%.");
  sideCard(s, rx, 4.55, rw, 1.5, "Per-feature hold longer", "Share of clean score kept at 2%: Isolation Forest 98%, HBOS 91%, ECOD 83%; LOF 35%.");
  callout(s, "Finding", "LOF and the autoencoder fall first, and are the two worst at 2% on all four datasets.");
  s.addNotes(notes(5));
}

// ---------- 6. RQ1 across datasets: heat table ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  tag(s, "models");
  title(s, "RQ1 on all four datasets: joint-shape models lose most",
    "Share of clean PR-AUC lost at 1% / 10% contamination · mean of 5 seeds");
  const DS = ["CIC-IDS2017", "Corrected", "UNSW-NB15", "CIC-IDS2018"];
  // [model, colour, [[loss1, loss10] per dataset in DS order]]
  const M = [["lof", S_LOF], ["autoencoder", S_AE], ["ocsvm", S_SVM], ["kmeans", S_KM], ["ecod", S_ECOD],
    ["hbos", S_HBOS], ["isolation_forest", S_IF]].map(([m, c]) => [MNAME[m], c, D.loss[m]]);
  // Sequential orange: more loss = darker. Text flips to white on the dark steps.
  const RAMP = ["FDF0E8", "F9D3BC", "F2AE87", "E8834F", "C95A24", "93390F"];
  const shade = (v) => RAMP[Math.min(RAMP.length - 1, Math.max(0, Math.floor(v / 0.14)))];
  const x0 = MX, y0 = 1.6, nameW = 2.3, cellW = (CW - nameW) / 8, rh = 0.53;
  DS.forEach((d, j) => {
    const x = x0 + nameW + j * 2 * cellW;
    s.addText(d, tb({ x, y: y0, w: 2 * cellW - 0.05, h: 0.3, fontSize: 14.5, bold: true, color: INK, align: "center" }));
    s.addText("1%", tb({ x, y: y0 + 0.3, w: cellW - 0.05, h: 0.25, fontSize: 13, color: MUTED, align: "center" }));
    s.addText("10%", tb({ x: x + cellW, y: y0 + 0.3, w: cellW - 0.05, h: 0.25, fontSize: 13, color: MUTED, align: "center" }));
  });
  M.forEach(([m, c, vals], i) => {
    const y = y0 + 0.65 + i * rh;
    s.addShape(pres.shapes.OVAL, { x: x0 + 0.05, y: y + 0.17, w: 0.2, h: 0.2, fill: { color: c }, line: { color: WHITE } });
    s.addText(m, tb({ x: x0 + 0.38, y, w: nameW - 0.4, h: rh - 0.04, fontSize: 14, bold: true, color: INK, valign: "middle" }));
    vals.forEach((v, j) => {
      [0, 1].forEach((k) => {
        const x = x0 + nameW + (2 * j + k) * cellW;
        if (!v) {
          s.addShape(pres.shapes.RECTANGLE, { x, y, w: cellW - 0.05, h: rh - 0.05, fill: { color: "E4E7EB" }, line: { color: WHITE } });
          if (k === 1) s.addText("inverted*", tb({ x: x - cellW, y, w: 2 * cellW - 0.05, h: rh - 0.05, fontSize: 13, italic: true, color: MUTED, align: "center", valign: "middle" }));
          return;
        }
        const val = v[k];
        s.addShape(pres.shapes.RECTANGLE, { x, y, w: cellW - 0.05, h: rh - 0.05, fill: { color: shade(val) }, line: { color: WHITE, width: 1.5 } });
        s.addText(`${Math.round(val * 100)}%`, tb({ x, y, w: cellW - 0.05, h: rh - 0.05, fontSize: 14.5, bold: true,
          color: val >= 0.56 ? WHITE : INK, align: "center", valign: "middle" }));
      });
    });
  });
  s.addText("* ECOD and One-Class SVM rank 2018's attacks below benign even on clean data (ROC-AUC 0.13–0.14), so a loss share is not meaningful.",
    tb({ x: MX, y: 5.92, w: CW, h: 0.28, fontSize: 13, italic: true, color: MUTED }));
  callout(s, "Finding", "LOF and the autoencoder lose 31–70% at just 1%. HBOS and Isolation Forest lose under 10% at 1% everywhere.", 6.25, 0.6);
  s.addNotes(notes(6));
}

// ---------- 7. RQ2 ranking ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  tag(s, "models");
  title(s, "RQ2: the best clean detector is not the best contaminated one",
    "Best detector by PR-AUC, clean vs 10% contamination · flips on 3 of 4 datasets · mean of 5 seeds");
  const rows = [["CIC-IDS2017", "original"], ["CIC-IDS2017 (corrected)", "corrected"], ["UNSW-NB15", "unsw"],
    ["CSE-CIC-IDS2018", "cse2018"]].map(([n, k]) => {
    const r = D.ranking[k], flips = r.clean[0] !== r.c10[0];
    const b = `${MNAME[r.c10[0]]} ${r.c10[1].toFixed(2)}` + (r.all_below_chance ? ` (all below chance ${r.chance.toFixed(2)})` : "");
    return [n, `${MNAME[r.clean[0]]} ${r.clean[1].toFixed(2)}`, b, flips];
  });
  const lw = 7.6, y0 = 1.65, rh = 0.88;
  s.addText("Dataset", tb({ x: MX + 0.2, y: y0, w: 2.9, h: 0.3, fontSize: 14.5, bold: true, color: MUTED }));
  s.addText("Best, clean", tb({ x: MX + 3.1, y: y0, w: 2.0, h: 0.3, fontSize: 14.5, bold: true, color: MUTED }));
  s.addText("Best at 10%", tb({ x: MX + 5.25, y: y0, w: 2.3, h: 0.3, fontSize: 14.5, bold: true, color: MUTED }));
  rows.forEach(([d, a, b, flips], i) => {
    const y = y0 + 0.4 + i * rh;
    card(s, MX, y, lw, rh - 0.12, flips ? CARD : "FBE9E1");
    s.addText(d, tb({ x: MX + 0.2, y, w: 2.85, h: rh - 0.12, fontSize: 14, bold: true, color: INK, valign: "middle" }));
    s.addText(a, tb({ x: MX + 3.1, y, w: 1.95, h: rh - 0.12, fontSize: 14, color: INK, valign: "middle" }));
    s.addText("→", tb({ x: MX + 4.85, y, w: 0.35, h: rh - 0.12, fontSize: 18, color: MUTED, valign: "middle" }));
    s.addText(b, tb({ x: MX + 5.25, y, w: 2.25, h: rh - 0.12, fontSize: 14, bold: true,
      color: flips ? S_ECOD : ORANGE, valign: "middle" }));
  });
  const rx = MX + lw + 0.35, rw = W - MX - rx, top = y0 + 0.4, h = 4 * rh - 0.12;
  card(s, rx, top, rw, h);
  s.addText("Why per-feature models likely hold up", tb({ x: rx + 0.22, y: top + 0.18, w: rw - 0.44, h: 0.35, fontSize: 15, bold: true, color: NAVY }));
  s.addText([
    { text: "ECOD and HBOS score each feature on its own. ", options: { bold: true } },
    { text: "A dense cluster of hidden attacks only nudges each one-dimensional tail.", options: { breakLine: true } },
    { text: " ", options: { breakLine: true } },
    { text: "Joint-shape models ", options: { bold: true } },
    { text: "(LOF, autoencoder, One-Class SVM, k-means) can learn the cluster itself as normal; injection tests confirm it for LOF and the autoencoder.", options: {} },
  ], tb({ x: rx + 0.22, y: top + 0.6, w: rw - 0.44, h: h - 0.75, fontSize: 14, color: INK, valign: "middle" }));
  callout(s, "Finding", "Choosing a detector on a clean benchmark picks the one that breaks first. 2018: one attack type dominates.");
  s.addNotes(notes(7));
}

// ---------- 8. Mechanism ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Why: whatever leaks into training becomes \"normal\"",
    "LOF detection of four attack types (ROC-AUC vs benign; 0.5 = chance) · CIC-IDS2017");
  const LEVELS = ["0%", "0.1%", "0.25%", "0.5%", "1%", "2%", "5%", "10%"];
  s.addChart(pres.charts.LINE, [
    { name: "DoS Hulk (common)", labels: LEVELS, values: D.mechanism["DoS Hulk"] },
    { name: "DDoS (common)", labels: LEVELS, values: D.mechanism["DDoS"] },
    { name: "FTP-Patator (rare)", labels: LEVELS, values: D.mechanism["FTP-Patator"] },
    { name: "XSS (very rare)", labels: LEVELS, values: D.mechanism["Web Attack - XSS"] },
  ], { ...chartBase, ...lineOpts, x: MX, y: 1.55, w: 7.6, h: 4.45, chartColors: [S_IF, S_AE, S_LOF, S_KM],
    lineSize: 3, lineDataSymbolSize: 10, valAxisMaxVal: 1, valAxisMajorUnit: 0.2, valAxisTitle: "ROC-AUC",
    showCatAxisTitle: true, catAxisTitle: "Contamination",
    altText: "Line chart: LOF loses DoS Hulk and DDoS at 1% contamination, loses rare FTP-Patator only at 10%, and keeps very rare XSS at 0.95." });
  const rx = 8.45, rw = W - MX - rx;
  const MC = D.mech, f2 = (v) => v.toFixed(2);
  s.addText(`Tested directly (${MC.runs.toLocaleString("en-US")} runs, 4 datasets)`, tb({ x: rx, y: 1.6, w: rw, h: 0.35, fontSize: 15, bold: true, color: NAVY }));
  [["Inject one type at a time", `it loses ${f2(MC.lof_own[0])}–${f2(MC.lof_own[1])} under LOF on the 3 CIC datasets; ${MC.others[0]}–${MC.others[1]}% of others stay within ±0.02`],
    ["Vary LOF's k", "masking starts when a type's count nears k, as predicted (3 of 4 datasets)"],
    ["UNSW-NB15 differs", `masking weaker (${f2(MC.unsw_lof_own)}) and not type-specific; IF, HBOS, ECOD lose ≤ ${f2(MC.robust_max)} everywhere`],
  ].forEach(([h, t], i) => numbered(s, rx, 2.1 + i * 1.3, i + 1, h, t, rw, 15));
  callout(s, "Mechanism", "On the CIC datasets masking is causal: a type becomes normal once enough copies are hidden in training.", 6.15, 0.7);
  s.addNotes(notes(8));
}

// ---------- 9-10. Overfitting: values read from results/tables/overfit_summary.csv ----------
// Each number is a mean over the datasets present of per-dataset means over
// seeds; nothing on these two slides is typed in by hand.
const OF = (() => {
  const f = path.join(__dirname, "..", "results", "tables", "overfit_summary.csv");
  if (!fs.existsSync(f)) return [];
  const lines = fs.readFileSync(f, "utf8").trim().split("\n");
  const head = lines[0].split(",");
  return lines.slice(1).map((l) => Object.fromEntries(l.split(",").map((v, i) => [head[i], isNaN(+v) || v === "" ? v : +v])));
})();
const OF_MODELS = [["autoencoder", "Autoencoder", "200 epochs"], ["lof", "LOF", "k = 5"], ["ocsvm", "One-Class SVM", "γ ×100"],
  ["kmeans", "k-means", "500 clusters"], ["isolation_forest", "Isolation Forest", "16k/tree"], ["hbos", "HBOS", "200 bins"],
  ["ecod", "ECOD", "no knob"]];
const ofMean = (m, col) => {
  const v = OF.filter((r) => r.model === m && r[col] !== "" && r[col] !== undefined).map((r) => r[col]);
  return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null;
};
const OFT = SCRIPT.overfit_text || {};
// "4 datasets × 5 seeds", or the true minimum when a seed was cut short.
const OF_N = (() => {
  const ds = new Set(OF.map((r) => r.dataset)), n = OF.map((r) => r.n_seeds);
  return `${ds.size} datasets × ${n.length ? Math.min(...n) : 0}${n.length && Math.max(...n) !== Math.min(...n) ? `–${Math.max(...n)}` : ""} seeds`;
})();
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  tag(s, "overfit");
  title(s, OFT.title8 || "Overfitting: fitting harder raises clean scores",
    `Test PR-AUC change, main-grid setting → most overfit setting · mean over ${OF_N}`);
  const ms = OF_MODELS.filter(([m]) => m !== "ecod");
  const series = [[0, "Clean (0%)", L0], [0.1, "10% hidden attacks", L10]].map(([c, name]) => ({
    name, labels: ms.map(([, n, k]) => `${({ "One-Class SVM": "OC-SVM", "Isolation Forest": "Iso. Forest" })[n] || n}\n(${k})`),
    values: ms.map(([m]) => { const a = ofMean(m, `pr_hi_${c}`), b = ofMean(m, `pr_def_${c}`); return a == null || b == null ? 0 : +(a - b).toFixed(2); }),
  }));
  s.addChart(pres.charts.BAR, series, { ...chartBase, x: MX, y: 1.55, w: 8.2, h: 4.5, barDir: "col", barGrouping: "clustered",
    barGapWidthPct: 50, chartColors: [L0, L10], valAxisLabelFormatCode: "+0.00;-0.00;0", showValue: true,
    dataLabelPosition: "outEnd", dataLabelFormatCode: "+0.00;-0.00;0", dataLabelColor: INK, dataLabelFontSize: 13,
    dataLabelFontFace: FONT, catAxisLabelFontSize: 12, showValAxisTitle: true, valAxisTitle: "Δ PR-AUC vs main-grid setting",
    altText: "Bar chart of the change in test PR-AUC when each detector is pushed to its most overfit setting, clean and at 10% contamination." });
  const rx = 9.0, rw = W - MX - rx;
  (OFT.cards8 || []).forEach(([h, t], i) => sideCard(s, rx, 1.6 + i * 1.5, rw, 1.4, h, t));
  callout(s, "Finding", OFT.finding8 || "");
  s.addNotes(notes(9));
}
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  tag(s, "overfit");
  title(s, OFT.title9 || "Do they memorise the hidden attacks?",
    `Memorisation gap (unseen minus seen attacks, ROC-AUC) at 10% contamination · ${OF_N}`);
  const series = [["def", "Main-grid setting", S_IF], ["hi", "Most overfit setting", ORANGE]].map(([tag, name]) => ({
    name, labels: OF_MODELS.map(([, n]) => ({ "Autoencoder": "Autoenc.", "One-Class SVM": "OC-SVM", "Isolation Forest": "Iso. Forest" })[n] || n),
    values: OF_MODELS.map(([m]) => { const v = ofMean(m, `mem_${tag}_0.1`); return v == null ? 0 : +v.toFixed(2); }),
  }));
  s.addChart(pres.charts.BAR, series, { ...chartBase, x: MX, y: 1.55, w: 8.2, h: 4.5, barDir: "col", barGrouping: "clustered",
    barGapWidthPct: 50, chartColors: [S_IF, ORANGE], valAxisLabelFormatCode: "+0.00;-0.00;0", showValue: true,
    dataLabelPosition: "outEnd", dataLabelFormatCode: "+0.00;-0.00;0", dataLabelColor: INK, dataLabelFontSize: 13,
    dataLabelFontFace: FONT, catAxisLabelFontSize: 13, showValAxisTitle: true, valAxisTitle: "Memorisation gap (0 = none)",
    altText: "Bar chart of the memorisation gap for each detector at its main-grid and most overfit settings, at 10% contamination." });
  const rx = 9.0, rw = W - MX - rx;
  (OFT.cards9 || []).forEach(([h, t], i) => sideCard(s, rx, 1.6 + i * 1.5, rw, 1.4, h, t));
  callout(s, "Finding", OFT.finding9 || "");
  s.addNotes(notes(10));
}

// ---------- 11. RQ3 thresholds ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  tag(s, "models");
  title(s, "RQ3: percentile thresholds hold, MAD does not",
    "False-positive rate on the test set at 10% contamination · CIC-IDS2017 · mean of 5 seeds");
  const MOD = ["Autoenc.", "LOF", "k-means", "ECOD", "OC-SVM", "HBOS", "Iso. Forest"];
  s.addChart(pres.charts.BAR, [
    ...[["99th percentile", 0], ["median + 3·MAD", 1]].map(([name, k]) => ({ name, labels: MOD,
      values: ["autoencoder", "lof", "kmeans", "ecod", "ocsvm", "hbos", "isolation_forest"].map((m) => D.thresholds[m][k]) })),
  ], { ...chartBase, x: MX, y: 1.55, w: 7.8, h: 4.5, barDir: "col", barGrouping: "clustered", barGapWidthPct: 50,
    chartColors: [S_IF, S_AE], valAxisMinVal: 0, valAxisMaxVal: 0.16, valAxisMajorUnit: 0.04,
    valAxisLabelFormatCode: "0%", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0%",
    dataLabelColor: INK, dataLabelFontSize: 13, dataLabelFontFace: FONT, catAxisLabelFontSize: 12,
    showValAxisTitle: true, valAxisTitle: "Benign flows flagged",
    altText: "Bar chart: the 99th percentile flags about 1% of benign flows for all seven detectors; median plus 3 MAD ranges from 0% to 13%." });
  const rx = 8.6, rw = W - MX - rx;
  sideCard(s, rx, 1.6, rw, 2.15, "Percentile: predictable", "0.2–1.5% false alarms for all 7 detectors, every level, all 4 datasets. Contamination costs recall instead: autoencoder 58% → 6% at 1%.", 15);
  sideCard(s, rx, 3.9, rw, 2.15, "MAD: not comparable", "From almost never firing (HBOS, Isolation Forest on CIC-IDS2017) to 31% false alarms for the autoencoder.", 15);
  callout(s, "Lesson", "The threshold rule matters as much as the model.");
  s.addNotes(notes(11));
}

// ---------- 12. Benchmark warnings ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "What the benchmarks hide", "Two dataset properties that change the conclusions if missed");
  const half = (CW - 0.4) / 2;
  [[MX, "UNSW-NB15: a one-feature shortcut", [
    ["TTL alone", "separates attacks with ROC-AUC 0.99; all 1.88M flows with TTL 31 are benign"],
    ["Keeping it", "lifts clean PR-AUC: autoencoder 0.51 → 0.71"],
    ["Under contamination", "the gain shrinks (0.36 → 0.39 at 1%) and reverses for LOF"]]],
  [MX + half + 0.4, "CSE-CIC-IDS2018: one attack dominates", [
    ["DoS Hulk", "is 91.5% of test attacks and ~80% of the contamination"],
    ["Even Isolation Forest", "learns it as normal: Hulk ROC-AUC 0.61 → 0.14"],
    ["ECOD, One-Class SVM", "rank Hulk below benign even when trained clean"]]],
  ].forEach(([x, h, items]) => {
    card(s, x, 1.6, half, 4.4);
    s.addText(h, tb({ x: x + 0.3, y: 1.8, w: half - 0.6, h: 0.4, fontSize: 18, bold: true, color: NAVY }));
    items.forEach(([a, b], i) => numbered(s, x + 0.3, 2.5 + i * 1.12, i + 1, a, b, half - 0.6, 15.5));
  });
  callout(s, "Lesson", "Report per-attack results and check for shortcuts: one overall number can measure a single attack.");
  s.addNotes(notes(12));
}

// ---------- 13. Scorecard: are the questions answered? ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Did we answer the questions?", "Each research question and review item, with the evidence behind the answer");
  const rows = [
    ["RQ1", "Answered", TEAL, "Every detector degrades; on CIC-IDS2017, LOF and the autoencoder already at 0.25%. HBOS and Isolation Forest keep 85%+ of their score at 2% on all 4 datasets."],
    ["RQ2", "Answered", TEAL, "Yes: the clean winner loses under contamination on 3 of 4 datasets. ECOD / HBOS are the robust end."],
    ["RQ3", "Answered", TEAL, "99th percentile: 0.2–1.5% false alarms for all 7 detectors. MAD: 0–31%, not comparable."],
    ["Review", "Done", TEAL, "7 detectors, 8-level grid on all 4 datasets, overfitting tested for every detector."],
    ["Also found", "New", ORANGE, "Masking is causal on 3 of 4 datasets, not on UNSW. 2018 is dominated by one attack; UNSW has a TTL shortcut."],
  ];
  if (OFT.rq_row) rows.splice(4, 0, OFT.rq_row);
  const rh = Math.min(0.85, 4.55 / rows.length);
  rows.forEach(([id, status, col, ans], i) => {
    const y = 1.6 + i * (rh + 0.06);
    card(s, MX, y, CW, rh);
    s.addText(id, tb({ x: MX + 0.25, y, w: 1.6, h: rh, fontSize: 16, bold: true, color: NAVY, valign: "middle" }));
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: MX + 1.9, y: y + (rh - 0.36) / 2, w: 1.4, h: 0.36, rectRadius: 0.18,
      fill: { color: col }, line: { color: col } });
    s.addText(status, tb({ x: MX + 1.9, y: y + (rh - 0.36) / 2, w: 1.4, h: 0.36, fontSize: 13, bold: true, color: WHITE, align: "center", valign: "middle" }));
    s.addText(ans, tb({ x: MX + 3.6, y, w: CW - 3.85, h: rh, fontSize: 15, color: INK, valign: "middle" }));
  });
  s.addNotes(notes(13));
}

// ---------- 14. Conclusions ----------
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  s.addText("Conclusions", tb({ x: MX, y: 0.45, w: 6, h: 0.35, fontSize: 14, bold: true, color: MINT }));
  s.addText("Hidden attacks in training break unsupervised detectors early, and clean benchmarks pick the wrong one.",
    tb({ x: MX, y: 0.82, w: CW, h: 1.0, fontSize: 24, bold: true, color: WHITE }));
  const pts = [["Choose", "a per-feature detector (ECOD, HBOS) when the training data cannot be vouched for"],
    ["Distrust", "clean-benchmark rankings and clean-data model selection"],
    ["Don't overfit", "extra capacity buys clean accuracy that contamination takes straight back"],
    ["Threshold", "with a percentile rule: its false-alarm rate survives contamination"]];
  pts.forEach(([h, t], i) => {
    const y = 2.0 + i * 0.86;
    s.addShape(pres.shapes.RECTANGLE, { x: MX, y, w: CW, h: 0.72, fill: { color: "0B4479" }, line: { color: "0B4479" } });
    s.addText(h, tb({ x: MX + 0.3, y, w: 1.9, h: 0.72, fontSize: 17, bold: true, color: MINT, valign: "middle" }));
    s.addText(t, tb({ x: MX + 2.2, y, w: CW - 2.5, h: 0.72, fontSize: 17, color: WHITE, valign: "middle" }));
  });
  s.addText("Next: limitations and future work, then what we delivered", tb({ x: MX, y: 6.3, w: CW, h: 0.45, fontSize: 16, italic: true, color: MINT }));
  s.addNotes(notes(14));
}

// ---------- 15. Limitations + future work ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Limitations and future work", "What the evidence does not cover, and what would extend it");
  const half = (CW - 0.4) / 2;
  [[MX, "Limitations", CARD, ["All four datasets are lab testbeds, not production traffic",
    "Main grid: one fixed setting per detector, since there are no labels to tune on",
    "2018 is a block sample dominated by DoS Hulk",
    "UNSW-NB15: masking not type-specific, cause not established"]],
  [MX + half + 0.4, "Future work", TEAL_LT, ["Full CSE-CIC-IDS2018 (~63M flows)", "Contamination by attacks never seen in test",
    "Clean the training set first: trim the top scores, refit", "Ensembles of per-feature and joint-shape detectors"]],
  ].forEach(([x, h, fill, items]) => {
    card(s, x, 1.6, half, 4.4, fill);
    s.addText(h, tb({ x: x + 0.3, y: 1.8, w: half - 0.6, h: 0.4, fontSize: 19, bold: true, color: NAVY }));
    items.forEach((t, i) => numbered(s, x + 0.3, 2.5 + i * 0.86, i + 1, t, "", half - 0.6, 15));
  });
  callout(s, "Reproducible", "One config file, fixed seeds, and every figure and table regenerated by script from the raw runs.");
  s.addNotes(notes(15));
}

// ---------- 16. Deliverables and extra credit ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "What we delivered, and what was extra credit",
    "Core project from the proposal on the left; the review's additions on the right, with the slides that show each");
  const R = path.join(__dirname, "..", "results");
  const nOverfit = fs.readdirSync(path.join(R, "overfit")).filter((f) => f.endsWith(".jsonl"))
    .reduce((a, f) => a + new Set(fs.readFileSync(path.join(R, "overfit", f), "utf8").trim().split("\n").filter(Boolean)
      .map((l) => JSON.parse(l).key)).size, 0);
  const half = (CW - 0.4) / 2, top = 1.65, h = 4.35;
  card(s, MX, top, half, h);
  s.addText("Core project", tb({ x: MX + 0.3, y: top + 0.18, w: half - 0.6, h: 0.4, fontSize: 19, bold: true, color: NAVY }));
  [["RQ1–RQ3 answered", "on four public datasets · slides 5–8, 11"],
    ["Leakage-checked pipeline", "time-block split, nested contamination, fixed test sets"],
    ["Mechanism tested causally", `one type at a time and LOF's k, ${D.mech.runs.toLocaleString("en-US")} runs · slide 8`],
    ["Artefacts", "code, RESULTS.md, cleaning workbook, cleaned CSVs"],
  ].forEach(([a, b], i) => numbered(s, MX + 0.3, top + 0.8 + i * 0.86, i + 1, a, b, half - 0.6, 15));
  const rx = MX + half + 0.4;
  card(s, rx, top, half, h, "FBE9E1");
  s.addText("Extra credit", tb({ x: rx + 0.3, y: top + 0.18, w: half - 0.6, h: 0.4, fontSize: 19, bold: true, color: ORANGE }));
  [["More detectors", "3 → 7: k-means, One-Class SVM, ECOD, HBOS · slides 4–7, 11"],
    ["Finer grid", "0.1, 0.25, 0.5 and 2% added: 8 levels × 4 datasets × 5 seeds · slides 4, 5"],
    ["Overfitting", `every detector's capacity swept, 2 direct measures, ${nOverfit.toLocaleString("en-US")} runs · slides 9, 10`],
  ].forEach(([a, b], i) => numbered(s, rx + 0.3, top + 0.8 + i * 1.1, i + 1, a, b, half - 0.6, 15, ORANGE));
  callout(s, "Thank you", "Questions?");
  s.addNotes(notes(16));
}


pres.writeFile({ fileName: path.join(__dirname, "Final_Presentation_Mehta_Zacharia.pptx") }).then((f) => console.log("wrote", f));
