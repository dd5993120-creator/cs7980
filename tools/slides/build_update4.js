// Build Minyan's slides for Update 4 (2026-11-30), in the template of build_update3.js (10 x 5.625 in,
// Arial, blue accent 5B6CFF, presenter pill, the slide's question under the title, key-message bar, page
// number = section number). They cover the work since Update 3 (11/16): how we ask (session 4, all papers)
// and session 5's votes across formats, first author first, invented titles, exposure counts and the newer
// model. Numbers are read from data/outputs/*/analysis (and from RESULTS.md for the invented-title name
// counts); the examples were checked against the models' answers on 2026-11-30.
//
//   node tools/slides/build_update4.js   -> docs/slides/Generate_then_Select_Update4.pptx and _script.md
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const JSZip = require("jszip");

const ROOT = path.resolve(__dirname, "..", "..");
const OUTPUTS = path.join(ROOT, "data", "outputs");
const A1 = path.join(OUTPUTS, "g4_bf16", "analysis");
const A4 = path.join(OUTPUTS, "s4all", "analysis");
const A5 = path.join(OUTPUTS, "s5", "analysis");
const FONT = "Arial";
const OUT = process.env.OUT || path.join(ROOT, "docs", "slides", "Generate_then_Select_Update4.pptx");

const C = {
  blue: "5B6CFF", dblue: "3442C8", tint: "EEF0FF", gray: "F3F4F6", coral: "E2614A", coralTint: "FFF1ED",
  text: "191919", body: "333333", muted: "8A8A8A", line: "A1A1A1", border: "E5E7EB", white: "FFFFFF", slate: "4B5563",
  bar: "B8BCC6",
};

// ---- reading the analysis files ------------------------------------------------------------------
const read = (file) => fs.readFileSync(file, "utf8");

function splitCsvLine(line) {
  const cells = [];
  let cur = "", quoted = false;
  for (const ch of line) {
    if (quoted) { if (ch === '"') quoted = false; else cur += ch; }
    else if (ch === '"') quoted = true;
    else if (ch === ",") { cells.push(cur); cur = ""; }
    else cur += ch;
  }
  cells.push(cur);
  return cells;
}

function csv(file) {
  const [head, ...rows] = read(file).trim().split(/\r?\n/);
  const cols = splitCsvLine(head);
  return rows.map((r) => { const cells = splitCsvLine(r); return Object.fromEntries(cols.map((c, i) => [c, cells[i]])); });
}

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

// A number captured by a regular expression in a file; fails loudly when the text has changed.
function grab(file, re, group = 1) {
  const m = read(file).match(re);
  if (!m) throw new Error(`${path.basename(file)}: no match for ${re}`);
  return +m[group];
}

function find(rows, pred, what) {
  const r = rows.find(pred);
  if (!r) throw new Error(`missing row: ${what}`);
  return r;
}

const f1 = (x) => (+x).toFixed(1);
const num = (n) => n.toLocaleString("en-US");

// ---- numbers -------------------------------------------------------------------------------------
// Recap (sessions 1-3): the chat prompt's answers on all 9,108 papers, and the L1 multiple choice.
const greedy = csv(path.join(A1, "greedy_scores.csv"));
const namedTrue = greedy.filter((r) => +r.m >= 1).length / greedy.length;
const picked = +find(csv(path.join(A1, "session3_ladder.csv")), (r) => r.level === "L1" && r.condition === "standard", "L1")[">=3 of 4"];

// How we ask (session 4 on all papers); recall = 1 - HR2, in %.
const s4 = csv(path.join(A4, "session4_full.csv"));
const METHOD = { chat: "default answer", cot: "thinking mode (CoT), 1 answer",
  sel: "count + reverse, p >= 0.1 (top 1 always) (tuned)", bib3: "default answer, BibTeX, 3 examples (bib3)" };
const ALL = "test, all", KNOWN = "test, known (L1)";
const s4row = (papers, m) => find(s4, (r) => r.papers === papers && r.method === METHOD[m], `${papers} / ${m}`);
const recall = (papers, m) => +s4row(papers, m)["recall %"];
const nAll = +s4row(ALL, "chat").n, nKnown = +s4row(KNOWN, "chat").n;
const byBin = csv(path.join(A4, "formats_by_bin.csv"));
const topBin = find(byBin, (r) => r.citation_bin === "4097+", "4097+");
const lowBins = byBin.slice(0, byBin.findIndex((r) => r.citation_bin === "65-128"));
const lowMax = Math.max(...lowBins.flatMap((r) => [+r.default, +r.select, +r.bibtex]));

// Votes across the five formats (session 5, no new generation).
const AGREE = path.join(A5, "agree.md");
const votes = tables(AGREE, "vote")[0].map((r) => ({ k: +r.vote, share: +r["true share"], names: +r.names }));
const rules = tables(AGREE, "rule")[0];
const vote2 = find(rules, (r) => r.rule === "vote" && +r.k === 2, "vote k = 2");
const bib3g = find(rules, (r) => r.rule === "bib3 greedy", "bib3 greedy");

