// Progress-update deck. Run from deck/: node build_deck.js
// Figures come from ../results/figures (scripts/analyze.py); headline numbers
// and takeaways from ./numbers.json, written after reading the results.
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");

const N = JSON.parse(fs.readFileSync(path.join(__dirname, "numbers.json"), "utf8"));
const FIG = (f) => path.join(__dirname, "..", "results", "figures", f);

// Proposal deck palette, sampled from its XML so the two decks read as a pair.
const NAVY = "003466", TEAL = "0F8B8D", ORANGE = "D9622B", INK = "1E293B",
  MUTED = "5B6675", CARD = "F1F4F7", RULE = "D5DBE2", TEAL_LT = "E3F2F2", WHITE = "FFFFFF",
  ICE = "A9C1DC";
const FONT = "Calibri";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in, same canvas as the proposal
pres.author = "Aditya Mehta, Joshua Zacharia";
pres.title = "Unsupervised NIDS under training-data contamination: progress update";
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };

pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: WHITE },
  objects: [
    { text: { text: "Mehta & Zacharia  |  NAU SICCS  |  Unsupervised Machine Learning",
      options: { x: 0.5, y: 7.05, w: 8, h: 0.3, fontFace: FONT, fontSize: 9, color: "8A94A3", margin: 0 } } },
  ],
  slideNumber: { x: 12.33, y: 7.05, w: 0.5, h: 0.3, fontFace: FONT, fontSize: 9, color: "8A94A3", align: "right" },
});

const W = 13.333, MX = 0.5, CW = W - 2 * MX;

function title(s, t, sub) {
  s.addText(t, { x: MX, y: 0.3, w: CW, h: 0.7, fontFace: FONT, fontSize: 30, bold: true,
    color: NAVY, margin: 0, isTextBox: true, valign: "top", fit: "shrink" });
  if (sub) s.addText(sub, { x: MX, y: 0.98, w: CW, h: 0.45, fontFace: FONT, fontSize: 17,
    color: TEAL, margin: 0, isTextBox: true, valign: "top" });
}

function card(s, x, y, w, h, fill = CARD) {
  s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill } });
}

function bullets(s, items, x, y, w, h, size = 15) {
  s.addText(items.map((t, i) => {
    const runs = Array.isArray(t) ? t : [{ text: t }];
    return runs.map((r, j) => ({ text: r.text, options: { bold: !!r.bold, color: r.color || INK,
      bullet: j === 0 ? { indent: 14 } : undefined, breakLine: j === runs.length - 1 && i < items.length - 1 } }));
  }).flat(), { x, y, w, h, fontFace: FONT, fontSize: size, color: INK, valign: "top",
    paraSpaceAfter: 7, margin: 0, isTextBox: true });
}

function callout(s, label, text, x, y, w, h) {
  card(s, x, y, w, h, TEAL_LT);
  s.addText([{ text: label + "   ", options: { bold: true, color: TEAL } }, { text, options: { color: INK } }],
    { x: x + 0.2, y, w: w - 0.4, h, fontFace: FONT, fontSize: 14, valign: "middle", margin: 0, isTextBox: true });
}

function figure(s, file, x, y, w, aspect, alt) {
  s.addImage({ path: FIG(file), x, y, w, h: w / aspect, altText: alt });
}

function stat(s, big, small, x, y, w, color = NAVY) {
  s.addText(big, { x, y, w, h: 0.75, fontFace: FONT, fontSize: 40, bold: true, color, margin: 0, isTextBox: true });
  s.addText(small, { x, y: y + 0.75, w, h: 0.5, fontFace: FONT, fontSize: 12, color: MUTED, margin: 0,
    valign: "top", isTextBox: true });
}

const aspect = (f) => { // PNG IHDR: width/height at bytes 16..23
  const b = fs.readFileSync(FIG(f));
  return b.readUInt32BE(16) / b.readUInt32BE(20);
};

