// Build Minyan's two slides for the team's final talk (2026-12-14). They go right after slide 03 of the team deck
// (Hana's "Capstone-ELM" deck): 04 fake titles and 05 asking differently. The layout is the team deck's, measured
// from its PDF (10 x 5.625 in; section label 10 pt, title 16 pt, grey subtitle 10 pt, body 9.5 pt, a takeaway bar
// with a blue strip at y 4.80-5.26, footer 7 pt), set in Arial instead of the team's Noto Sans KR, which this PC
// lacks (Arial is the wider of the two, so the text also fits in Noto Sans KR). Numbers are read from
// data/outputs/*/analysis and RESULTS.md, failing loudly when a line has changed; the examples are quoted from
// RESULTS.md section 10.
//
// The speaker notes come from docs/slides/Team_final_Minyan_script.md (its "## Script" part, one "### NN" block per
// slide), so the slides and the written script cannot drift apart.
//
//   node tools/slides/build_team_final.js   -> docs/slides/Team_final_Minyan_slides.pptx
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const JSZip = require("jszip");

const ROOT = path.resolve(__dirname, "..", "..");
const OUTPUTS = path.join(ROOT, "data", "outputs");
const S5 = path.join(OUTPUTS, "s5", "analysis");
const RESULTS = path.join(ROOT, "RESULTS.md");
const FONT = "Arial", MONO = "Consolas";
const OUT = process.env.OUT || path.join(ROOT, "docs", "slides", "Team_final_Minyan_slides.pptx");
const SCRIPT_MD = path.join(ROOT, "docs", "slides", "Team_final_Minyan_script.md");

// The team deck's colours (from its PDF), plus the bar colours of our charts.
const C = {
  blue: "5B6CFF", dblue: "3442C8", tint: "EEF0FF", text: "191919", body: "555555", muted: "8A8A8A", border: "C9CEF5",
  white: "FFFFFF", code: "F3F4F6", orange: "E6550D", gray: "A3A8B3", lblue: "A9B2FF",
};

// ---- reading the analysis files ------------------------------------------------------------------
const read = (file) => fs.readFileSync(file, "utf8");

// The markdown tables of an analysis file whose first column is `first`, in file order, as row objects.
function tables(file, first) {
  const found = [];
  let cur = null;
  for (const line of read(file).split(/\r?\n/)) {
    if (!line.startsWith("|")) { cur = null; continue; }
    const cells = line.slice(1, line.lastIndexOf("|")).split("|").map((c) => c.trim());
    if (!cur) { cur = { cols: cells, rows: [] }; found.push(cur); }
    else if (!cells.every((c) => /^:?-+:?$/.test(c))) cur.rows.push(Object.fromEntries(cur.cols.map((c, i) => [c, cells[i]])));
  }
  const hits = found.filter((t) => t.cols[0] === first).map((t) => t.rows);
  if (!hits.length) throw new Error(`${path.basename(file)}: no table whose first column is "${first}"`);
  return hits;
}

// The groups of a regular expression in a file (numbers where they look like numbers); fails loudly when the
// text has changed.
function grab(file, re) {
  const m = read(file).match(re);
  if (!m) throw new Error(`${path.basename(file)}: no match for ${re}`);
  return m.slice(1).map((g) => (/^[\d.]+$/.test(g) ? +g : g));
}

function find(rows, pred, what) {
  const r = rows.find(pred);
  if (!r) throw new Error(`missing row: ${what}`);
  return r;
}

const f1 = (x) => (+x).toFixed(1);
const pct = (x) => `${Math.round(100 * x)}%`;

// ---- numbers -------------------------------------------------------------------------------------
const ALL = "all (n = 6,374)";

// Recall of single answers on the 6,374 test papers (chat, bib3, list3 and the Gemma 4 checkpoints).
const BIBCHAT = path.join(S5, "session5_bibchat.md");
const answers = tables(BIBCHAT, "answers")[0];
const ans = (name) => +find(answers, (r) => r.answers === name, name)[ALL];
const Q = { chat: ans("Qwen3-32B, chat"), bib3: ans("Qwen3-32B, bib3 (first run, 11-18)") };
const G = { chat: ans("Gemma 4 31B, chat"), base: ans("Gemma 4 31B base, bib3"), list3: ans("Gemma 4 31B base, list3") };