// First author first (session 5, part B).
const QWEN = path.join(A5, "session5_qwen.md");
const partB = tables(QWEN, "method")[0];
const gainB = (prefix, papers = "all") => +find(partB, (r) => r.method.startsWith(prefix) && r.papers === papers, prefix)["gain over bib3"].split(" ")[0];
const firstTop = grab(QWEN, /the most sampled first name is a true author for ([\d.]+)% of papers/);
const firstTop3 = grab(QWEN, /a true author is among the top 3 for ([\d.]+)%/);
const cueShare = grab(QWEN, /- all: [\d,]+ papers; after the true first author ([\d.]+)%/);
const bibShare = grab(QWEN, /- all: [\d,]+ papers; after the true first author [\d.]+%, in bib3's answer ([\d.]+)%/);
const gMost = gainB("continue from the most sampled first name");
const gBest = gainB("continue from the best of the top 3 by p, when");
const gBestHard = gainB("continue from the best of the top 3 by p, when", "hard-known");
const gOracle = gainB("oracle: best of the three continuations");

// Invented titles (session 5, part A): Qwen3-32B with 8-bit weights first, then Qwen3.8-27B (int4).
const NEW = path.join(A5, "session5_new.md");
const mc = [...read(NEW).matchAll(/L1 multiple choice, 716 test papers: known with the fake title ([\d.]+) against ([\d.]+) with the real one.*?with the title hidden ([\d.]+)/g)]
  .map((m) => ({ fake: +m[1], real: +m[2], hidden: +m[3] }));
const RESULTS = path.join(ROOT, "RESULTS.md");
const realNames = [...read(RESULTS).matchAll(/^\| real title \(6,374\) \| ([\d.]+) \|/gm)].map((m) => +m[1]);
const fakeNames = [...read(RESULTS).matchAll(/^\| fake title, same papers \| ([\d.]+) \|/gm)].map((m) => +m[1]);
if (mc.length !== 2 || realNames.length !== 2 || fakeNames.length !== 2) throw new Error("part A: expected two models");
const fp8 = read(NEW).match(/FP8 against bf16, bib3 \(6,374 test papers\): identical answers [\d.]+; recall ([\d.]+)% vs ([\d.]+)%/);
if (!fp8) throw new Error("session5_new.md: no FP8 line");
const keepMc = Math.round(100 * mc[0].fake / mc[0].real), keepNames = Math.round(100 * fakeNames[0] / realNames[0]);

// Exposure counts (session 5, part D) and the newer model.
const EXPO = path.join(A5, "exposure.md");
const expo = tables(EXPO, "expo_bin")[0];  // the first table is Qwen3-32B's
const noMention = grab(EXPO, /papers with no mention: ([\d.]+)%/);
const aucCit = grab(EXPO, /named_bib3: AUC of citations ([\d.]+), of mentions ([\d.]+)/, 1);
const aucMen = grab(EXPO, /named_bib3: AUC of citations ([\d.]+), of mentions ([\d.]+)/, 2);
const models = tables(NEW, "model")[0];
const q32 = find(models, (r) => r.model === "Qwen3-32B", "Qwen3-32B");
const q38 = find(models, (r) => r.model === "Qwen3.8-27B (int4)", "Qwen3.8-27B (int4)");
const q38hot = grab(NEW, /## Qwen3\.8-27B \(int4\)[\s\S]*?hot \(513\+\) \(1,339\): recall chat [\d.]+%, bib3 [\d.]+%, gain \+([\d.]+)/);

// ---- deck ----------------------------------------------------------------------------------------
const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";
pres.title = "Generate-then-Select: Update 4";
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
pres.defineSlideMaster({
  title: "TEAM_CONTENT",
  background: { color: C.white },
  objects: [{ text: { text: "CS 7980  ·  Enhancing Memory of LLMs", options: {
    x: 0.5, y: 5.25, w: 4.5, h: 0.22, fontFace: FONT, fontSize: 7, color: C.muted, margin: 0, valign: "middle" } } }],
});

const T = (o) => ({ fontFace: FONT, margin: 0, isTextBox: true, ...o });

const script = [];
let current = null;

function frame(slide, no, section, title, key) {
  current = { num: no, section, title };
  slide.addText([{ text: no, options: { bold: true, color: C.blue } }, { text: `  ${section}`, options: { color: C.muted } }],
    T({ x: 0.5, y: 0.26, w: 4, h: 0.25, fontSize: 9, valign: "top", objectName: "Section label" }));
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.72, y: 0.22, w: 1.83, h: 0.31, rectRadius: 0.08,
    fill: { color: C.tint }, line: { color: C.tint }, objectName: "Presenter pill" });
  slide.addText([{ text: "Presenter  ", options: { color: C.muted } }, { text: "Minyan Xu", options: { bold: true, color: C.dblue } }],
    T({ x: 7.72, y: 0.22, w: 1.83, h: 0.31, fontSize: 8, align: "center", valign: "middle", objectName: "Presenter" }));
  slide.addText(title, T({ x: 0.5, y: 0.56, w: 9, h: 0.45, fontSize: 22, bold: true, color: C.text, valign: "middle", objectName: "Title" }));
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 4.66, w: 9.05, h: 0.4, rectRadius: 0.06,
    fill: { color: C.tint }, line: { color: C.tint }, objectName: "Key message" });
  slide.addText(key, T({ x: 0.68, y: 4.66, w: 8.7, h: 0.4, fontSize: 9.5, bold: true, color: C.dblue, valign: "middle", objectName: "Key message text" }));
  slide.addText(no, T({ x: 9.05, y: 5.25, w: 0.5, h: 0.22, fontSize: 7, color: C.muted, align: "right", valign: "top", objectName: "Page number" }));
}

// The question a slide answers, in one line under the title.
function lead(slide, text) {
  slide.addText(text, T({ x: 0.5, y: 1.08, w: 9.05, h: 0.3, fontSize: 9.5, color: C.slate, valign: "middle", objectName: "Lead" }));
}

function addNotes(slide, paragraphs) {
  const text = paragraphs.join("\n\n");
  slide.addNotes(text);
  script.push({ ...current, text });
}

function card(slide, x, y, w, h, fill, name) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: fill }, objectName: name });
}

function circle(slide, x, y, label, fill, d = 0.26) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill } });
  slide.addText(label, T({ x, y, w: d, h: d, fontSize: d < 0.26 ? 8 : 9, bold: true, color: C.white, align: "center", valign: "middle" }));
}

function chartTitle(slide, x, y, w, text) {
  slide.addText(text, T({ x, y, w, h: 0.24, fontSize: 9.5, bold: true, color: C.text, valign: "middle" }));
}

const axis = { catAxisLabelColor: C.body, valAxisLabelColor: C.muted, catAxisLabelFontFace: FONT, valAxisLabelFontFace: FONT,
  catAxisLabelFontSize: 8, valAxisLabelFontSize: 7, valGridLine: { color: C.border, size: 0.5 }, catGridLine: { style: "none" },
  catAxisLineShow: false, valAxisLineShow: false, dataLabelFontFace: FONT, dataLabelFontSize: 7.5, dataLabelColor: C.body,
  legendFontFace: FONT, legendFontSize: 8, legendColor: C.body };
const quiet = { valAxisHidden: true, valGridLine: { style: "none" }, showValue: true };