// ---------- 1. Title ----------
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  s.addImage({ path: path.join(__dirname, "network_bg.png"), x: 6.14, y: 0, w: 7.4, h: 7.5, transparency: 10 });
  s.addText("CS 572  —  Project Update  ·  Weeks 1–5", { x: MX, y: 0.75, w: 6, h: 0.3, fontFace: FONT,
    fontSize: 12, color: ICE, margin: 0, isTextBox: true });
  s.addText([
    { text: "Unsupervised Network Intrusion Detection under ", options: { color: WHITE, breakLine: false } },
    { text: "Training-Data Contamination", options: { color: "7FC8C9" } }],
    { x: MX, y: 1.35, w: 6.2, h: 2.4, fontFace: FONT, fontSize: 34, bold: true, margin: 0, valign: "top", isTextBox: true });
  s.addText("Data, pipeline, 120 contamination runs and the Week 5 evaluation", { x: MX, y: 3.85, w: 6, h: 0.7,
    fontFace: FONT, fontSize: 16, color: ICE, margin: 0, valign: "top", isTextBox: true });
  s.addText("Aditya Mehta   ·   Joshua Zacharia", { x: MX, y: 5.2, w: 6, h: 0.4, fontFace: FONT, fontSize: 18,
    bold: true, color: WHITE, margin: 0, isTextBox: true });
  s.addText("Northern Arizona University  ·  SICCS  ·  11/12/2026", { x: MX, y: 5.65, w: 6, h: 0.3,
    fontFace: FONT, fontSize: 12, color: ICE, margin: 0, isTextBox: true });
  s.addNotes(N.notes.title);
}

// ---------- 2. Status ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Where we are: Weeks 1–5 done, Week 6 is the paper",
    "Minimum deliverable met, plus two of the three planned extensions");
  const weeks = [["Week 1", "Literature & data prep"], ["Week 2", "Baseline pipeline"], ["Week 3", "Autoencoder"],
    ["Week 4", "Contamination runs"], ["Week 5", "Evaluation & ablation"], ["Week 6", "Paper & slides"]];
  const bw = (CW - 5 * 0.15) / 6;
  weeks.forEach(([wk, what], i) => {
    const x = MX + i * (bw + 0.15), done = i < 5;
    card(s, x, 1.75, bw, 1.15, done ? TEAL : CARD);
    s.addText(wk + (done ? "  ✓" : "  next"), { x: x + 0.15, y: 1.85, w: bw - 0.3, h: 0.35, fontFace: FONT,
      fontSize: 14, bold: true, color: done ? WHITE : NAVY, margin: 0, isTextBox: true });
    s.addText(what, { x: x + 0.15, y: 2.2, w: bw - 0.3, h: 0.6, fontFace: FONT, fontSize: 13,
      color: done ? WHITE : MUTED, margin: 0, valign: "top", isTextBox: true });
  });
  const stats = [["2", "dataset versions\noriginal + corrected"], ["3", "detectors\nIF · Autoencoder · LOF"],
    ["4", "contamination levels\n0 · 1 · 5 · 10%"], ["5", "seeds per condition"],
    ["120", "training runs"], [N.test_flows, "held-out test flows,\nscored by every run"]];
  const sw = CW / 6;
  stats.forEach(([b, t], i) => stat(s, b, t, MX + i * sw, 3.35, sw - 0.2, i === 4 ? ORANGE : NAVY));
  callout(s, "Scope", "Proposal minimum: 2 models, 1 dataset, 4 levels. Delivered: 3 models (LOF added) and the " +
    "Engelen et al. corrected dataset as a second test bed. The Streamlit demo is the one extension not started.",
    MX, 5.35, CW, 1.0);
  s.addNotes(N.notes.status);
}

// ---------- 3. Data audit ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Week 1: what the data audit found", "28% of the original rows were blank, duplicated or contradictory");
  const A = N.audit;
  const hdr = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY } } });
  const rows = [[hdr(""), hdr("Original"), hdr("Corrected (Engelen)")],
    ...A.rows.map((r, i) => r.map((c, j) => ({ text: c, options: { bold: j === 0 || i === A.rows.length - 1,
      color: INK, fill: { color: i % 2 ? WHITE : CARD } } })))];
  s.addTable(rows, { x: MX, y: 1.65, w: 7.1, colW: [3.1, 2.0, 2.0], fontFace: FONT, fontSize: 13,
    border: { type: "solid", pt: 0.75, color: RULE }, rowH: 0.36, align: "left", valign: "middle", margin: 0.06 });
  const rx = 8.0, rw = W - MX - rx;
  card(s, rx, 1.65, rw, 4.0);
  s.addText("Three findings that shaped the pipeline", { x: rx + 0.25, y: 1.8, w: rw - 0.5, h: 0.35,
    fontFace: FONT, fontSize: 15, bold: true, color: NAVY, margin: 0, isTextBox: true });
  bullets(s, A.findings, rx + 0.25, 2.25, rw - 0.5, 3.3, 13.5);
  callout(s, "Rule", "Duplicates are removed BEFORE the split, and flows with contradictory labels are dropped " +
    "rather than resolved. Both are recorded in results/audit_*.json.", MX, 5.95, CW, 0.8);
  s.addNotes(N.notes.audit);
}

