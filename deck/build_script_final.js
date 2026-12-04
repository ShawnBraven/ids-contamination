// Printed 15-minute final script, built from script_final.json (the same source as
// the deck's speaker notes). Run from deck/: node build_script_docx.js
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType,
  AlignmentType, BorderStyle, LevelFormat, HeadingLevel,
} = require("docx");

const S = require("./script_final.json");
const NAVY = "003466", TEAL = "0F8B8D", MUTED = "5B6675", CARD = "F1F4F7";
const FONT = "Calibri";
const words = (t) => t.split(/\s+/).filter(Boolean).length;
const total = S.slides.reduce((a, s) => a + words(s.text), 0);

const p = (runs, opts = {}) => new Paragraph({ children: Array.isArray(runs) ? runs : [runs], ...opts });
const t = (text, o = {}) => new TextRun({ text, font: FONT, ...o });

// Timing table: one row per slide.
const W = [900, 1500, 5160, 1800];  // sums to 9360 = 6.5" text width on US Letter
const cell = (text, w, o = {}) => new TableCell({
  width: { size: w, type: WidthType.DXA },
  shading: o.head ? { type: ShadingType.CLEAR, fill: NAVY, color: "auto" } : (o.alt ? { type: ShadingType.CLEAR, fill: CARD, color: "auto" } : undefined),
  margins: { top: 60, bottom: 60, left: 100, right: 100 },
  children: [p(t(text, { size: 20, bold: !!o.head, color: o.head ? "FFFFFF" : "1E293B" }))],
});
const timing = new Table({
  width: { size: 9360, type: WidthType.DXA },
  columnWidths: W,
  rows: [
    new TableRow({ tableHeader: true, children: ["Slide", "Time", "Topic", "Words"].map((h, i) => cell(h, W[i], { head: true })) }),
    ...S.slides.map((s, k) => new TableRow({ children: [
      cell(String(s.n), W[0], { alt: k % 2 === 0 }), cell(s.time, W[1], { alt: k % 2 === 0 }),
      cell(s.heading, W[2], { alt: k % 2 === 0 }), cell(String(words(s.text)), W[3], { alt: k % 2 === 0 }),
    ] })),
  ],
});

const children = [
  p(t(`PRESENTATION SCRIPT  ·  ${S.minutes} MINUTES`, { size: 20, bold: true, color: TEAL })),
  p(t(S.title, { size: 36, bold: true, color: NAVY }), { spacing: { after: 80 } }),
  p(t(`Aditya Mehta & Joshua Zacharia  ·  Northern Arizona University, SICCS  ·  ${S.subtitle}`, { size: 20, color: MUTED }), { spacing: { after: 240 } }),
  p(t("How to use this script", { size: 26, bold: true, color: NAVY }), { spacing: { before: 120, after: 80 } }),
  ...[
    `${S.slides.length} slides, ${total} spoken words: about ${Math.round(total / 125)} minutes at a relaxed pace (125 words a minute), inside the ${S.minutes}-minute limit.`,
    "The same text is in each slide's speaker notes in the PowerPoint file (Presenter View shows it).",
    "Timestamps are cumulative targets. If you are behind at slide 8, shorten slides 12 and 15 to their first and last sentence.",
    "Pause briefly after each slide title; the titles state the finding on their own.",
  ].map((x) => p(t(x, { size: 22 }), { numbering: { reference: "bul", level: 0 }, spacing: { after: 60 } })),
  p(t(""), { spacing: { after: 120 } }),
  timing,
];

S.slides.forEach((s) => {
  children.push(
    p([t(`Slide ${s.n} — ${s.heading}`, { size: 28, bold: true, color: NAVY })],
      { spacing: { before: 360, after: 60 }, keepNext: true }),
    p(t(`${s.time}   ·   ${words(s.text)} words`, { size: 20, color: TEAL, bold: true }), { spacing: { after: 100 }, keepNext: true }),
    p(t(s.text, { size: 24 }), { spacing: { after: 120, line: 320 } }),
  );
});

children.push(
  p(t("Likely questions and short answers", { size: 28, bold: true, color: NAVY }),
    { spacing: { before: 480, after: 120 }, keepNext: true,
      border: { top: { style: BorderStyle.SINGLE, size: 6, color: "D5DBE2", space: 12 } } }),
);
S.qa.forEach(([q, a], i) => {
  children.push(
    p(t(`Q${i + 1}. ${q}`, { size: 22, bold: true }), { spacing: { before: 160, after: 40 }, keepNext: true }),
    p(t(a, { size: 22 }), { spacing: { after: 80 } }),
  );
});

const doc = new Document({
  creator: "Aditya Mehta, Joshua Zacharia",
  title: "Final presentation script",
  styles: { default: { document: { run: { font: FONT, size: 22 } } } },
  numbering: { config: [{ reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•",
    alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 240 } } } }] }] },
  sections: [{ properties: { page: { size: { width: 12240, height: 15840 },
    margin: { top: 1080, bottom: 1080, left: 1440, right: 1440 } } }, children }],
});

const out = path.join(__dirname, "Presentation_Script_Final_Mehta_Zacharia.docx");
Packer.toBuffer(doc).then((b) => { fs.writeFileSync(out, b); console.log("wrote", out, `(${total} words)`); });