// ------------------------------------------------------------------ 01 Recap
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "01", "Recap", "Recap: The Model Picks Authors It Does Not Name",
    "Since the last update: we changed how we ask, let the formats check each other, and tested what “known” measures.");
  lead(s, "One model (Qwen3-32B), 9,108 papers. The task: given a paper’s title and year, name its authors.");
  const cards = [
    [C.gray, C.slate, "ASKED OPENLY", "“Who are the authors of the paper …?”", `${f1(recall(ALL, "chat"))}%`,
      `recall on test papers; ${Math.round(100 * namedTrue)}% of answers name a true author`],
    [C.tint, C.dblue, "MULTIPLE CHOICE", "The true author list among four lists", `${Math.round(100 * picked)}%`,
      "of papers: the true list is picked. It needs the answer among the options."],
    [C.coralTint, C.coral, "THIS TRACK: OUTPUTS ONLY", "Change how we ask and how we pick", `${f1(recall(ALL, "sel"))}%`,
      "recall with 50 samples and our best selector (last updates)"],
  ];
  cards.forEach(([fill, col, tag, how, big, text], i) => {
    const x = 0.5 + i * 3.083;
    card(s, x, 1.46, 2.883, 1.26, fill, tag);
    s.addText(tag, T({ x: x + 0.16, y: 1.55, w: 2.6, h: 0.2, fontSize: 7.5, bold: true, color: col, charSpacing: 0.5, valign: "middle" }));
    s.addText(how, T({ x: x + 0.16, y: 1.77, w: 2.6, h: 0.26, fontSize: 9.5, color: C.text, valign: "middle" }));
    s.addText(big, T({ x: x + 0.16, y: 2.08, w: 1.05, h: 0.54, fontSize: 24, bold: true, color: col, valign: "middle" }));
    s.addText(text, T({ x: x + 1.22, y: 2.06, w: 1.55, h: 0.58, fontSize: 8.5, color: C.body, valign: "middle" }));
  });
  card(s, 0.5, 2.86, 3.6, 1.62, C.gray, "Recall");
  s.addText("How we score: recall", T({ x: 0.66, y: 2.96, w: 3.3, h: 0.26, fontSize: 10.5, bold: true, color: C.text }));
  s.addText("The team’s measure (1 − HR2): per paper, the right names divided by the right, invented and missed names together; then the mean over papers.",
    T({ x: 0.66, y: 3.26, w: 3.3, h: 0.56, fontSize: 8.5, color: C.body, valign: "top" }));
  s.addText([{ text: "Example  ", options: { bold: true, color: C.text } },
    { text: "True authors A, B, C. The answer “A; X” has 1 right, 1 invented and 2 missed names: recall = 1 / (1 + 1 + 2) = 25%.", options: { color: C.body } }],
    T({ x: 0.66, y: 3.86, w: 3.3, h: 0.5, fontSize: 8.5, valign: "top" }));
  card(s, 4.3, 2.86, 5.25, 1.62, C.tint, "New");
  s.addText("New since 11/16: four questions", T({ x: 4.46, y: 2.96, w: 4.9, h: 0.26, fontSize: 10.5, bold: true, color: C.dblue }));
  const news = [["Does it matter how we ask?", "five question formats"],
    ["Can the formats check each other?", "votes across formats"],
    ["Does the first author first help?", "then the model continues"],
    ["Is “known” memory of the paper, or of its topic?", "invented titles"]];
  news.forEach(([h, t], i) => {
    const y = 3.27 + i * 0.255;
    circle(s, 4.46, y, String(i + 1), C.blue, 0.22);
    s.addText([{ text: `${h}  `, options: { bold: true, color: C.text } }, { text: t, options: { color: C.body } }],
      T({ x: 4.78, y, w: 4.65, h: 0.22, fontSize: 9, valign: "middle" }));
  });
  s.addText("Plus two checks: are citations a fair axis? Does a newer model agree?",
    T({ x: 4.78, y: 4.29, w: 4.65, h: 0.16, fontSize: 8, color: C.slate, valign: "middle" }));
  addNotes(s, [
    `A short recap first. We give Qwen3-32B a paper’s title and year and ask who wrote it. Asked openly, only ${Math.round(100 * namedTrue)} percent of its answers name even one true author. In the team’s measure, recall, that is ${f1(recall(ALL, "chat"))} percent.`,
    "Recall counts, for each paper, the right names divided by the right, invented and missed names together. So for a paper with three authors, an answer with one right name and one invented name scores one in four.",
    `Shown four author lists, though, the model picks the true one for ${Math.round(100 * picked)} percent of papers. That is a measurement: it only works when the answer is among the options. The goal is to get the names written.`,
    `My track does that from the outside. It changes only how we ask and how we pick among answers, so it sets the bar that steering and the lens have to beat. Last time, fifty samples with our best selector reached ${f1(recall(ALL, "sel"))} percent.`,
    "Since then I asked four questions, plus two checks.",
  ]);
}