// ---------- 4. Split ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Week 2: a split that cannot leak", "Whole 5-minute blocks go to one side; leakage checks are asserted, not hoped for");
  // Illustration of the block split: one strip per day, blocks coloured dev/test.
  const days = ["Mon", "Tue", "Wed", "Thu", "Fri"];
  const nb = 24, bx = MX + 0.7, bwid = (7.2 - 0.7) / nb;
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  days.forEach((d, r) => {
    const y = 1.85 + r * 0.55;
    s.addText(d, { x: MX, y, w: 0.6, h: 0.4, fontFace: FONT, fontSize: 13, color: MUTED, margin: 0,
      valign: "middle", isTextBox: true });
    for (let i = 0; i < nb; i++) {
      const test = rnd() < 0.3;
      s.addShape(pres.shapes.RECTANGLE, { x: bx + i * bwid, y, w: bwid - 0.03, h: 0.4,
        fill: { color: test ? ORANGE : "9FB3C8" }, line: { color: WHITE, width: 0 } });
    }
  });
  s.addShape(pres.shapes.RECTANGLE, { x: bx, y: 4.7, w: 0.25, h: 0.2, fill: { color: "9FB3C8" }, line: { color: "9FB3C8" } });
  s.addText("dev (70%)", { x: bx + 0.33, y: 4.62, w: 1.4, h: 0.35, fontFace: FONT, fontSize: 12, color: INK, margin: 0, isTextBox: true });
  s.addShape(pres.shapes.RECTANGLE, { x: bx + 1.8, y: 4.7, w: 0.25, h: 0.2, fill: { color: ORANGE }, line: { color: ORANGE } });
  s.addText("test (30%)", { x: bx + 2.13, y: 4.62, w: 1.4, h: 0.35, fontFace: FONT, fontSize: 12, color: INK, margin: 0, isTextBox: true });
  s.addText("Schematic — one block = 5 minutes of traffic", { x: bx + 3.6, y: 4.62, w: 3.2, h: 0.35, fontFace: FONT,
    fontSize: 11, italic: true, color: MUTED, margin: 0, isTextBox: true });
  const rx = 8.0, rw = W - MX - rx;
  bullets(s, N.split.bullets, rx, 1.8, rw, 3.3, 14);
  card(s, MX, 5.3, CW, 1.45);
  const cols = [["0", "time blocks on both sides"], ["0", "identical flows shared by dev and test"],
    [N.split.test_orig, "test flows (original), " + N.split.rate_orig + " attack"],
    [N.split.test_corr, "test flows (corrected), " + N.split.rate_corr + " attack"]];
  cols.forEach(([b, t], i) => {
    const x = MX + 0.3 + i * (CW / 4);
    s.addText(b, { x, y: 5.4, w: CW / 4 - 0.4, h: 0.6, fontFace: FONT, fontSize: 30, bold: true,
      color: i < 2 ? TEAL : NAVY, margin: 0, isTextBox: true });
    s.addText(t, { x, y: 6.0, w: CW / 4 - 0.4, h: 0.6, fontFace: FONT, fontSize: 12, color: MUTED, margin: 0,
      valign: "top", isTextBox: true });
  });
  s.addNotes(N.notes.split);
}