// Picking among 50 chat samples: count + reverse check, and with the probe (the white-box selector).
const PROBE = path.join(OUTPUTS, "s5_a100", "analysis", "session5_probe.md");
const probeUnit = find(tables(PROBE, "papers")[0], (r) => r.papers === "all", "probe, all papers");
const sel = +probeUnit["recall %, count + reverse"], selProbe = +probeUnit["recall %, + probe"];

// Fake titles: the existence check, Qwen3-32B (FP8) multiple choice and true names, Qwen3.8 in bf16, Gemma 4 base.
const [nChecked, nExact] = grab(path.join(S5, "fake_title_check.md"), /([\d,]+) fake titles checked: an exact title match \(normalized\) for (\d+)/);
const NEW = path.join(S5, "session5_new.md");
const [mcFake, mcReal] = grab(NEW, /L1 multiple choice, 716 test papers: known with the fake title ([\d.]+) against ([\d.]+) with the real one/);
const [qReal] = grab(RESULTS, /^\| real title \(6,374\) \| ([\d.]+) \|/m);
const [qFake] = grab(RESULTS, /^\| fake title, same papers \| ([\d.]+) \|/m);
const [qParaReal] = grab(RESULTS, /^\| real title \(the 1,436 with a paraphrase\) \| ([\d.]+) \|/m);
const [qPara] = grab(RESULTS, /^\| paraphrase, same papers \| ([\d.]+) \|/m);
const [q38Fake, q38Real] = grab(RESULTS, /Qwen3\.8 keeps half of its true names in bib3 with the fake title \(([\d.]+)\s+against ([\d.]+) per 100 papers/);
const [q38Para, q38ParaReal] = grab(RESULTS, /A paraphrase costs Qwen3\.8 \d+% of its bib3 true names \(([\d.]+)\s+against\s+([\d.]+)\)/);
const [gFake, gReal] = grab(BIBCHAT, /Gemma 4 31B base, bib3 with part A's fake[\s\S]*?- fake title: true \/ 100 ([\d.]+) against ([\d.]+)/);
const [gPara, gParaReal] = grab(BIBCHAT, /Gemma 4 31B base, bib3 with part A's fake[\s\S]*?- paraphrased title: true \/ 100 ([\d.]+) against ([\d.]+)/);
const kept = { mc: mcFake / mcReal, q: qFake / qReal, qPara: qPara / qParaReal, q38: q38Fake / q38Real,
  q38Para: q38Para / q38ParaReal, g: gFake / gReal, gPara: gPara / gParaReal };

// What the script says must still hold.
const checks = [
  [nChecked === "292" || nChecked === 292, `292 fake titles checked (file: ${nChecked})`], [nExact === 0, "no fake title exists"],
  [pct(kept.mc) === "88%", `88% of multiple choice kept (${pct(kept.mc)})`], [pct(kept.q) === "43%", `43% of true names kept (${pct(kept.q)})`],
  [pct(kept.qPara) === "86%", `86% kept with a reworded title (${pct(kept.qPara)})`],
  [Math.abs(kept.q38 - kept.q) < 0.1 && Math.abs(kept.g - kept.q) < 0.1, "the other models behave the same way"],
  [f1(Q.bib3) === "5.6" && f1(Q.chat) === "3.1", "Qwen3-32B: 5.6 against 3.1"], [f1(selProbe) === "5.2" && selProbe < Q.bib3, "best picking 5.2, below BibTeX"],
  [f1(G.base) === "10.4" && f1(G.chat) === "1.6" && f1(G.list3) === "4.3", "Gemma 4: 10.4, 1.6, 4.3"],
];
for (const [ok, what] of checks) if (!ok) throw new Error(`the script no longer matches the data: ${what}`);

// ---- speaker notes from the written script ------------------------------------------------------
function scriptParts() {
  const md = read(SCRIPT_MD).replace(/\r\n/g, "\n");
  const body = md.split(/^## Script$/m)[1];
  if (!body) throw new Error("script: no '## Script' section");
  return body.split(/^### /m).slice(1).map((block) => {
    const [head, ...rest] = block.split("\n");
    const paragraphs = rest.join("\n").split(/\n\s*\n/).map((p) => p.replace(/\s*\n\s*/g, " ").trim())
      .filter((p) => p && !/^\*About [\d.]+ min\*$/.test(p));
    return { num: head.slice(0, 2), title: head.slice(3).trim(), paragraphs };
  });
}
const parts = scriptParts();
if (parts.map((p) => p.num).join() !== "04,05") throw new Error("script: expected parts 04 and 05");

// ---- deck ----------------------------------------------------------------------------------------
const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";
pres.title = "Minyan Xu: fake titles and asking differently (team final talk, slides 04-05)";
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
pres.defineSlideMaster({
  title: "TEAM_CONTENT",
  background: { color: C.white },
  objects: [{ text: { text: "CS 7980  ·  Enhancing Memory of LLMs", options: {
    x: 0.4, y: 5.36, w: 5.0, h: 0.18, fontFace: FONT, fontSize: 7, color: C.muted, margin: 0, valign: "middle" } } }],
});

const T = (o) => ({ fontFace: FONT, margin: 0, isTextBox: true, ...o });
const notes = [];

// The team deck's frame: section label, presenter, title, grey subtitle, takeaway bar, page number.
function frame(slide, no, section, title, subtitle, key) {
  slide.addText(`${no}  ${section}`, T({ x: 0.4, y: 0.16, w: 5.5, h: 0.22, fontSize: 10, bold: true, color: C.blue, valign: "middle", objectName: "Section label" }));
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.75, y: 0.14, w: 1.85, h: 0.3, rectRadius: 0.06,
    fill: { color: C.tint }, line: { color: C.tint }, objectName: "Presenter pill" });
  slide.addText([{ text: "Presenter  ", options: { color: C.muted } }, { text: "Minyan Xu", options: { bold: true, color: C.dblue } }],
    T({ x: 7.75, y: 0.14, w: 1.85, h: 0.3, fontSize: 9, align: "center", valign: "middle", objectName: "Presenter" }));
  slide.addText(title, T({ x: 0.4, y: 0.51, w: 9.2, h: 0.27, fontSize: 16, bold: true, color: C.text, valign: "middle", objectName: "Title" }));
  slide.addText(subtitle, T({ x: 0.4, y: 0.86, w: 9.2, h: 0.22, fontSize: 10, color: C.muted, valign: "middle", objectName: "Subtitle" }));
  slide.addShape(pres.shapes.RECTANGLE, { x: 0.4, y: 4.8, w: 9.2, h: 0.46, fill: { color: C.tint }, line: { color: C.tint, width: 0 }, objectName: "Takeaway bar" });
  slide.addShape(pres.shapes.RECTANGLE, { x: 0.4, y: 4.8, w: 0.06, h: 0.46, fill: { color: C.blue }, line: { color: C.blue, width: 0 }, objectName: "Takeaway strip" });
  slide.addText([{ text: "Takeaway: ", options: { bold: true, color: C.blue } }, { text: key, options: { color: C.text } }],
    T({ x: 0.58, y: 4.8, w: 8.95, h: 0.46, fontSize: 9.5, valign: "middle", objectName: "Takeaway" }));
  slide.addText(no, T({ x: 9.05, y: 5.36, w: 0.55, h: 0.18, fontSize: 7, color: C.muted, align: "right", valign: "middle", objectName: "Page number" }));
}

// The slide's part of the written script, as its speaker notes.
function addNotes(slide, no) {
  const part = parts[notes.length];
  if (part.num !== no) throw new Error(`notes: slide ${no} got script part ${part.num}`);
  const text = part.paragraphs.join("\n\n");
  slide.addNotes(text);
  notes.push({ num: no, title: part.title, text });
}

// A white box with the team deck's lavender border (its "test" boxes), or a tinted panel.
function box(slide, x, y, w, h, name) {
  slide.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: C.white }, line: { color: C.border, width: 0.75 }, objectName: name });
}
function panel(slide, x, y, w, h, name) {
  slide.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: C.tint }, line: { color: C.tint, width: 0 }, objectName: name });
}
// A capitalised blue label, as in the team deck's panels.
function label(slide, x, y, w, text) {
  slide.addText(text, T({ x, y, w, h: 0.22, fontSize: 9.5, bold: true, color: C.blue, valign: "middle" }));
}
function chartTitle(slide, x, y, w, text) {
  slide.addText(text, T({ x, y, w, h: 0.22, fontSize: 9.5, bold: true, color: C.text, valign: "middle" }));
}

