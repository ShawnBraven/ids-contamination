// Round-2 update: the professor's three requests. Run from deck/: node build_deck_round2.js
// Six slides: what was asked, where the collapse starts, the seven-detector
// ranking, overfeeding (two slides), takeaway. Same frame and palette as
// build_deck_5min.js so it reads as its sequel. Chart values are copied from
// results/tables/summary_mean.csv and results/tables/overfeeding.csv.
const pptxgen = require("pptxgenjs");
const path = require("path");

const NAVY = "003466", TEAL = "0F8B8D", ORANGE = "D9622B", INK = "1E293B", MUTED = "5B6675",
  CARD = "F1F4F7", TEAL_LT = "E3F2F2", WHITE = "FFFFFF", ICE = "A9C1DC", MINT = "7FC8C9";
// The seven validated categorical slots from scripts/analyze.py MODEL_STYLE,
// so each detector has the same colour here as in results/figures.
const S_IF = "2A78D6", S_AE = "EB6834", S_LOF = "1BAF7A", S_KM = "EDA100", S_SVM = "E87BA4",
  S_ECOD = "008300", S_HBOS = "6250D6";
// Contamination is ordered, so the overfeeding charts use one sequential hue,
// light to dark, as figures/overfeeding.png does.
const L0 = "86B6EF", L1 = "2A78D6", L10 = "0D366B";
const FONT = "Calibri";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.author = "Aditya Mehta, Joshua Zacharia";
pres.title = "Round 2: more detectors, a finer grid, and overfeeding";
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };

pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: WHITE },
  objects: [{ text: { text: "Mehta & Zacharia  |  NAU SICCS  |  CS 572 round-2 update",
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
function sideCard(s, x, y, w, h, head, body) {
  card(s, x, y, w, h);
  s.addText(head, tb({ x: x + 0.22, y: y + 0.15, w: w - 0.44, h: 0.35, fontSize: 15, bold: true, color: NAVY }));
  s.addText(body, tb({ x: x + 0.22, y: y + 0.55, w: w - 0.44, h: h - 0.65, fontSize: 13.5, color: INK }));
}

const chartBase = {
  catAxisLabelColor: MUTED, valAxisLabelColor: MUTED, catAxisLabelFontFace: FONT, valAxisLabelFontFace: FONT,
  catAxisLabelFontSize: 13, valAxisLabelFontSize: 12, valGridLine: { color: "E4E3DF", size: 0.75 },
  catGridLine: { style: "none" }, showLegend: true, legendPos: "t", legendFontSize: 12, legendFontFace: FONT,
  legendColor: INK, catAxisLineColor: "8A94A3", valAxisLineShow: false, showTitle: false,
  valAxisTitleColor: MUTED, valAxisTitleFontSize: 12, catAxisTitleColor: MUTED, catAxisTitleFontSize: 12,
  valAxisTitleFontFace: FONT, catAxisTitleFontFace: FONT,
};
const lineOpts = { lineSize: 2.5, lineDataSymbolSize: 9, valAxisMinVal: 0, valAxisLabelFormatCode: "0.0",
  showValAxisTitle: true, valAxisTitle: "PR-AUC" };

// ---------- 1. What was asked, what was run ----------
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  s.addImage({ path: path.join(__dirname, "network_bg.png"), x: 6.14, y: 0, w: 7.4, h: 7.5, transparency: 10 });
  s.addText("CS 572  —  Round 2  ·  addressing the review", tb({ x: MX, y: 0.6, w: 6, h: 0.3, fontSize: 13, color: ICE }));
  s.addText([{ text: "More detectors, a finer grid, ", options: { color: WHITE } },
    { text: "and overfeeding", options: { color: MINT } }],
    tb({ x: MX, y: 1.1, w: 6.0, h: 1.6, fontSize: 34, bold: true }));
  s.addText("Aditya Mehta   ·   Joshua Zacharia   ·   NAU SICCS", tb({ x: MX, y: 2.75, w: 6, h: 0.4, fontSize: 15, bold: true, color: WHITE }));
  [["Add detectors", "k-means, One-Class SVM, ECOD, HBOS: 7 in total"],
    ["Finer grid", "0, 0.1, 0.25, 0.5, 1, 2, 5, 10% · all 4 datasets · 5 seeds"],
    ["Overfeeding", "more data, more epochs, more flows per tree"],
  ].forEach(([h, t], i) => {
    const y = 3.45 + i * 0.62;
    s.addShape(pres.shapes.OVAL, { x: MX, y, w: 0.4, h: 0.4, fill: { color: TEAL }, line: { color: TEAL } });
    s.addText(String(i + 1), tb({ x: MX, y, w: 0.4, h: 0.4, fontSize: 13, bold: true, color: WHITE, align: "center", valign: "middle" }));
    s.addText([{ text: h + ": ", options: { bold: true, color: WHITE } }, { text: t, options: { color: ICE } }],
      tb({ x: MX + 0.55, y: y + 0.02, w: 5.5, h: 0.4, fontSize: 14 }));
  });
  const stats = [["1,768", "new runs"], ["7", "detectors"], ["8", "contamination\nlevels"], ["4", "datasets"]];
  const sw = 6.2 / 4;
  stats.forEach(([b, t], i) => {
    const x = MX + i * sw;
    s.addText(b, tb({ x, y: 5.45, w: sw - 0.1, h: 0.6, fontSize: 32, bold: true, color: i === 0 ? "F0A57A" : WHITE }));
    s.addText(t, tb({ x, y: 6.1, w: sw - 0.1, h: 0.6, fontSize: 12, color: ICE }));
  });
  s.addNotes("The review asked for three things: more detectors, a finer contamination grid, and a look at overfeeding the autoencoder and Isolation Forest. We added four detectors from different families, ran every detector at eight contamination levels from 0.1% to 10% on all four datasets with five seeds, and ran three overfeeding tests. That is 1,120 grid runs plus 648 overfeeding runs. The round-1 training sets were reproduced exactly, so the old and new numbers are directly comparable.");
}

// ---------- 2. Finer grid ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "The damage starts far below 1%",
    "PR-AUC vs share of attacks hidden in training · 7 detectors · CIC-IDS2017 · mean of 5 seeds");
  const LV = ["0%", "0.1%", "0.25%", "0.5%", "1%", "2%", "5%", "10%"];
  s.addChart(pres.charts.LINE, [
    { name: "Autoencoder", labels: LV, values: [0.901, 0.852, 0.758, 0.672, 0.543, 0.433, 0.323, 0.258] },
    { name: "LOF", labels: LV, values: [0.773, 0.755, 0.584, 0.362, 0.229, 0.271, 0.253, 0.232] },
    { name: "One-Class SVM", labels: LV, values: [0.702, 0.690, 0.664, 0.628, 0.562, 0.464, 0.305, 0.268] },
    { name: "k-means", labels: LV, values: [0.694, 0.686, 0.685, 0.677, 0.656, 0.607, 0.426, 0.262] },
    { name: "ECOD", labels: LV, values: [0.671, 0.644, 0.627, 0.610, 0.587, 0.557, 0.500, 0.439] },
    { name: "HBOS", labels: LV, values: [0.588, 0.584, 0.580, 0.572, 0.559, 0.534, 0.450, 0.354] },
    { name: "Isolation Forest", labels: LV, values: [0.511, 0.519, 0.535, 0.528, 0.509, 0.503, 0.439, 0.342] },
  ], { ...chartBase, ...lineOpts, x: MX, y: 1.55, w: 8.2, h: 4.5,
    chartColors: [S_AE, S_LOF, S_SVM, S_KM, S_ECOD, S_HBOS, S_IF], lineDataSymbol: "circle",
    valAxisMaxVal: 1, valAxisMajorUnit: 0.2, showCatAxisTitle: true, catAxisTitle: "Contamination (not to scale)",
    altText: "Line chart of seven detectors over eight contamination levels. LOF falls from 0.77 to 0.36 by 0.5%; the autoencoder from 0.90 to 0.67; ECOD, HBOS and Isolation Forest stay nearly flat until 2%." });
  const rx = 9.0, rw = W - MX - rx;
  sideCard(s, rx, 1.6, rw, 1.45, "0.25% is enough for LOF", "About 500 attack flows in 200,000. LOF loses a quarter of its score; by 0.5% it is near chance.");
  sideCard(s, rx, 3.15, rw, 1.3, "Autoencoder: from the first step", "−0.05 at 0.1%, −0.14 at 0.25%, −0.36 at 1%.");
  sideCard(s, rx, 4.55, rw, 1.5, "Per-feature detectors hold", "ECOD, HBOS and Isolation Forest barely move until 2%, then decline steadily.");
  callout(s, "Finding", "Same pattern on all four datasets (UNSW starts later, ~0.5%). No realistic training set is clean enough for LOF.", 6.2, 0.65);
  s.addNotes("This is the finer grid. Each line is one detector, left is clean training data, right is 10% hidden attacks. The x-axis is not to scale: the first five points are all under 1%. The two models that are best on clean data, the autoencoder in orange and LOF in green, are already falling at 0.1 and 0.25%. A quarter of one percent is about 500 attack flows out of 200,000, and LOF loses a quarter of its accuracy. The per-feature detectors, ECOD, HBOS and Isolation Forest, stay almost flat until 2%. The same shape appears on all four datasets.");
}