// ---------- 5. Setup ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Weeks 3–4: the experiment as it actually ran", "Nested training sets make contamination the only thing that changes");
  s.addText("Training sets (200k flows, nested)", { x: MX, y: 1.65, w: 4, h: 0.35, fontFace: FONT, fontSize: 14,
    bold: true, color: NAVY, margin: 0, isTextBox: true });
  [["0%", 0], ["1%", 0.01], ["5%", 0.05], ["10%", 0.10]].forEach(([l, c], i) => {
    const y = 2.15 + i * 0.6, bw = 3.0;
    s.addText(l, { x: MX, y, w: 0.6, h: 0.38, fontFace: FONT, fontSize: 14, bold: true, color: INK, margin: 0,
      valign: "middle", isTextBox: true });
    s.addShape(pres.shapes.RECTANGLE, { x: MX + 0.7, y, w: bw * (1 - c), h: 0.38, fill: { color: "9FB3C8" }, line: { color: "9FB3C8" } });
    if (c > 0) s.addShape(pres.shapes.RECTANGLE, { x: MX + 0.7 + bw * (1 - c), y, w: bw * c, h: 0.38,
      fill: { color: ORANGE }, line: { color: ORANGE } });
  });
  s.addText("Same benign base per seed; 1% ⊂ 5% ⊂ 10% attacks, natural attack mix. 10% of each set is an " +
    "unlabeled calibration slice for thresholds.", { x: MX, y: 4.6, w: 3.9, h: 1.1, fontFace: FONT, fontSize: 12,
    color: MUTED, margin: 0, valign: "top", isTextBox: true });
  const mx = 4.75, mw = 4.0;
  s.addText("Detectors (higher score = more anomalous)", { x: mx, y: 1.65, w: mw, h: 0.35, fontFace: FONT,
    fontSize: 14, bold: true, color: NAVY, margin: 0, isTextBox: true });
  [["Isolation Forest", "200 trees, 256 samples/tree; score = −score_samples"],
    ["Autoencoder (PyTorch, GPU)", "78-64-32-16-32-64-78, MSE; early stop on an unlabeled 10% slice"],
    ["LOF", "k = 20, novelty mode, fitted on a 20k subsample"]].forEach(([h, d], i) => {
    const y = 2.15 + i * 1.05;
    card(s, mx, y, mw, 0.9);
    s.addText(h, { x: mx + 0.2, y: y + 0.08, w: mw - 0.4, h: 0.32, fontFace: FONT, fontSize: 14, bold: true,
      color: INK, margin: 0, isTextBox: true });
    s.addText(d, { x: mx + 0.2, y: y + 0.42, w: mw - 0.4, h: 0.42, fontFace: FONT, fontSize: 12, color: MUTED,
      margin: 0, valign: "top", isTextBox: true });
  });
  const ex = 9.1, ew = W - MX - ex;
  s.addText("Evaluation", { x: ex, y: 1.65, w: ew, h: 0.35, fontFace: FONT, fontSize: 14, bold: true, color: NAVY,
    margin: 0, isTextBox: true });
  bullets(s, ["PR-AUC (primary), ROC-AUC", "Recall at 1% false-positive rate",
    "P / R / F1 / FPR at two label-free thresholds: 99th percentile vs median + 3·MAD (+ a 10-rule sweep)",
    "Per-attack-type ROC-AUC", "Fit and inference time", "5 seeds; paired 95% CIs vs 0%"], ex, 2.15, ew, 3.6, 13);
  callout(s, "Preprocessing", "signed log1p → median impute → standardise → clip ±20σ, fitted on each training set only. " +
    "Hyperparameters fixed in advance: nothing was tuned on test labels.", MX, 5.95, CW, 0.8);
  s.addNotes(N.notes.setup);
}

// ---------- 6-12. Results ----------
function resultSlide(r) {
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, r.title, r.sub);
  const a = aspect(r.fig);
  if (r.side) {
    const fw = r.figW || 8.4, fh = Math.min(fw / a, 5.2);
    const w = fh * a;
    figure(s, r.fig, MX, 1.6, w, a, r.alt);
    const rx = MX + w + 0.35, rw = W - MX - rx;
    card(s, rx, 1.6, rw, fh);
    bullets(s, r.side, rx + 0.2, 1.75, rw - 0.4, fh - 0.3, r.sideSize || 13.5);
    if (r.callout) callout(s, r.callout[0], r.callout[1], MX, 6.0, CW, 0.8);
  } else {
    const maxH = r.callout ? 4.25 : 5.2;
    let w = CW, h = w / a;
    if (h > maxH) { h = maxH; w = h * a; }
    figure(s, r.fig, MX + (CW - w) / 2, 1.6, w, a, r.alt);
    if (r.callout) callout(s, r.callout[0], r.callout[1], MX, 6.0, CW, 0.8);
  }
  s.addNotes(r.notes);
  return s;
}
N.results.forEach(resultSlide);