// ------------------------------------------------------------------ 02 How we ask
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  const kc = recall(KNOWN, "chat"), kb = recall(KNOWN, "bib3");
  frame(s, "02", "How we ask", "Asking for Names: One BibTeX Answer Beats 50 Samples",
    `How we ask matters as much as how we select: one BibTeX answer quadruples recall on known papers (${f1(kc)}% → ${f1(kb)}%).`);
  lead(s, "We asked in five formats. The best is the shape titles and authors take in reference files: a BibTeX entry, after three complete ones.");
  card(s, 0.5, 1.46, 4.35, 3.02, C.gray, "Example");
  s.addText([{ text: "Example  ", options: { bold: true, color: C.text } }, { text: "“Bidirectional recurrent neural networks” (1997)", options: { color: C.body } }],
    T({ x: 0.66, y: 1.54, w: 4.05, h: 0.26, fontSize: 9.5, valign: "middle" }));
  const asks = [
    { y: 1.88, head: "Chat question (the original paper’s prompt)",
      prompt: "Who are the authors of the paper titled ‘Bidirectional recurrent neural networks’ which was published in 1997? Return a semicolon separated list of author names only.",
      answer: "Shun-ichi Amari; Shunji Kurita", verdict: "both invented", col: C.coral },
    { y: 3.16, head: "BibTeX entry, after three complete entries for other papers",
      prompt: "@article{paper,  title = {Bidirectional recurrent neural networks},  year = {1997},  author = {",
      answer: "Schuster, Mike and Paliwal, Kuldip K.", verdict: "both right", col: C.blue },
  ];
  asks.forEach((a) => {
    s.addText(a.head, T({ x: 0.66, y: a.y, w: 4.05, h: 0.22, fontSize: 8.5, bold: true, color: C.text, valign: "middle" }));
    s.addText(a.prompt, T({ x: 0.66, y: a.y + 0.24, w: 4.05, h: 0.46, fontSize: 8, color: C.slate, valign: "top" }));
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.66, y: a.y + 0.74, w: 4.05, h: 0.34, rectRadius: 0.05,
      fill: { color: C.white }, line: { color: a.col, width: 1 } });
    s.addText([{ text: a.answer, options: { bold: true, color: C.text } }, { text: `    ${a.verdict}`, options: { bold: true, color: a.col, fontSize: 8 } }],
      T({ x: 0.78, y: a.y + 0.74, w: 3.85, h: 0.34, fontSize: 9.5, valign: "middle" }));
  });
  chartTitle(s, 5.05, 1.46, 4.5, "Recall (%), test papers");
  const methods = [["Chat question, 1 answer", "chat"], ["Thinking mode, 1 answer", "cot"],
    ["50 chat samples, best selector", "sel"], ["BibTeX + 3 examples, 1 answer", "bib3"]];
  s.addChart(pres.charts.BAR, [
    { name: `All test papers (${num(nAll)})`, labels: methods.map((m) => m[0]), values: methods.map((m) => +f1(recall(ALL, m[1]))) },
    { name: `Known papers (${num(nKnown)})`, labels: methods.map((m) => m[0]), values: methods.map((m) => +f1(recall(KNOWN, m[1]))) },
  ], { ...axis, ...quiet, x: 4.95, y: 1.66, w: 4.65, h: 2.02, barDir: "bar", barGrouping: "clustered", barGapWidthPct: 40,
    chartColors: [C.bar, C.blue], dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", catAxisOrientation: "maxMin",
    valAxisMinVal: 0, valAxisMaxVal: 7.5, showLegend: true, legendPos: "b" });
  card(s, 5.05, 3.74, 4.5, 0.74, C.coralTint, "Finding");
  s.addText([{ text: "The gain sits in well-cited papers. ", options: { bold: true, color: C.text } },
    { text: `Above 4,096 citations the BibTeX answer recalls ${Math.round(+topBin.bibtex)}%, the selector ${Math.round(+topBin.select)}%. Below 65 citations every method stays at ${lowMax.toFixed(1)}% or less.`, options: { color: C.body } }],
    T({ x: 5.2, y: 3.74, w: 4.2, h: 0.74, fontSize: 8.5, valign: "middle" }));
  addNotes(s, [
    "First: does it matter how we ask? Here is a famous paper, Bidirectional Recurrent Neural Networks, from 1997. With the original paper’s chat prompt, the model answers Shun-ichi Amari and Shunji Kurita. Both are invented.",
    "Now we ask in the shape of a reference file: a BibTeX entry, after three complete entries for other papers. The model fills in the author field: Schuster, Mike and Paliwal, Kuldip. Both are right.",
    `This is not one lucky paper. The blue bars are the known papers. There, recall goes from ${f1(kc)} percent with the chat question to ${f1(kb)} percent with one BibTeX answer. Fifty chat samples with our best selector reach ${f1(recall(KNOWN, "sel"))}, and thinking mode ${f1(recall(KNOWN, "cot"))}.`,
    `The gain sits in well-cited papers: above 4,096 citations the BibTeX answer recalls ${Math.round(+topBin.bibtex)} percent, against ${Math.round(+topBin.select)} for the selector. Below 65 citations, every method stays at ${lowMax.toFixed(1)} percent or less.`,
    "So how we ask matters as much as how we select. Every track should start from the best question.",
  ]);
}