// ---------- 3. Ranking with seven detectors ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "With seven detectors the flip holds, and per-feature models win",
    "Best detector by PR-AUC, clean training data vs 10% contamination · mean of 5 seeds");
  const rows = [
    ["CIC-IDS2017", "Autoencoder 0.90", "ECOD 0.44", true],
    ["CIC-IDS2017 (corrected)", "LOF 0.76", "HBOS 0.29", true],
    ["UNSW-NB15", "Autoencoder 0.52", "ECOD 0.29", true],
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
      color: flips ? S_ECOD : ORANGE, valign: "middle" }));
  });
  const rx = MX + lw + 0.35, rw = W - MX - rx, top = y0 + 0.4, h = 4 * rh - 0.12;
  card(s, rx, top, rw, h);
  s.addText("Why per-feature models hold up", tb({ x: rx + 0.22, y: top + 0.18, w: rw - 0.44, h: 0.35, fontSize: 15, bold: true, color: NAVY }));
  s.addText([
    { text: "ECOD and HBOS score each feature on its own. ", options: { bold: true } },
    { text: "A dense cluster of injected attacks only nudges each one-dimensional tail.", options: { breakLine: true } },
    { text: " ", options: { breakLine: true } },
    { text: "Models of the joint shape ", options: { bold: true } },
    { text: "(LOF, autoencoder, One-Class SVM, k-means) learn the cluster as normal: they lose 49–76% by 10%.", options: {} },
  ], tb({ x: rx + 0.22, y: top + 0.6, w: rw - 0.44, h: h - 0.75, fontSize: 14, color: INK, valign: "middle" }));
  callout(s, "Caveat", "On 2018, ECOD and One-Class SVM are inverted even on clean data (ROC-AUC 0.13): DoS Hulk sits in the middle of every benign feature range.", 6.2, 0.65);
  s.addNotes("With seven detectors, the round-1 finding still holds: the best model on clean data is never the best model under contamination, on three of four datasets. What changed is who wins under contamination. It is now ECOD or HBOS, which look at each feature on its own, rather than Isolation Forest. The models that learn the joint shape of the data are the best on clean data and lose half to three quarters of their accuracy. 2018 is still the exception because one attack type, DoS Hulk, dominates. Two new detectors are actually inverted there even on clean data, because Hulk flows look like the middle of benign traffic on every feature.");
}