const axis = { catAxisLabelColor: C.body, valAxisLabelColor: C.muted, catAxisLabelFontFace: FONT, valAxisLabelFontFace: FONT,
  catAxisLabelFontSize: 8, valAxisLabelFontSize: 7, catGridLine: { style: "none" }, catAxisLineShow: false, valAxisLineShow: false,
  dataLabelFontFace: FONT, dataLabelFontSize: 8, dataLabelColor: C.body, legendFontFace: FONT, legendFontSize: 8, legendColor: C.body,
  valAxisHidden: true, valGridLine: { style: "none" }, showValue: true };

// ------------------------------------------------------------------ 04 Fake titles
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "04", "Fake titles", "Fake Titles: Multiple Choice Holds Up, True Names Do Not",
    `Each paper also gets a fake title on the same topic; no such paper exists (none of ${nChecked} checked is on Semantic Scholar)`,
    "most multiple-choice “knowing” is knowledge of the field. Memory of the paper itself shows in the names the model writes, and it is much rarer.");
  // Qwen3-32B (FP8) BibTeX answers to the real and the fake title (RESULTS.md 10A).
  box(s, 0.4, 1.2, 4.55, 1.2, "Example: the field");
  s.addText("“General theory of natural equivalences” (1945)", T({ x: 0.55, y: 1.27, w: 4.3, h: 0.22, fontSize: 9.5, bold: true, color: C.text, valign: "middle" }));
  s.addText([{ text: "Fake: ", options: { bold: true, color: C.body } }, { text: "“A categorical approach to functorial transformations”", options: { color: C.body } }],
    T({ x: 0.55, y: 1.51, w: 4.3, h: 0.22, fontSize: 8.5, valign: "middle" }));
  s.addText([{ text: "Both titles  →  ", options: { color: C.muted } }, { text: "Samuel Eilenberg; Saunders MacLane", options: { bold: true, color: C.text } }],
    T({ x: 0.55, y: 1.77, w: 4.3, h: 0.24, fontSize: 9, valign: "middle" }));
  s.addText("The same answer: knowing the field is enough", T({ x: 0.55, y: 2.06, w: 4.3, h: 0.22, fontSize: 8.5, bold: true, color: C.blue, valign: "middle" }));

  box(s, 0.4, 2.52, 4.55, 1.8, "Example: the paper");
  s.addText("“TreeDyn: towards dynamic graphics and annotations for analyses of trees” (2006)", T({ x: 0.55, y: 2.59, w: 4.3, h: 0.4, fontSize: 9.5, bold: true, color: C.text, valign: "middle" }));
  s.addText([{ text: "Fake: ", options: { bold: true, color: C.body } }, { text: "“VisualPhylo: interactive exploration and annotation of phylogenetic trees”", options: { color: C.body } }],
    T({ x: 0.55, y: 3.02, w: 4.3, h: 0.36, fontSize: 8.5, valign: "middle" }));
  s.addText([{ text: "Real title  →  ", options: { color: C.muted } }, { text: "4 of its 5 authors", options: { bold: true, color: C.dblue } }],
    T({ x: 0.55, y: 3.44, w: 4.3, h: 0.24, fontSize: 9, valign: "middle" }));
  s.addText([{ text: "Fake title  →  ", options: { color: C.muted } }, { text: "none of them", options: { bold: true, color: C.orange } }],
    T({ x: 0.55, y: 3.7, w: 4.3, h: 0.24, fontSize: 9, valign: "middle" }));
  s.addText("This answer comes from the paper itself", T({ x: 0.55, y: 3.99, w: 4.3, h: 0.22, fontSize: 8.5, bold: true, color: C.blue, valign: "middle" }));
  s.addText("Both examples: Qwen3-32B’s BibTeX answers (8-bit weights).", T({ x: 0.4, y: 4.42, w: 4.55, h: 0.2, fontSize: 7.5, color: C.muted, valign: "middle" }));

  panel(s, 5.15, 1.2, 4.45, 1.3, "Qwen3-32B");
  label(s, 5.3, 1.27, 4.2, "QWEN3-32B: REAL TITLE → FAKE TITLE");
  [[1.53, pct(kept.mc), `of the multiple-choice score kept: it picks the true author list for ${pct(mcReal)} → ${pct(mcFake)} of papers`, C.dblue],
    [1.99, pct(kept.q), `of the true names kept: ${f1(qReal)} → ${f1(qFake)} per 100 papers in its BibTeX answers`, C.orange]]
    .forEach(([y, big, text, col]) => {
      s.addText(big, T({ x: 5.3, y, w: 0.85, h: 0.42, fontSize: 20, bold: true, color: col, valign: "middle" }));
      s.addText(text, T({ x: 6.2, y, w: 3.3, h: 0.42, fontSize: 8.5, color: C.body, valign: "middle" }));
    });
  chartTitle(s, 5.15, 2.62, 4.45, "True names kept with a changed title (BibTeX answers)");
  const cats = ["Qwen3-32B", "Qwen3.8-27B", "Gemma 4 base"];
  s.addChart(pres.charts.BAR, [
    { name: "Fake title (same topic)", labels: cats, values: [kept.q, kept.q38, kept.g] },
    { name: "Reworded title", labels: cats, values: [kept.qPara, kept.q38Para, kept.gPara] },
  ], { ...axis, x: 5.05, y: 2.84, w: 4.6, h: 1.86, barDir: "bar", barGrouping: "clustered", barGapWidthPct: 45,
    chartColors: [C.orange, C.blue], dataLabelPosition: "outEnd", dataLabelFormatCode: "0%", catAxisOrientation: "maxMin",
    valAxisMinVal: 0, valAxisMaxVal: 1.18, showLegend: true, legendPos: "b" });
  addNotes(s, "04");
}