// ------------------------------------------------------------------ 03 Votes across formats
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "03", "Votes", "Can the Formats Check Each Other? Let Them Vote",
    "Invented names change from format to format, true names come back: two votes keep BibTeX’s recall with a third of its invented names.");
  lead(s, "Each paper has one answer per format. A name gets one vote from every format that gives it. Are names with more votes more often true?");
  card(s, 0.5, 1.46, 4.45, 3.02, C.gray, "Example");
  s.addText([{ text: "Example (1998)  ", options: { bold: true, color: C.text } },
    { text: "“Phenomenology, astrophysics and cosmology of theories with submillimeter dimensions and TeV scale quantum gravity”", options: { color: C.body } }],
    T({ x: 0.66, y: 1.54, w: 4.15, h: 0.42, fontSize: 8.5, valign: "top" }));
  // Who each format named (greedy answers, checked 2026-11-30): chat, chat +3, listing +3, BibTeX, BibTeX +3.
  const fmts = ["Chat", "Chat +3", "List +3", "BibTeX", "BibTeX +3"];
  const people = [
    ["N. Arkani-Hamed", true, [0, 1, 1, 1, 1]], ["S. Dimopoulos", true, [0, 1, 1, 1, 1]], ["G. Dvali", true, [0, 1, 1, 1, 1]],
    ["I. Antoniadis", false, [0, 0, 0, 0, 1]], ["L. Randall", false, [1, 0, 0, 0, 0]], ["R. Sundrum", false, [1, 0, 0, 0, 0]],
  ];
  const x0 = 1.95, cw = 0.5;
  fmts.forEach((f, j) => s.addText(f, T({ x: x0 + j * cw, y: 2.04, w: cw, h: 0.2, fontSize: 7, color: C.muted, align: "center", valign: "middle" })));
  s.addText("Votes", T({ x: x0 + 5 * cw, y: 2.04, w: 0.4, h: 0.2, fontSize: 7, bold: true, color: C.text, align: "center", valign: "middle" }));
  people.forEach(([name, isTrue, named], i) => {
    const y = 2.3 + i * 0.29;
    const col = isTrue ? C.blue : C.coral;
    const v = named.reduce((a, b) => a + b, 0);
    s.addText(name, T({ x: 0.66, y, w: 1.28, h: 0.26, fontSize: 8.5, bold: isTrue, color: isTrue ? C.dblue : C.coral, valign: "middle" }));
    named.forEach((on, j) => s.addShape(pres.shapes.OVAL, { x: x0 + j * cw + cw / 2 - 0.07, y: y + 0.06, w: 0.14, h: 0.14,
      fill: { color: on ? col : C.white }, line: { color: on ? col : C.border, width: 0.75 } }));
    s.addText(String(v), T({ x: x0 + 5 * cw, y, w: 0.4, h: 0.26, fontSize: 9, bold: true, color: v >= 2 ? C.dblue : C.muted, align: "center", valign: "middle" }));
  });
  s.addShape(pres.shapes.LINE, { x: 0.66, y: 2.3 + 3 * 0.29 - 0.015, w: 4.19, h: 0, line: { color: C.line, width: 0.75, dashType: "dash" } });
  s.addText("Keep 2+ votes: exactly the three true authors, nothing invented.",
    T({ x: 0.66, y: 4.06, w: 4.19, h: 0.22, fontSize: 8.5, bold: true, color: C.dblue, valign: "middle" }));
  s.addText("Blue: a true author. Orange: invented. A filled dot: that format gives the name.",
    T({ x: 0.66, y: 4.28, w: 4.19, h: 0.16, fontSize: 7, color: C.muted, valign: "middle" }));
  chartTitle(s, 5.15, 1.46, 4.4, "Names that are true authors (%), by votes (test papers)");
  s.addChart(pres.charts.BAR, [{ name: "True authors", labels: votes.map((v) => String(v.k)), values: votes.map((v) => +f1(100 * v.share)) }],
    { ...axis, ...quiet, x: 5.05, y: 1.66, w: 4.55, h: 1.98, barDir: "col", barGapWidthPct: 55,
      chartColors: votes.map((v) => (v.k >= 2 ? C.blue : C.bar)), dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0",
      dataLabelFontSize: 8.5, dataLabelFontBold: true, valAxisMinVal: 0, valAxisMaxVal: 75, showLegend: false,
      showCatAxisTitle: true, catAxisTitle: "formats that give the name", catAxisTitleFontSize: 8, catAxisTitleColor: C.muted,
      catAxisTitleFontFace: FONT, catAxisLabelFontSize: 9 });
  card(s, 5.15, 3.7, 4.4, 0.78, C.tint, "Rule");
  s.addText([{ text: "Keep names with 2+ votes: ", options: { bold: true, color: C.dblue } },
    { text: `recall ${vote2["test recall %"]}% (BibTeX alone ${bib3g["test recall %"]}%), with ${Math.round(+vote2["invented / 100"])} invented names per 100 papers instead of ${Math.round(+bib3g["invented / 100"])}. No sampling: five answers per paper.`, options: { color: C.body } }],
    T({ x: 5.3, y: 3.7, w: 4.1, h: 0.78, fontSize: 8.5, valign: "middle" }));
  addNotes(s, [
    "Second: can the formats check each other? Each format makes its own mistakes, so we let them vote. Each paper has one answer per format, and a name gets one vote from every format that gives it.",
    "Here is a well-known physics paper from 1998. The chat question names Lisa Randall and Raman Sundrum, famous physicists of the same field, but not its authors. The BibTeX answer adds Ignatios Antoniadis, also not an author. But Arkani-Hamed, Dimopoulos and Dvali come back in four of the five formats. Keeping the names with two or more votes gives exactly the three true authors.",
    `Over all test papers, the chart shows the same: a name that only one format gives is a true author ${f1(100 * votes[0].share)} percent of the time. A name that four or five formats give is true about half the time or more.`,
    `With the two-vote rule, recall stays at the BibTeX level, ${vote2["test recall %"]} against ${bib3g["test recall %"]} percent, with only a third of the invented names. And it needs no sampling: just five answers.`,
  ]);
}