// ---------- 4. Overfeeding, Isolation Forest ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Overfed Isolation Forest: clean gains, contaminated losses",
    "PR-AUC vs flows each tree is fed (max_samples) · CIC-IDS2017 · mean of 3 seeds");
  const MS = ["64", "256 (default)", "1,024", "4,096", "16,384"];
  s.addChart(pres.charts.LINE, [
    { name: "Clean (0%)", labels: MS, values: [0.456, 0.504, 0.598, 0.716, 0.784] },
    { name: "1% hidden attacks", labels: MS, values: [0.514, 0.505, 0.568, 0.598, 0.593] },
    { name: "10% hidden attacks", labels: MS, values: [0.384, 0.345, 0.316, 0.311, 0.313] },
  ], { ...chartBase, ...lineOpts, x: MX, y: 1.55, w: 7.8, h: 4.5, chartColors: [L0, L1, L10],
    lineDataSymbol: "circle", valAxisMaxVal: 0.9, valAxisMajorUnit: 0.1, showCatAxisTitle: true,
    catAxisTitle: "Flows per tree",
    altText: "Line chart: clean PR-AUC rises from 0.46 to 0.78 as each tree sees more flows; at 10% contamination it falls slightly, from 0.38 to 0.31." });
  const rx = 8.6, rw = W - MX - rx;
  sideCard(s, rx, 1.6, rw, 1.5, "Clean: more is better", "0.46 → 0.78 as each tree sees 64 → 16,384 flows.");
  sideCard(s, rx, 3.2, rw, 1.5, "At 10%: more is slightly worse", "0.38 → 0.31. The loss to contamination grows from 0.07 to 0.47.");
  sideCard(s, rx, 4.8, rw, 1.25, "All four datasets", "Same direction everywhere; smallest trees best at 10% on 3 of 4.");
  callout(s, "Why", "A 64-flow sample rarely holds enough of one attack type to learn it. A 16,384-flow sample always does.", 6.2, 0.65);
  s.addNotes("This is the first overfeeding test. Isolation Forest builds each tree from a small random sample of the training data, 256 flows by default. Here we fed each tree more, up to 16,384 flows. On clean data, the light blue line, more is much better: 0.46 to 0.78. With 10% hidden attacks, the dark line, more is slightly worse. Each tree now sees enough copies of the hidden attacks to learn them as normal. Training-set size alone made no difference for Isolation Forest, because each tree still only samples 256 flows.");
}

// ---------- 5. Overfeeding, autoencoder ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Overfeeding the autoencoder: same story, in time and in data",
    "PR-AUC vs training length (early stopping off) · CIC-IDS2017 corrected · mean of 3 seeds");
  const EP = ["10 epochs", "early stop (default)", "50 epochs", "200 epochs"];
  s.addChart(pres.charts.LINE, [
    { name: "Clean (0%)", labels: EP, values: [0.622, 0.679, 0.684, 0.747] },
    { name: "1% hidden attacks", labels: EP, values: [0.335, 0.389, 0.384, 0.446] },
    { name: "10% hidden attacks", labels: EP, values: [0.218, 0.225, 0.225, 0.226] },
  ], { ...chartBase, ...lineOpts, x: MX, y: 1.55, w: 7.8, h: 4.5, chartColors: [L0, L1, L10],
    lineDataSymbol: "circle", valAxisMaxVal: 0.9, valAxisMajorUnit: 0.1, showCatAxisTitle: true,
    catAxisTitle: "How long it trains",
    altText: "Line chart: clean PR-AUC rises from 0.62 to 0.75 with longer training; at 10% contamination it stays flat at 0.22 to 0.23." });
  const rx = 8.6, rw = W - MX - rx;
  sideCard(s, rx, 1.6, rw, 1.5, "Longer training", "Clean 0.62 → 0.75. At 10% it stays at 0.22–0.23: the gain is erased.");
  sideCard(s, rx, 3.2, rw, 1.5, "More data (25k → 400k)", "Clean 0.58 → 0.77; at 10% flat at 0.21–0.23. Same on all four datasets.");
  sideCard(s, rx, 4.8, rw, 1.25, "At 1%: mixed", "Lighter feeding is better on CIC-17, heavier on corrected.");
  callout(s, "Finding", "A clean benchmark rewards overfeeding. Under contamination every setting lands on the same floor.", 6.2, 0.65);
  s.addNotes("The other two overfeeding tests are for the autoencoder. We turned early stopping off and trained for exactly 10, 50 or 200 epochs, and separately we gave it 25,000 up to 400,000 training flows. Both make the clean score go up. But with 10% hidden attacks the score stays flat whatever we do: the extra learning is spent on the hidden attacks too. At 1% the direction depends on the dataset, so we do not claim a general rule there. The honest summary is: feeding more looks better on a clean benchmark and buys nothing once the training data is contaminated.");
}