// ------------------------------------------------------------------ 05 Asking differently
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "05", "Asking differently", "Asking Differently: One BibTeX Answer Beats Picking Among 50",
    "6,374 test papers · Recall = 1 − HR2 · one greedy answer per question, except the picking rows",
    "the chat answer understates what the model remembers. Asked as a BibTeX entry, one answer scores higher than picking among 50 samples.");
  box(s, 0.4, 1.2, 4.55, 3.5, "How we ask");
  label(s, 0.55, 1.27, 4.3, "HOW WE ASK  ·  QWEN3-32B’S ANSWERS");
  s.addText("Chat question", T({ x: 0.55, y: 1.57, w: 4.3, h: 0.2, fontSize: 9, bold: true, color: C.text, valign: "middle" }));
  s.addShape(pres.shapes.RECTANGLE, { x: 0.55, y: 1.81, w: 4.25, h: 0.42, fill: { color: C.code }, line: { color: C.code, width: 0 } });
  s.addText("Who are the authors of the paper titled ‘Bidirectional recurrent neural networks’ which was published in 1997?",
    T({ x: 0.63, y: 1.81, w: 4.1, h: 0.42, fontSize: 8.5, color: C.body, valign: "middle" }));
  s.addShape(pres.shapes.RECTANGLE, { x: 0.55, y: 2.31, w: 4.25, h: 0.32, fill: { color: C.white }, line: { color: C.orange, width: 1 } });
  s.addText([{ text: "Shun-ichi Amari; Shunji Kurita", options: { bold: true, color: C.text } }, { text: "    both invented", options: { bold: true, color: C.orange, fontSize: 8 } }],
    T({ x: 0.65, y: 2.31, w: 4.1, h: 0.32, fontSize: 9, valign: "middle" }));

  s.addText("BibTeX entry, after three complete example entries", T({ x: 0.55, y: 2.84, w: 4.3, h: 0.2, fontSize: 9, bold: true, color: C.text, valign: "middle" }));
  s.addShape(pres.shapes.RECTANGLE, { x: 0.55, y: 3.08, w: 4.25, h: 0.86, fill: { color: C.code }, line: { color: C.code, width: 0 } });
  const code = { fontFace: MONO, color: C.body };
  s.addText([
    { text: "@article{paper,", options: { ...code, breakLine: true } },
    { text: "  title = {Bidirectional recurrent neural networks},", options: { ...code, breakLine: true } },
    { text: "  year = {1997},", options: { ...code, breakLine: true } },
    { text: "  author = {", options: code },
    { text: "Schuster, Mike and Paliwal, Kuldip K.}", options: { fontFace: MONO, bold: true, color: C.dblue } },
  ], T({ x: 0.63, y: 3.12, w: 4.15, h: 0.78, fontSize: 8, valign: "middle", lineSpacingMultiple: 1.05 }));
  s.addText([{ text: "Both true authors", options: { bold: true, color: C.dblue } }, { text: "  ·  the model writes the part in blue", options: { color: C.muted } }],
    T({ x: 0.55, y: 4.02, w: 4.3, h: 0.24, fontSize: 9, valign: "middle" }));
  s.addText("The three example entries are complete entries of other papers, in the same format.",
    T({ x: 0.55, y: 4.32, w: 4.3, h: 0.28, fontSize: 8, color: C.muted, valign: "middle" }));

  chartTitle(s, 5.15, 1.2, 4.45, "Recall (%), 6,374 test papers");
  const rows = [
    ["Qwen3-32B · chat question", Q.chat, C.gray],
    ["Qwen3-32B · picking among 50 samples", sel, C.lblue],
    ["Qwen3-32B · picking + hidden-state probe", selProbe, C.lblue],
    ["Qwen3-32B · BibTeX entry", Q.bib3, C.dblue],
    ["Gemma 4 chat version · chat question", G.chat, C.gray],
    ["Gemma 4 base version · publication list", G.list3, C.lblue],
    ["Gemma 4 base version · BibTeX entry", G.base, C.dblue],
  ];
  s.addChart(pres.charts.BAR, [{ name: "Recall", labels: rows.map((r) => r[0]), values: rows.map((r) => r[1]) }],
    { ...axis, x: 5.05, y: 1.42, w: 4.6, h: 2.32, barDir: "bar", barGapWidthPct: 40, chartColors: rows.map((r) => r[2]),
      dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", catAxisOrientation: "maxMin", valAxisMinVal: 0, valAxisMaxVal: 12.6, showLegend: false });
  panel(s, 5.15, 3.82, 4.45, 0.88, "Gemma 4");
  s.addText([{ text: `Gemma 4’s base version, before chat tuning: ${f1(G.base)}%`, options: { bold: true, color: C.dblue } },
    { text: ` from one BibTeX answer, against ${f1(G.chat)}% for its chat version’s chat answer. A publication list gives the same base model ${f1(G.list3)}%, so most of the gain is the BibTeX form.`, options: { color: C.body } }],
    T({ x: 5.3, y: 3.82, w: 4.18, h: 0.88, fontSize: 8.5, valign: "middle" }));
  addNotes(s, "05");
}

// pptxgenjs gives chart text a Latin font only; WPS then draws ’ and ± in chart labels with the theme's Chinese
// font, so name the same font for East Asian and complex scripts too.
async function writeDeck() {
  const zip = await JSZip.loadAsync(await pres.write({ outputType: "nodebuffer" }));
  for (const name of Object.keys(zip.files).filter((n) => /^ppt\/charts\/chart\d+\.xml$/.test(n))) {
    const xml = (await zip.file(name).async("string"))
      .replace(/<a:latin typeface="([^"]+)"\/>(?!<a:ea)/g, '<a:latin typeface="$1"/><a:ea typeface="$1"/><a:cs typeface="$1"/>');
    zip.file(name, xml);
  }
  // Folder entries in the ZIP have made decks fail to open through cloud services; keep files only.
  const flat = new JSZip();
  for (const [name, entry] of Object.entries(zip.files)) {
    if (!entry.dir) flat.file(name, await entry.async("nodebuffer"), { createFolders: false });
  }
  fs.writeFileSync(OUT, await flat.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  return OUT;
}

writeDeck().then((f) => {
  console.log(`wrote ${f}`);
  const words = (t) => t.split(/\s+/).filter(Boolean).length;
  const total = notes.reduce((n, sl) => n + words(sl.text), 0);
  console.log(`${notes.length} slides, notes ${total} words (about ${(total / 140).toFixed(1)} min at 140 words a minute)`);
  notes.forEach((sl) => console.log(`  ${sl.num} ${sl.title}: ${words(sl.text)} words`));
  console.log(`numbers: MC kept ${pct(kept.mc)} (${mcReal} -> ${mcFake}), names kept ${pct(kept.q)} (${qReal} -> ${qFake}), reworded ${pct(kept.qPara)}, ` +
    `Qwen3.8 ${pct(kept.q38)}/${pct(kept.q38Para)}, Gemma ${pct(kept.g)}/${pct(kept.gPara)}; Q chat ${Q.chat} bib3 ${Q.bib3} sel ${sel} +probe ${selProbe}; ` +
    `G chat ${G.chat} list3 ${G.list3} bib3 ${G.base}`);
});