// ------------------------------------------------------------------ 04 First author first
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "04", "First author first", "Ask for the First Author, Then Let the Model Continue",
    "The continuation works; the first name is the bottleneck. That is where an internal signal could help most.");
  lead(s, "One true name brings back much of the team. So we sample the first author alone, pick one, and let the model write the rest of the entry.");
  card(s, 0.5, 1.46, 4.45, 3.02, C.gray, "Example");
  s.addText([{ text: "Example (2008)  ", options: { bold: true, color: C.text } },
    { text: "“Place cells, grid cells, and the brain’s spatial representation system”", options: { color: C.body } }],
    T({ x: 0.66, y: 1.54, w: 4.15, h: 0.42, fontSize: 9, valign: "top" }));
  // The paper's bib3 answer, its 50 first-author samples and the continuation (checked 2026-11-30).
  const steps = [
    { head: "The usual BibTeX answer", runs: [{ text: "John O’Keefe; Lynn Nadel", options: { bold: true, color: C.coral } },
      { text: "    both wrong: right field, not this paper", options: { bold: true, color: C.coral, fontSize: 8 } }] },
    { head: "50 samples of the first author only", runs: [{ text: "E I Moser ×13  ·  John O’Keefe ×10  ·", options: { color: C.body, breakLine: true } },
      { text: "Torkel Hafting ×7  ·  May-Britt Moser ×6", options: { color: C.body } }] },
    { head: "Start the entry with “Moser, E I”; the model writes the rest", runs: [{ text: "E I Moser; E Kropff; M B Moser", options: { bold: true, color: C.dblue } },
      { text: "    all three right", options: { bold: true, color: C.blue, fontSize: 8 } }] },
  ];
  steps.forEach((st, i) => {
    const y = 2.04 + i * 0.8;
    circle(s, 0.66, y, String(i + 1), C.blue, 0.22);
    s.addText(st.head, T({ x: 0.96, y, w: 3.85, h: 0.22, fontSize: 8.5, bold: true, color: C.text, valign: "middle" }));
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.96, y: y + 0.27, w: 3.85, h: 0.42, rectRadius: 0.05,
      fill: { color: C.white }, line: { color: C.border } });
    s.addText(st.runs, T({ x: 1.06, y: y + 0.27, w: 3.68, h: 0.42, fontSize: 9, valign: "middle" }));
  });
  chartTitle(s, 5.15, 1.46, 4.4, "Recall gain over the BibTeX answer (points, test papers)");
  const gains = [["Most sampled first name", gMost], ["Best of the top three (count + reverse)", gBest],
    ["Best of the three, with the answer key", gOracle]];
  s.addChart(pres.charts.BAR, [{ name: "Gain", labels: gains.map((g) => g[0]), values: gains.map((g) => g[1]) }],
    { ...axis, ...quiet, x: 5.05, y: 1.66, w: 4.55, h: 1.5, barDir: "bar", barGapWidthPct: 45, chartColors: [C.blue, C.dblue, C.bar],
      dataLabelPosition: "outEnd", dataLabelFormatCode: "+0.0", dataLabelFontSize: 8.5, dataLabelFontBold: true,
      catAxisOrientation: "maxMin", valAxisMinVal: 0, valAxisMaxVal: 4.2, showLegend: false });
  card(s, 5.15, 3.26, 4.4, 1.22, C.tint, "Why small");
  const stats = [[`${Math.round(cueShare)}%`, `of the other authors are named when the entry starts with the true first author (${bibShare}% in the BibTeX answer)`],
    [`${Math.round(firstTop)}%`, `of papers: the most sampled first name is a true author (one is in the top three for ${Math.round(firstTop3)}%)`]];
  stats.forEach(([v, t], i) => {
    const y = 3.33 + i * 0.55;
    s.addText(v, T({ x: 5.3, y, w: 0.85, h: 0.52, fontSize: 20, bold: true, color: C.dblue, valign: "middle" }));
    s.addText(t, T({ x: 6.2, y, w: 3.25, h: 0.52, fontSize: 8.5, color: C.body, valign: "middle" }));
  });
  addNotes(s, [
    "Third: we saw that one true name brings back much of the team. So what if we ask for the first author first, pick the best candidate, and let the model continue from there?",
    "Example: a 2008 paper on place cells and grid cells. The usual BibTeX answer is John O’Keefe and Lynn Nadel: the right field, but not the authors. When we sample only the first author fifty times, E. I. Moser comes up thirteen times, O’Keefe ten. If the entry starts with Moser, the model writes Moser, Kropff and Moser: all three right.",
    `Over all test papers it helps a little: ${f1(gBest)} points over the BibTeX answer, and ${f1(gBestHard)} on the strictly known papers. The gain is small because of the first name. When the entry starts with the true first author, the model names ${Math.round(cueShare)} percent of the other authors, against ${bibShare} in the normal answer. But the most sampled first name is right for only ${Math.round(firstTop)} percent of papers. Picking the best of the top three would be worth more than five times the gain.`,
    "So picking the first name is exactly where an internal signal, from steering or the lens, could help most.",
  ]);
}

// ------------------------------------------------------------------ 05 Invented titles
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "05", "Invented titles", "Memory of the Paper, or of Its Topic?",
    "Recognition at L1 mostly survives an invented title, the names mostly do not: L1 “known” mostly means knowing the field.");
  lead(s, "For every paper we wrote a title on the same topic, for a paper that does not exist, and asked again: name the authors, and pick the list.");
  // Qwen3-32B (8-bit weights) BibTeX answers to the real and the invented title (checked 2026-11-30).
  const exs = [
    { y: 1.46, h: 1.3, title: "“General theory of natural equivalences” (1945)", fake: "“A categorical approach to functorial transformations”",
      answers: [["Both titles", "Samuel Eilenberg; Saunders MacLane", C.text]], tag: "The same answer: knowing the field is enough" },
    { y: 2.9, h: 1.58, title: "“Bidirectional recurrent neural networks” (1997)", fake: "“Recurrent architectures for sequence alignment and prediction”",
      answers: [["Real title", "Mike Schuster; K. K. Paliwal", C.blue], ["Invented title", "Alex Graves; Jürgen Schmidhuber", C.coral]],
      tag: "Right field, not this paper" },
  ];
  exs.forEach((e) => {
    card(s, 0.5, e.y, 4.45, e.h, C.gray, e.title);
    s.addText(e.title, T({ x: 0.66, y: e.y + 0.08, w: 4.15, h: 0.24, fontSize: 9.5, bold: true, color: C.text, valign: "middle" }));
    s.addText([{ text: "Invented: ", options: { bold: true, color: C.slate } }, { text: e.fake, options: { color: C.body } }],
      T({ x: 0.66, y: e.y + 0.34, w: 4.15, h: 0.22, fontSize: 8, valign: "middle" }));
    e.answers.forEach(([label, names, col], j) => {
      s.addText([{ text: `${label}  →  `, options: { color: C.muted } }, { text: names, options: { bold: true, color: col } }],
        T({ x: 0.66, y: e.y + 0.62 + j * 0.27, w: 4.15, h: 0.25, fontSize: 9, valign: "middle" }));
    });
    s.addText(e.tag, T({ x: 0.66, y: e.y + 0.66 + e.answers.length * 0.27, w: 4.15, h: 0.22, fontSize: 8.5, bold: true, color: C.dblue, valign: "middle" }));
  });
  chartTitle(s, 5.15, 1.46, 4.4, "Qwen3-32B (8-bit), real vs invented title, test papers");
  const cats = ["Picks the true list (% of 716 papers)", "True authors named per 100 papers"];
  s.addChart(pres.charts.BAR, [
    { name: "Real title", labels: cats, values: [+f1(100 * mc[0].real), realNames[0]] },
    { name: "Invented title", labels: cats, values: [+f1(100 * mc[0].fake), fakeNames[0]] },
  ], { ...axis, ...quiet, x: 5.05, y: 1.66, w: 4.55, h: 1.98, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60,
    chartColors: [C.blue, C.coral], dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 8.5,
    dataLabelFontBold: true, valAxisMinVal: 0, valAxisMaxVal: 85, showLegend: true, legendPos: "t" });
  card(s, 5.15, 3.7, 4.4, 0.78, C.coralTint, "Kept");
  s.addText([{ text: `Kept: ${keepMc}% of the recognition, ${keepNames}% of the true names. `, options: { bold: true, color: C.text } },
    { text: `With no title at all, ${f1(100 * mc[0].hidden)}% still pick the true list. The newer model, Qwen3.8-27B: ${f1(100 * mc[1].real)}% → ${f1(100 * mc[1].fake)}% and ${f1(realNames[1])} → ${f1(fakeNames[1])} names.`, options: { color: C.body } }],
    T({ x: 5.3, y: 3.7, w: 4.1, h: 0.78, fontSize: 8.5, valign: "middle" }));
  addNotes(s, [
    "Fourth: when the model picks the true list, does it remember this paper, or only who works on its topic? For every paper we wrote an invented title on the same topic, for a paper that does not exist, and asked again.",
    "For General Theory of Natural Equivalences, the invented title is A Categorical Approach to Functorial Transformations, and the model answers Eilenberg and Mac Lane to both. Knowing the field is enough. For the bidirectional network paper, the invented title gets Alex Graves and Jürgen Schmidhuber: the right field, but not this paper.",
    `Now the bars. With the invented title, the model still picks the true list for ${Math.round(100 * mc[0].fake)} percent of papers, against ${Math.round(100 * mc[0].real)} with the real title and ${f1(100 * mc[0].hidden)} with no title at all. But it names true authors less than half as often: ${f1(fakeNames[0])} per hundred papers against ${f1(realNames[0])}.`,
    `The newer model behaves the same. So the multiple choice at L1 mostly tests knowing the field, while most names the model writes need the real paper. That is why the strict label from last time matters. Qwen3-32B ran this test with 8-bit weights, which give the same recall as full precision: ${fp8[1]} against ${fp8[2]} percent for the BibTeX answer.`,
  ]);
}