// ---------- 6. Takeaway ----------
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  s.addText("Takeaway", tb({ x: MX, y: 0.45, w: 6, h: 0.35, fontSize: 14, bold: true, color: MINT }));
  s.addText("Contamination hurts every detector, starting well below 1%. Per-feature detectors are the most robust, and the more a model is fed, the more of its clean-data advantage contamination takes away.",
    tb({ x: MX, y: 0.82, w: CW, h: 1.3, fontSize: 22, bold: true, color: WHITE }));
  const cols = [
    ["What round 2 changed", ["Robust end is ECOD / HBOS, not only IF", "Onset at 0.1–0.5%, not 1%", "Overfeeding: clean gains, no 10% gain"]],
    ["What still holds", ["Clean-data winner loses under contamination", "Mechanism: injected types become normal", "2018 exception: one dominant attack"]],
    ["Caveats", ["New detectors use one fixed setting", "Overfeeding: 3 seeds, 3 levels", "\"Overfeeding\" is our reading of the term"]],
  ];
  const cw = (CW - 0.6) / 3;
  cols.forEach(([h, items], i) => {
    const x = MX + i * (cw + 0.3), y = 2.45;
    s.addShape(pres.shapes.RECTANGLE, { x, y, w: cw, h: 3.5, fill: { color: "0B4479" }, line: { color: "0B4479" } });
    s.addText(h, tb({ x: x + 0.25, y: y + 0.2, w: cw - 0.5, h: 0.4, fontSize: 17, bold: true, color: WHITE }));
    items.forEach((t, k) => {
      const yy = y + 0.85 + k * 0.85;
      s.addShape(pres.shapes.OVAL, { x: x + 0.25, y: yy + 0.02, w: 0.36, h: 0.36, fill: { color: TEAL }, line: { color: TEAL } });
      s.addText(String(k + 1), tb({ x: x + 0.25, y: yy + 0.02, w: 0.36, h: 0.36, fontSize: 12, bold: true, color: WHITE, align: "center", valign: "middle" }));
      s.addText(t, tb({ x: x + 0.75, y: yy, w: cw - 1.0, h: 0.75, fontSize: 14.5, color: ICE }));
    });
  });
  s.addText("Questions?", tb({ x: MX, y: 6.3, w: CW, h: 0.45, fontSize: 16, italic: true, color: MINT }));
  s.addNotes("To sum up round 2. Every one of the seven detectors gets worse with hidden attacks, and the damage starts well below 1%. The most robust detectors are the simple per-feature ones. And overfeeding, giving a model more data, more training or bigger trees, improves the clean benchmark but not the contaminated result. What still holds from round 1: the clean winner is never the contaminated winner, and the mechanism is that injected attack types become normal. Caveats: one fixed setting per new detector, three seeds for overfeeding, and overfeeding is our interpretation of the term.");
}

pres.writeFile({ fileName: path.join(__dirname, "Round2_Update_Mehta_Zacharia.pptx") }).then((f) => console.log("wrote", f));