// ---------- Comparison table ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, N.compare.title, N.compare.sub);
  const hdr = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY }, align: "center" } });
  const rows = [[hdr("PR-AUC (mean ± SD)"), hdr("0%"), hdr("1%"), hdr("5%"), hdr("10%"), hdr("Δ 0→10%")],
    ...N.compare.rows.map((r, i) => r.map((c, j) => ({ text: c, options: {
      bold: j === 0, color: j === 5 ? ORANGE : INK, align: j ? "center" : "left",
      fill: { color: r[0].startsWith("Original") ? CARD : WHITE } } })))];
  s.addTable(rows, { x: MX, y: 1.65, w: CW, colW: [3.6, 1.6, 1.6, 1.6, 1.6, 2.33], fontFace: FONT, fontSize: 14,
    border: { type: "solid", pt: 0.75, color: RULE }, rowH: 0.42, valign: "middle", margin: 0.08 });
  bullets(s, N.compare.bullets, MX, 4.85, CW, 1.9, 14);
  s.addNotes(N.notes.compare);
}

// ---------- Limitations ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Threats to validity we are reporting, not hiding", "What these results can and cannot support");
  const cw2 = (CW - 0.3) / 2;
  [["Data", N.limits.data], ["Design", N.limits.design]].forEach(([h, items], i) => {
    const x = MX + i * (cw2 + 0.3);
    card(s, x, 1.65, cw2, 4.4);
    s.addText(h, { x: x + 0.25, y: 1.8, w: cw2 - 0.5, h: 0.35, fontFace: FONT, fontSize: 16, bold: true,
      color: NAVY, margin: 0, isTextBox: true });
    bullets(s, items, x + 0.25, 2.25, cw2 - 0.5, 3.7, 13.5);
  });
  callout(s, "Not claimed", N.limits.not_claimed, MX, 6.2, CW, 0.65);
  s.addNotes(N.notes.limits);
}

// ---------- Next ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Week 6: from results to paper", "What remains, in priority order");
  N.next.forEach(([h, d], i) => {
    const y = 1.7 + i * 1.0;
    s.addShape(pres.shapes.OVAL, { x: MX, y: y + 0.08, w: 0.6, h: 0.6, fill: { color: i < 3 ? TEAL : CARD },
      line: { color: i < 3 ? TEAL : RULE } });
    s.addText(String(i + 1), { x: MX, y: y + 0.08, w: 0.6, h: 0.6, fontFace: FONT, fontSize: 18, bold: true,
      color: i < 3 ? WHITE : NAVY, align: "center", valign: "middle", margin: 0, isTextBox: true });
    s.addText(h, { x: MX + 0.85, y, w: CW - 0.85, h: 0.38, fontFace: FONT, fontSize: 16, bold: true, color: INK,
      margin: 0, isTextBox: true });
    s.addText(d, { x: MX + 0.85, y: y + 0.38, w: CW - 0.85, h: 0.45, fontFace: FONT, fontSize: 13, color: MUTED,
      margin: 0, valign: "top", isTextBox: true });
  });
  callout(s, "Ask", N.ask, MX, 6.3, CW, 0.6);
  s.addNotes(N.notes.next);
}

// ---------- Backup ----------
N.backup.forEach((r) => resultSlide(r));

// ---------- References ----------
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "References");
  s.addText(N.refs.map((r, i) => ({ text: `[${i + 1}]  ${r}`, options: { breakLine: i < N.refs.length - 1 } })),
    { x: MX, y: 1.2, w: CW, h: 5.6, fontFace: FONT, fontSize: 11.5, color: INK, valign: "top",
      paraSpaceAfter: 6, margin: 0, isTextBox: true });
  s.addNotes("Leave this up during questions.");
}

pres.writeFile({ fileName: path.join(__dirname, "Progress_Update_Mehta_Zacharia.pptx") })
  .then((f) => console.log("wrote", f));