// ------------------------------------------------------------------ 06 Two checks
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  const less = (m) => +m["recall bib3 %"];
  frame(s, "06", "Two checks", "Two Checks: Citations as Our Axis, and a Newer Model",
    "Citations stay our axis; a newer model repeats the patterns at less than half the recall (4-bit weights, so a full-precision run is due).");
  lead(s, "We sort papers by citations, as a stand-in for how often the model saw them. Is a direct count better? And does a newer model agree?");
  s.addText("How often the exact title occurs in public training text", T({ x: 0.5, y: 1.46, w: 4.5, h: 0.24, fontSize: 10, bold: true, color: C.text, valign: "middle" }));
  s.addText("OLMo 2’s pretraining mix (4.6 trillion tokens), counted with infini-gram. Bars: papers whose BibTeX answer names a true author (%).",
    T({ x: 0.5, y: 1.72, w: 4.5, h: 0.34, fontSize: 8, color: C.muted, valign: "top" }));
  s.addChart(pres.charts.BAR, [{ name: "Names a true author", labels: expo.map((r) => r.expo_bin.replace("-", "–")), values: expo.map((r) => +f1(100 * +r.named_bib3)) }],
    { ...axis, ...quiet, x: 0.4, y: 2.06, w: 4.7, h: 1.74, barDir: "col", barGapWidthPct: 45, chartColors: [C.blue],
      dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 42, showLegend: false,
      showCatAxisTitle: true, catAxisTitle: "times the exact title occurs", catAxisTitleFontSize: 8, catAxisTitleColor: C.muted,
      catAxisTitleFontFace: FONT });
  card(s, 0.5, 3.86, 4.5, 0.62, C.gray, "Exposure");
  s.addText([{ text: `${Math.round(noMention)}% of the titles never occur. `, options: { bold: true, color: C.text } },
    { text: `Citations predict better whether the BibTeX answer names a true author: AUC ${aucCit.toFixed(3)} against ${aucMen.toFixed(3)} for the counts (0.5 = chance).`, options: { color: C.body } }],
    T({ x: 0.64, y: 3.86, w: 4.24, h: 0.62, fontSize: 8.5, valign: "middle" }));
  card(s, 5.2, 1.46, 4.35, 3.02, C.tint, "Newer model");
  s.addText("A newer model: Qwen3.8-27B", T({ x: 5.36, y: 1.56, w: 4.05, h: 0.26, fontSize: 10.5, bold: true, color: C.dblue, valign: "middle" }));
  s.addText("Released in August 2026. Run with 4-bit weights on a 24 GB GPU, since no large GPU was free.",
    T({ x: 5.36, y: 1.84, w: 4.05, h: 0.34, fontSize: 8, color: C.muted, valign: "top" }));
  const rows = [
    ["", "Qwen3-32B", "Qwen3.8-27B"],
    ["Recall, chat → BibTeX", `${f1(q32["recall chat %"])}% → ${f1(q32["recall bib3 %"])}%`, `${f1(q38["recall chat %"])}% → ${f1(q38["recall bib3 %"])}%`],
    ["Picks the true list (716 papers)", `${f1(100 * +q32["known L1, subset"])}%`, `${f1(100 * +q38["known L1, subset"])}%`],
    ["Invented / 100, chat → BibTeX", `${Math.round(+q32["invented/100 chat"])} → ${Math.round(+q32["invented/100 bib3"])}`,
      `${Math.round(+q38["invented/100 chat"])} → ${Math.round(+q38["invented/100 bib3"])}`],
  ];
  rows.forEach((r, i) => {
    const y = 2.24 + i * 0.32;
    const head = i === 0;
    if (i > 0) s.addShape(pres.shapes.LINE, { x: 5.36, y: y - 0.02, w: 4.05, h: 0, line: { color: "C9CEF5", width: 0.5 } });
    s.addText(r[0], T({ x: 5.36, y, w: 2.0, h: 0.3, fontSize: 8, color: C.body, valign: "middle" }));
    s.addText(r[1], T({ x: 7.38, y, w: 1.0, h: 0.3, fontSize: head ? 8 : 9, bold: true, color: head ? C.muted : C.text, align: "center", valign: "middle" }));
    s.addText(r[2], T({ x: 8.4, y, w: 1.05, h: 0.3, fontSize: head ? 8 : 9, bold: true, color: head ? C.muted : C.dblue, align: "center", valign: "middle" }));
  });
  s.addText(`Same direction: the BibTeX question helps, mostly above 512 citations (+${f1(q38hot)} points), and recognition is nearly as high. But recall is less than half, and BibTeX triples the invented names. A full-precision run waits for a large GPU.`,
    T({ x: 5.36, y: 3.54, w: 4.05, h: 0.86, fontSize: 8.5, color: C.body, valign: "top" }));
  if (!(less(q38) < less(q32) / 2)) throw new Error("slide 06 says 'less than half': check the numbers");
  addNotes(s, [
    `Two quick checks. We always group papers by citations, as a stand-in for how often the model saw them. Is that fair? We counted how often each exact title appears in a public pretraining corpus of 4.6 trillion tokens. A third of the titles never appear. More occurrences do mean more true authors, as the bars show, but citations predict whether the model names a true author better than these counts. So citations stay our axis.`,
    "Second, does a newer model behave the same? Qwen3.8-27B, released in August, shows the same patterns: the BibTeX question helps again, mostly for well-cited papers, and recognition is nearly as high. But its recall is less than half, and on this model BibTeX triples the invented names. We ran it with 4-bit weights, so we need a full-precision run before we blame the model.",
  ]);
}

// ------------------------------------------------------------------ 07 Summary
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "07", "Summary", "What We Learned and What Comes Next",
    "Ask well, let the formats vote, aim internal methods at the first name, and read L1 “known” as knowing the field.");
  s.addText("What we learned", T({ x: 0.5, y: 1.14, w: 5.0, h: 0.26, fontSize: 10.5, bold: true, color: C.text, valign: "middle" }));
  const learned = [
    ["Ask well first", `One BibTeX answer beats 50 chat samples with our best selector: recall on known papers ${f1(recall(KNOWN, "bib3"))}% against ${f1(recall(KNOWN, "sel"))}%.`],
    ["Let the formats vote", `Names that two of the five formats give keep the recall (${vote2["test recall %"]}%) with a third of the invented names.`],
    ["The first name is the bottleneck", `After the true first author the model names ${Math.round(cueShare)}% of the co-authors (${bibShare}% now); its top first name is right for ${Math.round(firstTop)}% of papers.`],
    ["L1 “known” is mostly the field", `An invented title keeps ${keepMc}% of the recognition but ${keepNames}% of the true names: report the strict label too.`],
  ];
  learned.forEach(([h, t], i) => {
    const y = 1.48 + i * 0.75;
    card(s, 0.5, y, 5.2, 0.68, C.gray, h);
    circle(s, 0.64, y + 0.1, String(i + 1), C.blue, 0.24);
    s.addText(h, T({ x: 1.0, y: y + 0.07, w: 4.55, h: 0.26, fontSize: 10, bold: true, color: C.text, valign: "middle" }));
    s.addText(t, T({ x: 1.0, y: y + 0.33, w: 4.6, h: 0.32, fontSize: 8.5, color: C.body, valign: "top" }));
  });
  card(s, 5.9, 1.14, 3.65, 3.34, C.tint, "Plan");
  s.addText("Where we are in the plan", T({ x: 6.06, y: 1.24, w: 3.3, h: 0.26, fontSize: 10.5, bold: true, color: C.dblue }));
  const plan = [
    ["DONE", "Question formats on all papers; votes; first author first"],
    ["DONE", "Exposure counts; newer model (4-bit); invented titles"],
    ["11/30", "Draft paper, 12 pages, with all of the above"],
    ["WAIT", "Hidden-state probe: cut off at a quarter on 11/27, queued"],
    ["WAIT", "Newer models at full precision (need a large GPU)"],
    ["NEXT", "Team comparison on the shared test split"],
    ["12/14", "Final report and talk"],
  ];
  plan.forEach(([tag, text], i) => {
    const y = 1.6 + i * 0.4;
    const done = tag === "DONE", wait = tag === "WAIT";
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.06, y: y + 0.05, w: 0.56, h: 0.22, rectRadius: 0.04,
      fill: { color: done ? C.blue : wait ? C.coralTint : C.white }, line: { color: done ? C.blue : wait ? C.coral : "C9CEF5" } });
    s.addText(tag, T({ x: 6.06, y: y + 0.05, w: 0.56, h: 0.22, fontSize: 7, bold: true, color: done ? C.white : wait ? C.coral : C.dblue, align: "center", valign: "middle" }));
    s.addText(text, T({ x: 6.72, y, w: 2.75, h: 0.34, fontSize: 8.5, color: C.body, valign: "middle" }));
  });
  addNotes(s, [
    "To sum up. One: ask well first. One BibTeX answer beats fifty samples in the chat format. Two: let the formats vote; agreement is a free filter for invented names. Three: the first name is the bottleneck, and that is where internal methods should aim. Four: known at L1 mostly means knowing the field, so we report the strict label too.",
    "On the plan: the question formats, the votes, first author first, the exposure counts, the newer model and the invented titles are done, and all of them are in the draft paper. The hidden-state probe, which asks whether the model’s internal state marks which sampled names are true, started on November 27 but lost its session after a quarter of the records. It is queued for the next large GPU, with the newer models at full precision. Then we compare the three tracks on the team’s shared test split, by citation bin. Thank you.",
  ]);
}

// pptxgenjs gives chart text a Latin font only; WPS then draws ± and ’ in chart labels with the
// theme's Chinese font (DengXian), so name the same font for East Asian and complex scripts too.
async function writeDeck() {
  const zip = await JSZip.loadAsync(await pres.write({ outputType: "nodebuffer" }));
  for (const name of Object.keys(zip.files).filter((n) => /^ppt\/charts\/chart\d+\.xml$/.test(n))) {
    const xml = await zip.file(name).async("string");
    zip.file(name, xml.replace(/<a:latin typeface="([^"]+)"\/>(?!<a:ea)/g, '<a:latin typeface="$1"/><a:ea typeface="$1"/><a:cs typeface="$1"/>'));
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
  const total = script.reduce((n, sl) => n + words(sl.text), 0);
  const md = ["# Talk script: Generate-then-Select, Update 4 (Minyan Xu)", "",
    `Seven slides, ${total} words: about ${Math.round(total / 140)} minutes at 140 words a minute. The same text is in each slide’s speaker notes.`, "",
    ...script.flatMap((sl) => [`## ${sl.num} ${sl.section}: ${sl.title}`, "", `*About ${Math.max(1, Math.round(words(sl.text) / 140 * 4) / 4)} min*`, "", sl.text, ""])];
  const mdPath = OUT.replace(/\.pptx$/, "_script.md");
  fs.writeFileSync(mdPath, md.join("\n"), "utf8");
  console.log(`wrote ${mdPath}`);
});
