// Build Minyan's slides for the final talk (2026-12-14), in the template of build_update4.js (10 x 5.625 in,
// Arial, blue accent 5B6CFF, presenter pill, the slide's question under the title, key-message bar, page
// number = section number). They cover every result since Update 4 (11/24): fake titles, the hidden-state probe,
// the combined signals, the BibTeX checks, the newer models in bf16, BibTeX inside the chat and Gemma 4's
// pretrained model. Numbers are read from data/outputs/*/analysis and RESULTS.md (section 10), failing loudly
// when a line has changed; the examples are quoted from RESULTS.md section 10.
//
// The speaker notes come from docs/slides/Generate_then_Select_Update5_script.md (its "## Script" part, one
// "### NN" block per slide), so the deck and the written script cannot drift apart. Unlike the earlier builds,
// this one does not write a _script.md: that file is the source here.
//
//   node tools/slides/build_update5.js   -> docs/slides/Generate_then_Select_Update5.pptx
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const JSZip = require("jszip");

const ROOT = path.resolve(__dirname, "..", "..");
const OUTPUTS = path.join(ROOT, "data", "outputs");
const S5 = path.join(OUTPUTS, "s5", "analysis");
const FONT = "Arial";
const OUT = process.env.OUT || path.join(ROOT, "docs", "slides", "Generate_then_Select_Update5.pptx");
const SCRIPT_MD = path.join(ROOT, "docs", "slides", "Generate_then_Select_Update5_script.md");

const C = {
  blue: "5B6CFF", dblue: "3442C8", tint: "EEF0FF", gray: "F3F4F6", coral: "E2614A", coralTint: "FFF1ED",
  text: "191919", body: "333333", muted: "8A8A8A", line: "A1A1A1", border: "E5E7EB", white: "FFFFFF", slate: "4B5563",
  bar: "B8BCC6", lblue: "A9B2FF", pale: "D9DCE3",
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
const minus = (s) => s.replace(/-/g, "−");  // "+0.1 [-0.1, +0.2]" -> typographic minus signs

// ---- numbers -------------------------------------------------------------------------------------
const ALL = "all (n = 6,374)", HOT = "hot (513+) (n = 1,339)";

// Recall of single answers, all models (bib3chat file: chat, bib3, bib3chat, list3, bib0 on 6,374 test papers).
const BIBCHAT = path.join(S5, "session5_bibchat.md");
const answers = tables(BIBCHAT, "answers")[0];
const ans = (name, col = ALL) => +find(answers, (r) => r.answers === name, name)[col];
const Q = {
  chat: ans("Qwen3-32B, chat"), bib3: ans("Qwen3-32B, bib3 (first run, 11-18)"), bib3chat: ans("Qwen3-32B, bib3chat"),
};
const Q38 = { chat: ans("Qwen3.8-27B, chat"), bib3: ans("Qwen3.8-27B, bib3") };
const G = {
  chat: ans("Gemma 4 31B, chat"), bib3chat: ans("Gemma 4 31B, bib3chat"), chatHot: ans("Gemma 4 31B, chat", HOT),
  base: ans("Gemma 4 31B base, bib3"), baseHot: ans("Gemma 4 31B base, bib3", HOT),
  list3: ans("Gemma 4 31B base, list3"), bib0: ans("Gemma 4 31B base, bib0"),
};
const shape = (name, what) => grab(BIBCHAT, new RegExp(`^- ${name.replace(/[().]/g, "\\$&")}: .*?${what}`, "m"))[0];
const placeholder = (name) => shape(name, "placeholder or empty ([\\d.]+)%");
const atLimit = (name) => shape(name, "([\\d.]+)% stop at the length limit");
const phG = placeholder("Gemma 4 31B, bib3chat"), phQ = placeholder("Qwen3-32B, bib3chat"), phRaw = placeholder("Qwen3-32B, bib3 (first run, 11-18)");
const limitQ = atLimit("Qwen3-32B, chat"), limitQ38 = atLimit("Qwen3.8-27B, chat"), limitG = atLimit("Gemma 4 31B, chat");
const [, timesTrue] = grab(BIBCHAT, /- Gemma 4 31B base, bib3 minus Gemma 4 31B, chat \(6,374\): all (\+[\d.]+ \[[^\]]+\]).*?true names x([\d.]+)/);
const [chatInVsRaw] = grab(BIBCHAT, /- Qwen3-32B, bib3chat minus Qwen3-32B, bib3 \(first run, 11-18\) \(6,374\): all (-[\d.]+ \[[^\]]+\])/);
const [gFake, gReal] = grab(BIBCHAT, /Gemma 4 31B base, bib3 with part A's fake[\s\S]*?- fake title: true \/ 100 ([\d.]+) against ([\d.]+)/);
const [gPara, gParaReal] = grab(BIBCHAT, /Gemma 4 31B base, bib3 with part A's fake[\s\S]*?- paraphrased title: true \/ 100 ([\d.]+) against ([\d.]+)/);

// Gemma 4: how the 8.8 points split (RESULTS.md 10G, continued).
const RESULTS = path.join(ROOT, "RESULTS.md");
const [gapAll, gapForm, gapRest] = grab(RESULTS, /Of the ([\d.]+) points between the instruction-tuned chat answer and the pretrained bib3,\s+([\d.]+) lie between two raw formats on one checkpoint; the other ([\d.]+)/);
if (Math.abs(gapAll - (G.base - G.chat)) > 0.051 || Math.abs(gapForm + gapRest - gapAll) > 0.051) throw new Error("slide 08: the 8.8-point split does not add up");

// Votes across the five formats, and the best selector over 50 chat samples (Update 4's numbers).
const AGREE = path.join(S5, "agree.md");
const rules = tables(AGREE, "rule")[0];
const vote2 = find(rules, (r) => r.rule === "vote" && +r.k === 2, "vote k = 2");
const bib3g = find(rules, (r) => r.rule === "bib3 greedy", "bib3 greedy");
const PROBE = path.join(OUTPUTS, "s5_a100", "analysis", "session5_probe.md");
const probeUnit = find(tables(PROBE, "papers")[0], (r) => r.papers === "all", "probe, all papers");
const sel = +probeUnit["recall %, count + reverse"], selProbe = +probeUnit["recall %, + probe"], probeGain = probeUnit.gain;

// First author first and the combined signals.
const COMBINED = path.join(S5, "session5_combined.md");
const combo = tables(COMBINED, "method")[0];
const cm = (prefix) => +find(combo, (r) => r.method === prefix, prefix)[ALL];
const K = {
  partB: cm("first author first, count + rev (part B)"), votes: cm("first author first, + votes"),
  best: cm("first author first, + votes, + agreed names (k tuned)"),
  probe: cm("first author first, + votes + chat count + probe (white-box), + agreed names (k tuned)"),
  oracle: cm("oracle: best of the three continuations, by the answer key (part B's ceiling)"),
};
const [partBGain] = grab(COMBINED, /- first author first, count \+ rev \(part B\) minus bib3: all: (\+[\d.]+ \[[^\]]+\])/);
const [bestGain] = grab(COMBINED, /- best black-box \(\+ votes, \+ agreed names\) minus bib3: all: (\+[\d.]+ \[[^\]]+\])/);
const [probeAdds] = grab(COMBINED, /- with the probe minus the best black-box rule: all: ([+-][\d.]+ \[[^\]]+\])/);
const [top3] = grab(COMBINED, /test papers with a true author among them: [\d,]+ of [\d,]+, ([\d.]+)%/);

// The probe: AUC by depth, own title and another paper's title; the count; the reach of the candidates.
const layers = tables(PROBE, "layer")[0];
const own = layers.map((r) => +r["test AUC"]), other = layers.map((r) => +r["swap-title AUC (test, subset)"]);
const depthNames = layers.map((r) => r.layer.replace("L", ""));
const scores = tables(PROBE, "score")[0];
const aucCount = +find(scores, (r) => r.score === "sample count", "sample count")["test AUC"];
const aucProbe = +find(scores, (r) => r.score === "probe (layer L48)", "probe L48")["test AUC"];
const L48 = find(layers, (r) => r.layer === "L48", "L48");
const [reachAll, reachCold] = grab(RESULTS, /\| a true author among the ten candidates \| ([\d.]+)% \| [\d.]+% \| [\d.]+% \| ([\d.]+)%/);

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
const kept = { mc: mcFake / mcReal, q: qFake / qReal, qPara: qPara / qParaReal, q38: q38Fake / q38Real,
  q38Para: q38Para / q38ParaReal, g: gFake / gReal, gPara: gPara / gParaReal };

// The BibTeX checks: other example sets, the rerun, 8-bit weights.
const EXAMPLES = path.join(S5, "session5_examples.md");
const ex = tables(EXAMPLES, "answers")[0];
const exr = (name) => +find(ex, (r) => r.answers === name, name)[ALL];
const X = { orig: exr("first bib3 run (2026-11-18)"), again: exr("original examples (bib3x0)"),
  s1: exr("other set 1 (bib3x1)"), s2: exr("other set 2 (bib3x2)"), s3: exr("other set 3 (bib3x3)") };
const [same, rerunGain] = grab(EXAMPLES, /identical answers ([\d.]+); recall ([+-][\d.]+ \[[^\]]+\])/);
const [fp8, bf16, fp8Gain] = grab(NEW, /FP8 against bf16, bib3 \(6,374 test papers\): identical answers [\d.]+; recall ([\d.]+)% vs ([\d.]+)%, ([+-][\d.]+ \[[^\]]+\])/);
const spread = [X.s1, X.s2, X.s3, X.again];

// The newer models in bf16 (session5_new.md's model table).
const models = tables(NEW, "model")[0];
const mrow = (name) => find(models, (r) => r.model === name, name);
// Of the papers a model knows, the share whose chat answer names no true author: RESULTS.md 10D's table (computed
// there from unrounded values; the rounded ones of session5_new.md would give Gemma 94%).
const silent = (label) => grab(RESULTS, new RegExp(`^\\| ${label.replace(/[().]/g, "\\$&")} \\|.*\\| [\\d.]+% \\((\\d+)%(?: of the known)?\\) \\|`, "m"))[0];
const M = [["Qwen3-32B", "Qwen3-32B (bf16)"], ["Qwen3.8-27B", "Qwen3.8-27B (bf16)"], ["Gemma 4 31B", "Gemma 4 31B (bf16)"]].map(([n, label]) => {
  const r = mrow(n);
  return { name: n, known: +r["known L1"], silent: silent(label), gain: r["bib3 - chat"] };
});
M.forEach((m) => { const r = mrow(m.name); if (Math.abs(100 * +r["held, not recalled"] / m.known - m.silent) > 1) throw new Error(`${m.name}: silent share`); });
const q38int4 = +mrow("Qwen3.8-27B (int4)")["recall bib3 %"];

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
if (parts.length !== 9 || parts.some((p, i) => p.num !== String(i + 1).padStart(2, "0"))) throw new Error("script: expected parts 01-09");

// ---- deck ----------------------------------------------------------------------------------------
const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";
pres.title = "Generate-then-Select: results since November 24";
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
pres.defineSlideMaster({
  title: "TEAM_CONTENT",
  background: { color: C.white },
  objects: [{ text: { text: "CS 7980  ·  Enhancing Memory of LLMs", options: {
    x: 0.5, y: 5.25, w: 4.5, h: 0.22, fontFace: FONT, fontSize: 7, color: C.muted, margin: 0, valign: "middle" } } }],
});

const T = (o) => ({ fontFace: FONT, margin: 0, isTextBox: true, ...o });

const notes = [];
let current = null;

function frame(slide, no, section, title, key) {
  current = { num: no, section, title };
  slide.addText([{ text: no, options: { bold: true, color: C.blue } }, { text: `  ${section}`, options: { color: C.muted } }],
    T({ x: 0.5, y: 0.26, w: 6, h: 0.25, fontSize: 9, valign: "top", objectName: "Section label" }));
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

// The slide's part of the written script, as its speaker notes.
function addNotes(slide) {
  const part = parts[notes.length];
  if (part.num !== current.num) throw new Error(`notes: slide ${current.num} got script part ${part.num}`);
  const text = part.paragraphs.join("\n\n");
  slide.addNotes(text);
  notes.push({ ...current, text });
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

// An answer in a white box with a coloured border, and a short verdict after it.
function answerBox(slide, x, y, w, h, answer, verdict, col, fontSize = 9) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.05, fill: { color: C.white }, line: { color: col, width: 1 } });
  const runs = [{ text: answer, options: { bold: true, color: C.text } }];
  if (verdict) runs.push({ text: `    ${verdict}`, options: { bold: true, color: col, fontSize: fontSize - 1 } });
  slide.addText(runs, T({ x: x + 0.1, y, w: w - 0.18, h, fontSize, valign: "middle" }));
}

// A big number with a caption to its right.
function stat(slide, x, y, w, big, text, col, bigW = 0.95, h = 0.5, size = 20) {
  slide.addText(big, T({ x, y, w: bigW, h, fontSize: size, bold: true, color: col, valign: "middle" }));
  slide.addText(text, T({ x: x + bigW + 0.08, y, w: w - bigW - 0.08, h, fontSize: 8.5, color: C.body, valign: "middle" }));
}

const axis = { catAxisLabelColor: C.body, valAxisLabelColor: C.muted, catAxisLabelFontFace: FONT, valAxisLabelFontFace: FONT,
  catAxisLabelFontSize: 8, valAxisLabelFontSize: 7, valGridLine: { color: C.border, size: 0.5 }, catGridLine: { style: "none" },
  catAxisLineShow: false, valAxisLineShow: false, dataLabelFontFace: FONT, dataLabelFontSize: 7.5, dataLabelColor: C.body,
  legendFontFace: FONT, legendFontSize: 8, legendColor: C.body };
const quiet = { valAxisHidden: true, valGridLine: { style: "none" }, showValue: true };

// A horizontal bar chart of one series, one colour per bar, first bar on top.
function hbars(slide, rows, o) {
  slide.addChart(pres.charts.BAR, [{ name: o.name || "Recall", labels: rows.map((r) => r[0]), values: rows.map((r) => r[1]) }],
    { ...axis, ...quiet, barDir: "bar", barGapWidthPct: o.gap || 40, chartColors: rows.map((r) => r[2]),
      dataLabelPosition: "outEnd", dataLabelFormatCode: o.format || "0.0", dataLabelFontSize: 8, catAxisOrientation: "maxMin",
      valAxisMinVal: 0, valAxisMaxVal: o.max, showLegend: false, x: o.x, y: o.y, w: o.w, h: o.h });
}

// ------------------------------------------------------------------ 01 Recap
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "01", "Recap", "Recap: Where We Were on November 24",
    `On 11/24, one BibTeX answer (${f1(Q.bib3)}%) beat picking from 50 chat samples (${f1(sel)}%). Today: the three questions still open.`);
  lead(s, "The task: a paper’s title and year in, its author list out. Recall = right names ÷ (right + invented + missed names).");
  card(s, 0.5, 1.46, 4.45, 1.72, C.gray, "Example");
  s.addText([{ text: "Example  ", options: { bold: true, color: C.text } }, { text: "“Bidirectional recurrent neural networks” (1997)", options: { color: C.body } }],
    T({ x: 0.66, y: 1.54, w: 4.15, h: 0.26, fontSize: 9.5, valign: "middle" }));
  // Qwen3-32B's chat and bib3 answers (Update 4, checked 2026-11-30).
  [[1.84, "Chat question (the original paper’s prompt)", "Shun-ichi Amari; Shunji Kurita", "both invented", C.coral],
    [2.46, "BibTeX entry, after three complete entries", "Schuster, Mike and Paliwal, Kuldip K.", "both right", C.blue]]
    .forEach(([y, head, answer, verdict, col]) => {
      s.addText(head, T({ x: 0.66, y, w: 4.15, h: 0.2, fontSize: 8.5, bold: true, color: C.text, valign: "middle" }));
      answerBox(s, 0.66, y + 0.23, 4.15, 0.32, answer, verdict, col);
    });
  card(s, 0.5, 3.3, 4.45, 1.18, C.tint, "Today");
  s.addText("Still open on 11/24, answered now", T({ x: 0.66, y: 3.37, w: 4.15, h: 0.24, fontSize: 10, bold: true, color: C.dblue, valign: "middle" }));
  [["Does the model remember the paper?", "fake titles"], ["Is choosing the bottleneck?", "a probe; combined signals"],
    ["How general is asking well?", "checks, newer models, Gemma 4"]].forEach(([h, t], i) => {
    const y = 3.66 + i * 0.26;
    circle(s, 0.66, y, String(i + 1), C.blue, 0.22);
    s.addText([{ text: `${h}  `, options: { bold: true, color: C.text } }, { text: t, options: { color: C.body } }],
      T({ x: 0.98, y, w: 3.85, h: 0.22, fontSize: 8.5, valign: "middle" }));
  });
  chartTitle(s, 5.15, 1.46, 4.4, "Recall (%), Qwen3-32B, 6,374 test papers, on 11/24");
  hbars(s, [["Chat question, 1 answer", Q.chat, C.bar], ["50 chat samples, best selector", sel, C.bar],
    ["BibTeX entry, 1 answer", Q.bib3, C.blue], ["Votes of five question formats", +vote2["test recall %"], C.blue],
    ["First author first, then continue", K.partB, C.dblue]], { x: 5.05, y: 1.66, w: 4.55, h: 2.18, max: 7.6 });
  card(s, 5.15, 3.9, 4.4, 0.58, C.coralTint, "Votes");
  s.addText([{ text: "Votes: ", options: { bold: true, color: C.text } },
    { text: `the same recall with a third of the invented names (${Math.round(+vote2["invented / 100"])} against ${Math.round(+bib3g["invented / 100"])} per 100 papers). First author first: ${minus(partBGain.split(" ")[0])} points over BibTeX.`, options: { color: C.body } }],
    T({ x: 5.3, y: 3.9, w: 4.1, h: 0.58, fontSize: 8.5, valign: "middle" }));
  if (Math.abs(+vote2["invented / 100"] / +bib3g["invented / 100"] - 1 / 3) > 0.03) throw new Error("slide 01 says 'a third': check");
  addNotes(s);
}

// ------------------------------------------------------------------ 02 Fake titles
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "02", "Part 1  ·  Does the model remember the paper?", "Multiple Choice Mostly Tests Knowing the Field",
    `A fake title keeps ${pct(kept.mc)} of multiple-choice “knowing” but ${pct(kept.q)} of the true names: for memory of a paper, use hard-known.`);
  lead(s, `Each paper also gets a fake title: the same topic, a paper that does not exist (${nChecked} checked on Semantic Scholar: ${nExact === 0 ? "no match" : nExact + " matches"}).`);
  // Qwen3-32B (FP8) bib3 answers to the real and the fake title (RESULTS.md 10A).
  const exs = [
    { y: 1.46, h: 1.22, title: "“General theory of natural equivalences” (1945)", titleH: 0.24,
      fake: "“A categorical approach to functorial transformations”", fakeH: 0.22,
      answers: [["Both titles", "Samuel Eilenberg; Saunders MacLane", C.text]], tag: "The same answer: knowing the field is enough" },
    { y: 2.8, h: 1.68, title: "“TreeDyn: towards dynamic graphics and annotations for analyses of trees” (2006)", titleH: 0.4,
      fake: "“VisualPhylo: interactive exploration and annotation of phylogenetic trees”", fakeH: 0.34,
      answers: [["Real title", "4 of its 5 authors", C.blue], ["Fake title", "none of them", C.coral]], tag: "This answer comes from the paper itself" },
  ];
  exs.forEach((e) => {
    card(s, 0.5, e.y, 4.45, e.h, C.gray, e.title);
    s.addText(e.title, T({ x: 0.66, y: e.y + 0.08, w: 4.15, h: e.titleH, fontSize: 9.5, bold: true, color: C.text, valign: "middle" }));
    let y = e.y + 0.1 + e.titleH;
    s.addText([{ text: "Fake: ", options: { bold: true, color: C.slate } }, { text: e.fake, options: { color: C.body } }],
      T({ x: 0.66, y, w: 4.15, h: e.fakeH, fontSize: 8.5, valign: "middle" }));
    y += e.fakeH + 0.03;
    e.answers.forEach(([label, names, col]) => {
      s.addText([{ text: `${label}  →  `, options: { color: C.muted } }, { text: names, options: { bold: true, color: col } }],
        T({ x: 0.66, y, w: 4.15, h: 0.24, fontSize: 9, valign: "middle" }));
      y += 0.25;
    });
    s.addText(e.tag, T({ x: 0.66, y: y + 0.01, w: 4.15, h: 0.21, fontSize: 8.5, bold: true, color: C.dblue, valign: "middle" }));
  });
  card(s, 5.15, 1.46, 4.4, 1.18, C.tint, "Qwen3-32B");
  stat(s, 5.3, 1.52, 4.15, pct(kept.mc), `of multiple-choice “knowing” kept: Qwen3-32B (8-bit) picks the true list for ${pct(mcReal)} → ${pct(mcFake)} of papers`, C.dblue);
  stat(s, 5.3, 2.06, 4.15, pct(kept.q), `of true names kept: ${f1(qReal)} → ${f1(qFake)} per 100 papers in its BibTeX answers`, C.coral);
  chartTitle(s, 5.15, 2.74, 4.4, "True names kept with a changed title (BibTeX answers)");
  const cats = ["Qwen3-32B", "Qwen3.8-27B", "Gemma 4 pretrained"];
  s.addChart(pres.charts.BAR, [
    { name: "Fake title (same topic)", labels: cats, values: [kept.q, kept.q38, kept.g] },
    { name: "Reworded title", labels: cats, values: [kept.qPara, kept.q38Para, kept.gPara] },
  ], { ...axis, ...quiet, x: 5.05, y: 2.94, w: 4.55, h: 1.6, barDir: "bar", barGrouping: "clustered", barGapWidthPct: 45,
    chartColors: [C.coral, C.blue], dataLabelPosition: "outEnd", dataLabelFormatCode: "0%", dataLabelFontSize: 8,
    catAxisOrientation: "maxMin", valAxisMinVal: 0, valAxisMaxVal: 1.18, showLegend: true, legendPos: "b" });
  addNotes(s);
}

// ------------------------------------------------------------------ 03 The probe
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "03", "Part 2  ·  Is choosing the bottleneck?", "A Probe Marks True Names, but Recall Gains Little",
    `The hidden state marks true names (AUC ${aucProbe.toFixed(2)} vs ${aucCount.toFixed(2)}), but recall gains only ${probeGain.split(" ")[0].slice(1)}: a true name is rarely a candidate.`);
  lead(s, "The 10 most frequent names in 50 chat samples. A linear probe reads the hidden state at each name: is it a true author?");
  card(s, 0.5, 1.46, 4.45, 3.02, C.gray, "Examples");
  s.addText("The samples favour a wrong name; the probe picks the right one", T({ x: 0.66, y: 1.54, w: 4.15, h: 0.24, fontSize: 9, bold: true, color: C.text, valign: "middle" }));
  // RESULTS.md 10C: counts in the 50 chat samples, and the probe's first-ranked candidate.
  const exs = [
    { y: 1.9, title: "“Bidirectional recurrent neural networks” (1997)", rows: [["S. Amari", 40, false], ["M. Schuster", 2, true]] },
    { y: 2.86, title: "“Half a century of research on the Stroop effect” (1991)", rows: [["J. Stroop", 11, false], ["C. MacLeod", 3, true]] },
  ];
  const bx = 1.86, bw = 1.6;
  exs.forEach((e) => {
    s.addText(e.title, T({ x: 0.66, y: e.y, w: 4.15, h: 0.22, fontSize: 8.5, bold: true, color: C.slate, valign: "middle" }));
    e.rows.forEach(([name, n, isTrue], i) => {
      const y = e.y + 0.28 + i * 0.3, col = isTrue ? C.blue : C.coral;
      s.addText(name, T({ x: 0.66, y, w: 1.15, h: 0.24, fontSize: 9, bold: true, color: isTrue ? C.dblue : C.coral, valign: "middle" }));
      s.addShape(pres.shapes.RECTANGLE, { x: bx, y: y + 0.05, w: Math.max(0.03, bw * n / 50), h: 0.14, fill: { color: col }, line: { color: col, width: 0 } });
      s.addText(`${n}`, T({ x: bx + bw * n / 50 + 0.06, y, w: 0.3, h: 0.24, fontSize: 8.5, color: C.body, valign: "middle" }));
      if (isTrue) {
        s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 3.62, y: y + 0.01, w: 1.13, h: 0.22, rectRadius: 0.05, fill: { color: C.blue }, line: { color: C.blue } });
        s.addText("probe’s top pick", T({ x: 3.62, y: y + 0.01, w: 1.13, h: 0.22, fontSize: 7.5, bold: true, color: C.white, align: "center", valign: "middle" }));
      }
    });
  });
  s.addText("Bars: chat samples (of 50) that name the person. Blue: a true author; orange: not an author (Stroop is the effect’s namesake).",
    T({ x: 0.66, y: 3.84, w: 4.15, h: 0.5, fontSize: 7.5, color: C.muted, valign: "top" }));
  chartTitle(s, 5.15, 1.46, 4.4, "Ranking AUC by layer of Qwen3-32B (of 64); 0.5 = chance");
  // The value axis starts at a multiple of its unit: from 0.45 the ticks fell on 0.45, 0.55, ... and read 0.5, 0.6, ...
  s.addChart(pres.charts.LINE, [
    { name: `Own title (${aucProbe.toFixed(3)}, layer 48)`, labels: depthNames, values: own },
    { name: `Another title (${(+L48["swap-title AUC (test, subset)"]).toFixed(3)})`, labels: depthNames, values: other },
    { name: REF_SERIES(aucCount), labels: depthNames, values: depthNames.map(() => aucCount) },
  ], { ...axis, x: 5.05, y: 1.66, w: 4.55, h: 1.92, chartColors: [C.blue, C.coral, C.slate], lineSize: 2, lineDataSymbol: "circle",
    lineDataSymbolSize: 6, lineDataSymbolLineColor: C.white, lineDataSymbolLineSize: 1, showValue: false,
    valAxisMinVal: 0.4, valAxisMaxVal: 0.85, valAxisMajorUnit: 0.1, valAxisLabelFormatCode: "0.0", showLegend: true, legendPos: "b",
    legendFontSize: 7.5 });
  card(s, 5.15, 3.64, 4.4, 0.84, C.tint, "Recall");
  s.addText([{ text: `Recall ${f1(sel)}% → ${f1(selProbe)}% `, options: { bold: true, color: C.dblue } },
    { text: `(${minus(probeGain)}), still below one BibTeX answer (${f1(Q.bib3)}%). `, options: { color: C.body } },
    { text: "Why so little: ", options: { bold: true, color: C.text } },
    { text: `a true author is among the 10 candidates for only ${Math.round(reachAll)}% of papers (${Math.round(reachCold)}% of those cited ≤ 32 times).`, options: { color: C.body } }],
    T({ x: 5.3, y: 3.64, w: 4.1, h: 0.84, fontSize: 8.5, valign: "middle" }));
  addNotes(s);
}

// ------------------------------------------------------------------ 04 Combined signals
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "04", "Part 2  ·  Is choosing the bottleneck?", `Combining Cheap Signals: ${f1(K.best)}%; the Probe Adds ${probeAdds.split(" ")[0].slice(1)}`,
    `Cheap signals together reach ${f1(K.best)}%; the probe adds ${probeAdds.split(" ")[0].slice(1)}; even the answer key gives ${f1(K.oracle)}%. Generation is the bottleneck.`);
  lead(s, "First author first works when the first name is right. To pick it, we let the five question formats vote.");
  card(s, 0.5, 1.46, 4.45, 3.02, C.gray, "Example");
  s.addText([{ text: "Example (1996)  ", options: { bold: true, color: C.text } },
    { text: "“Separability of mixed states: necessary and sufficient conditions”", options: { color: C.body } }],
    T({ x: 0.66, y: 1.54, w: 4.15, h: 0.42, fontSize: 9, valign: "top" }));
  // RESULTS.md 10, combined signals: first-author samples (of 50) and formats naming the person (of 5).
  const people = [["A. Peres", 23, 0, false], ["M. Horodecki", 10, 4, true]];
  const bx = 1.86, bw = 1.25, dx = 3.3;
  s.addText("First-author samples (of 50)", T({ x: bx, y: 2.02, w: 1.4, h: 0.2, fontSize: 7.5, color: C.muted, valign: "middle" }));
  s.addText("Formats naming them", T({ x: dx - 0.04, y: 2.02, w: 1.3, h: 0.2, fontSize: 7.5, color: C.muted, valign: "middle" }));
  people.forEach(([name, n, v, isTrue], i) => {
    const y = 2.28 + i * 0.34, col = isTrue ? C.blue : C.coral;
    s.addText(name, T({ x: 0.66, y, w: 1.15, h: 0.26, fontSize: 9, bold: true, color: isTrue ? C.dblue : C.coral, valign: "middle" }));
    s.addShape(pres.shapes.RECTANGLE, { x: bx, y: y + 0.06, w: bw * n / 50, h: 0.14, fill: { color: col }, line: { color: col, width: 0 } });
    s.addText(`${n}`, T({ x: bx + bw * n / 50 + 0.06, y, w: 0.3, h: 0.26, fontSize: 8.5, color: C.body, valign: "middle" }));
    for (let j = 0; j < 5; j++) s.addShape(pres.shapes.OVAL, { x: dx + j * 0.2, y: y + 0.06, w: 0.14, h: 0.14,
      fill: { color: j < v ? col : C.white }, line: { color: j < v ? col : C.line, width: 0.75 } });
    s.addText(`${v} of 5`, T({ x: dx + 1.02, y, w: 0.42, h: 0.26, fontSize: 8.5, bold: true, color: v ? C.dblue : C.muted, valign: "middle" }));
  });
  s.addText([{ text: "Counting picks Peres; ", options: { color: C.coral } }, { text: "the votes pick Horodecki.", options: { color: C.dblue } }],
    T({ x: 0.66, y: 3.06, w: 4.15, h: 0.24, fontSize: 9, bold: true, valign: "middle" }));
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.66, y: 3.4, w: 4.15, h: 0.62, rectRadius: 0.05, fill: { color: C.white }, line: { color: C.blue, width: 1 } });
  s.addText([{ text: "Start the entry with Michal Horodecki: ", options: { color: C.body } },
    { text: "the model adds Pawel and Ryszard Horodecki, the whole team.", options: { bold: true, color: C.dblue } }],
    T({ x: 0.78, y: 3.4, w: 3.95, h: 0.62, fontSize: 9, valign: "middle" }));
  s.addText("Peres’s own separability criterion appeared the same year.", T({ x: 0.66, y: 4.1, w: 4.15, h: 0.24, fontSize: 7.5, color: C.muted, valign: "middle" }));
  chartTitle(s, 5.15, 1.46, 4.4, "Recall (%), Qwen3-32B, 6,374 test papers");
  hbars(s, [["One BibTeX answer", Q.bib3, C.bar], ["First author first (count + reverse)", K.partB, C.blue],
    ["… and the votes pick the first name", K.votes, C.blue], ["… and add names 3+ formats agree on", K.best, C.dblue],
    ["Best combination + the probe", K.probe, C.lblue], ["Ceiling: first name by the answer key", K.oracle, C.pale]],
  { x: 5.05, y: 1.66, w: 4.55, h: 2.12, max: 10.6 });
  card(s, 5.15, 3.84, 4.4, 0.64, C.tint, "Gains");
  s.addText([{ text: `${minus(bestGain)} over one BibTeX answer`, options: { bold: true, color: C.dblue } },
    { text: `, more than twice the chat answer (${f1(Q.chat)}%). The probe adds ${minus(probeAdds)}. A true author is among the top 3 first names for only ${Math.round(top3)}% of papers.`, options: { color: C.body } }],
    T({ x: 5.3, y: 3.84, w: 4.1, h: 0.64, fontSize: 8.5, valign: "middle" }));
  if (!(K.best > 2 * Q.chat)) throw new Error("slide 04 says 'twice the chat answer': check");
  addNotes(s);
}

// ------------------------------------------------------------------ 05 BibTeX checks
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  const lo = Math.min(...spread, fp8), hi = Math.max(...spread, fp8);
  frame(s, "05", "Part 3  ·  How general is asking well?", "The BibTeX Result Is Not an Accident",
    `Other examples, a rerun and 8-bit weights all give ${f1(lo)}–${f1(hi)}%, above the chat question and the 50-sample selector.`);
  lead(s, `Was ${f1(X.orig)}% luck: the three examples picked by hand, one run, or the weights? We varied each, on the same 6,374 test papers.`);
  chartTitle(s, 0.5, 1.46, 5.2, "Recall (%), Qwen3-32B, one BibTeX answer (gray: for reference)");
  hbars(s, [["Chat question", Q.chat, C.bar], ["50 chat samples, best selector", sel, C.bar],
    ["Examples picked by hand (11/18)", X.orig, C.dblue], ["The same, run again (12/06)", X.again, C.blue],
    ["Random example set 1", X.s1, C.blue], ["Random example set 2", X.s2, C.blue], ["Random example set 3", X.s3, C.blue],
    ["Hand-picked, 8-bit weights", fp8, C.blue]], { x: 0.4, y: 1.66, w: 5.4, h: 2.86, max: 6.6, gap: 35 });
  card(s, 5.95, 1.46, 3.6, 3.02, C.tint, "Checks");
  const checks = [
    [`${f1(Math.min(...spread))}–${f1(Math.max(...spread))}%`, `three random example sets: ${f1(X.s1)}, ${f1(X.s2)} and ${f1(X.s3)}%, against ${f1(X.again)}% for the hand-picked set in the same session`],
    [pct(same), `of the answers identical word for word when the run is repeated, yet the same recall (${minus(rerunGain)})`],
    [`${f1(fp8)} vs ${f1(bf16)}`, `8-bit against 16-bit weights (${minus(fp8Gain)}): the 8-bit runs stand`],
  ];
  checks.forEach(([big, text], i) => {
    const y = 1.58 + i * 0.96;
    s.addText(big, T({ x: 6.1, y, w: 3.3, h: 0.38, fontSize: 18, bold: true, color: C.dblue, valign: "middle" }));
    s.addText(text, T({ x: 6.1, y: y + 0.38, w: 3.3, h: 0.46, fontSize: 8.5, color: C.body, valign: "top" }));
  });
  if (!(Math.min(...spread, fp8) > sel)) throw new Error("slide 05 says every set beats the selector: check");
  addNotes(s);
}

// ------------------------------------------------------------------ 06 Newer models
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "06", "Part 3  ·  How general is asking well?", "Newer Models: Weaker in Chat, Same Pattern",
    "Newer models say less in chat but still “know” in multiple choice; BibTeX helps Qwen3.8 as it helps Qwen3-32B.");
  lead(s, "Qwen3.8-27B (August 2026) and the chat version of Gemma 4 31B, both in 16-bit weights, on the same 6,374 test papers.");
  chartTitle(s, 0.5, 1.46, 4.45, "Recall (%): chat question against one BibTeX answer");
  const cats = ["Qwen3-32B", "Qwen3.8-27B", "Gemma 4 31B (chat)"];
  s.addChart(pres.charts.BAR, [
    { name: "Chat question", labels: cats, values: [Q.chat, Q38.chat, G.chat] },
    { name: "BibTeX entry", labels: cats, values: [Q.bib3, Q38.bib3, 0] },
  ], { ...axis, ...quiet, x: 0.4, y: 1.66, w: 4.65, h: 2.12, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60,
    chartColors: [C.bar, C.blue], dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0;-0.0;;@", dataLabelFontSize: 8.5,
    dataLabelFontBold: true, valAxisMinVal: 0, valAxisMaxVal: 6.6, showLegend: true, legendPos: "t" });
  card(s, 0.5, 3.84, 4.45, 0.64, C.coralTint, "Gemma");
  s.addText([{ text: "No BibTeX bar for Gemma’s chat version: ", options: { bold: true, color: C.text } },
    { text: "it does not continue raw BibTeX. We fixed a missing start token; the answers were still unusable.", options: { color: C.body } }],
    T({ x: 0.64, y: 3.84, w: 4.2, h: 0.64, fontSize: 8.5, valign: "middle" }));
  card(s, 5.15, 1.46, 4.4, 3.02, C.tint, "Table");
  const rows = [
    ["", ...M.map((m) => m.name.replace(" 31B", ""))],
    ["Multiple choice: picks the true list", ...M.map((m) => `${f1(100 * m.known)}%`)],
    ["Of those papers, the chat answer names no true author", ...M.map((m) => `${m.silent}%`)],
    ["Chat answers that run to the length limit", `${f1(limitQ)}%`, `${f1(limitQ38)}%`, `${f1(limitG)}%`],
    ["Recall gain from one BibTeX answer", ...M.map((m) => (m.gain ? minus(m.gain.split(" ")[0]) : "–"))],
  ];
  const cx = [5.3, 7.2, 7.98, 8.76], cw = [1.86, 0.76, 0.76, 0.7];
  rows.forEach((r, i) => {
    const y = 1.56 + i * 0.44, head = i === 0;
    if (i > 0) s.addShape(pres.shapes.LINE, { x: 5.3, y: y - 0.04, w: 4.1, h: 0, line: { color: "C9CEF5", width: 0.5 } });
    r.forEach((cell, j) => s.addText(cell, T({ x: cx[j], y, w: cw[j], h: 0.38, fontSize: j === 0 ? 8 : head ? 8 : 9.5,
      bold: j > 0, color: j === 0 ? C.body : head ? C.muted : j === 1 ? C.text : C.dblue, align: j === 0 ? "left" : "center", valign: "middle" })));
  });
  s.addText(`Qwen3.8 in 4-bit weights had lost about 30% of its recall (BibTeX ${f1(q38int4)}% against ${f1(Q38.bib3)}%).`,
    T({ x: 5.3, y: 3.82, w: 4.1, h: 0.56, fontSize: 8.5, color: C.slate, valign: "middle" }));
  const loss = 1 - q38int4 / Q38.bib3;
  if (loss < 0.25 || loss > 0.35) throw new Error("slide 06 says 'about 30%': check");
  addNotes(s);
}

// ------------------------------------------------------------------ 07 BibTeX inside the chat
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "07", "Part 3  ·  How general is asking well?", "Asked Inside the Chat, the BibTeX Form Fails",
    "Inside the chat the entry reads like a form and models leave placeholders: the gain needs raw-text continuation.");
  lead(s, "The only way to ask Gemma’s chat version: the example entries go in the user’s message; the reply starts at author = {.");
  card(s, 0.5, 1.46, 4.45, 3.02, C.gray, "Chat");
  s.addText("How we asked (schematic)", T({ x: 0.66, y: 1.54, w: 4.15, h: 0.22, fontSize: 9, bold: true, color: C.text, valign: "middle" }));
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.66, y: 1.8, w: 3.85, h: 0.3, rectRadius: 0.06, fill: { color: C.white }, line: { color: C.border } });
  s.addText([{ text: "User  ", options: { bold: true, color: C.muted } }, { text: "three BibTeX entries, then the paper’s entry up to its year", options: { color: C.body } }],
    T({ x: 0.76, y: 1.8, w: 3.7, h: 0.3, fontSize: 8, valign: "middle" }));
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 1.26, y: 2.16, w: 3.55, h: 0.3, rectRadius: 0.06, fill: { color: C.tint }, line: { color: C.tint } });
  s.addText([{ text: "Model, reply started for it  ", options: { bold: true, color: C.muted } }, { text: "author = {", options: { bold: true, color: C.dblue } }],
    T({ x: 1.36, y: 2.16, w: 3.4, h: 0.3, fontSize: 8.5, valign: "middle" }));
  // RESULTS.md 10F: the most frequent placeholders and their share of the test papers.
  const cols = [
    { x: 0.66, head: "Gemma 4 (chat version)", share: phG, items: [["“Author, Name”", "71%"], ["“Author Name”", "12%"], ["“Unknown”", "6.5%"]] },
    { x: 2.78, head: "Qwen3-32B", share: phQ, items: [["“???”", "13%"], ["“Author, Firstname …”", "10%"], ["nothing", "8%"], ["“---”", "5.5%"]] },
  ];
  s.addText("What came back (share of test papers)", T({ x: 0.66, y: 2.56, w: 4.15, h: 0.22, fontSize: 9, bold: true, color: C.text, valign: "middle" }));
  cols.forEach((c) => {
    s.addText(c.head, T({ x: c.x, y: 2.8, w: 2.0, h: 0.2, fontSize: 8, bold: true, color: C.slate, valign: "middle" }));
    c.items.forEach(([t, share], i) => {
      const y = 3.03 + i * 0.25;
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: c.x, y, w: 1.5, h: 0.21, rectRadius: 0.04, fill: { color: C.white }, line: { color: C.coral, width: 0.75 } });
      s.addText(t, T({ x: c.x + 0.07, y, w: 1.4, h: 0.21, fontSize: 7.5, bold: true, color: C.text, valign: "middle" }));
      s.addText(share, T({ x: c.x + 1.55, y, w: 0.45, h: 0.21, fontSize: 7.5, color: C.body, valign: "middle" }));
    });
    s.addText([{ text: `${f1(c.share)}%`, options: { bold: true, color: C.coral } }, { text: " placeholder or empty", options: { color: C.body } }],
      T({ x: c.x, y: 4.05, w: 2.05, h: 0.2, fontSize: 8.5, valign: "middle" }));
  });
  s.addText(`As raw text, Qwen3-32B leaves ${f1(phRaw)}% placeholders.`, T({ x: 0.66, y: 4.26, w: 4.15, h: 0.18, fontSize: 7.5, color: C.muted, valign: "middle" }));
  chartTitle(s, 5.15, 1.46, 4.4, "Recall (%), 6,374 test papers");
  hbars(s, [["Qwen3-32B · chat question", Q.chat, C.bar], ["Qwen3-32B · BibTeX inside the chat", Q.bib3chat, C.coral],
    ["Qwen3-32B · BibTeX as raw text", Q.bib3, C.blue], ["Gemma 4 (chat) · chat question", G.chat, C.bar],
    ["Gemma 4 (chat) · BibTeX inside the chat", G.bib3chat, C.coral]], { x: 5.05, y: 1.66, w: 4.55, h: 2.18, max: 6.7 });
  card(s, 5.15, 3.9, 4.4, 0.58, C.tint, "Reading");
  s.addText([{ text: `Qwen3-32B: ${f1(Q.bib3chat)}% inside the chat against ${f1(Q.bib3)}% as raw text (${minus(chatInVsRaw)}). `, options: { bold: true, color: C.dblue } },
    { text: `Gemma: ${f1(G.chat)}% → ${f1(G.bib3chat)}%.`, options: { color: C.body } }],
    T({ x: 5.3, y: 3.9, w: 4.1, h: 0.58, fontSize: 8.5, valign: "middle" }));
  addNotes(s);
}

// ------------------------------------------------------------------ 08 Gemma 4 pretrained
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "08", "Part 3  ·  How general is asking well?", `Gemma 4 Pretrained: ${f1(G.base)}%, the Best Single Answer`,
    `Gemma 4’s pretrained model recalls ${f1(G.base)}% in BibTeX; its chat version shows only about a ninth of the true names.`);
  if (timesTrue < 8.5 || timesTrue >= 9.5) throw new Error("slide 08 says 'a ninth': check");
  lead(s, "The pretrained model, the version before chat tuning, continues raw text, so we asked it the BibTeX question.");
  card(s, 0.5, 1.46, 4.45, 3.02, C.gray, "Example");
  s.addText([{ text: "Example (2000)  ", options: { bold: true, color: C.text } },
    { text: "“Relationship of subjective and objective social status with psychological and physiological functioning …”", options: { color: C.body } }],
    T({ x: 0.66, y: 1.54, w: 4.15, h: 0.42, fontSize: 8.5, valign: "top" }));
  s.addText("True authors: Adler, Epel, Castellazzo, Ickovics", T({ x: 0.66, y: 1.98, w: 4.15, h: 0.2, fontSize: 8, color: C.slate, valign: "middle" }));
  // RESULTS.md 10G: the answers of both checkpoints to this paper.
  const rows = [
    ["Chat version, chat question", "Stella Frost; Kirsten S. Moore; …", "invented", C.coral],
    ["Chat version, BibTeX inside the chat", "Author, Name", "a placeholder", C.coral],
    ["Pretrained model, BibTeX", "Nancy E Adler; Elissa S Epel; Gail Castellazzo; Jeannette R Ickovics", "all four", C.blue],
    ["Pretrained model, fake title", "ten other people", "so the answer above comes from the paper", C.slate],
  ];
  rows.forEach(([how, answer, verdict, col], i) => {
    const y = 2.28 + i * 0.52;
    s.addText(how, T({ x: 0.66, y, w: 1.3, h: 0.44, fontSize: 8, bold: true, color: C.text, valign: "middle" }));
    answerBox(s, 2.02, y, 2.79, 0.44, answer, verdict, col, 8);
  });
  chartTitle(s, 5.15, 1.46, 4.4, "Recall (%), Gemma 4 31B, 6,374 test papers");
  hbars(s, [["Chat version · chat question", G.chat, C.bar], ["Chat version · BibTeX in the chat", G.bib3chat, C.bar],
    ["Pretrained · publication list", G.list3, C.lblue], ["Pretrained · BibTeX, no examples", G.bib0, C.blue],
    ["Pretrained · BibTeX, 3 examples", G.base, C.dblue], ["For reference: Qwen3-32B · BibTeX", Q.bib3, C.pale]],
  { x: 5.05, y: 1.66, w: 4.55, h: 2.12, max: 12.2 });
  card(s, 5.15, 3.84, 4.4, 0.64, C.tint, "Reading");
  s.addText([{ text: `Cited 513+ times: ${f1(G.baseHot)}% `, options: { bold: true, color: C.dblue } },
    { text: `(chat version ${f1(G.chatHot)}%), with ${Math.round(timesTrue)}× its true names. On the same model, BibTeX instead of a list gives ${f1(gapForm)} of the ${f1(gapAll)} points; the other ${f1(gapRest)} cannot be split.`, options: { color: C.body } }],
    T({ x: 5.3, y: 3.84, w: 4.1, h: 0.64, fontSize: 8.5, valign: "middle" }));
  addNotes(s);
}

// ------------------------------------------------------------------ 09 Takeaways
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "09", "Summary", "Takeaways and What Is Left",
    "Compare every method with one BibTeX answer, claim memory only with hard-known, and aim at generating true names.");
  s.addText("What we learned", T({ x: 0.5, y: 1.14, w: 5.0, h: 0.26, fontSize: 10.5, bold: true, color: C.text, valign: "middle" }));
  const learned = [
    ["Chat answers understate memory", `Gemma 4’s chat answer shows about a ninth of the true names its pretrained model writes (${f1(G.chat)}% against ${f1(G.base)}%). One BibTeX answer is a free baseline.`],
    ["Multiple-choice “knowing” is mostly the field", `A fake title keeps ${pct(kept.mc)} of it, but only ${pct(kept.q)} of the true names. Claim memory of a paper with the strict hard-known label.`],
    ["Generation is the bottleneck", `The probe’s signal is real (AUC ${aucProbe.toFixed(2)}) but adds ${probeGain.split(" ")[0].slice(1)} points; cheap signals reach ${f1(K.best)}%; even the answer key only ${f1(K.oracle)}%.`],
  ];
  learned.forEach(([h, t], i) => {
    const y = 1.48 + i * 1.0;
    card(s, 0.5, y, 5.2, 0.9, C.gray, h);
    circle(s, 0.64, y + 0.12, String(i + 1), C.blue, 0.24);
    s.addText(h, T({ x: 1.0, y: y + 0.09, w: 4.55, h: 0.26, fontSize: 10, bold: true, color: C.text, valign: "middle" }));
    s.addText(t, T({ x: 1.0, y: y + 0.38, w: 4.6, h: 0.46, fontSize: 8.5, color: C.body, valign: "top" }));
  });
  card(s, 5.9, 1.14, 3.65, 3.34, C.tint, "Status");
  s.addText("Where we are", T({ x: 6.06, y: 1.24, w: 3.3, h: 0.26, fontSize: 10.5, bold: true, color: C.dblue }));
  const plan = [
    ["DONE", "Fake titles: memory or topic?"],
    ["DONE", "Hidden-state probe; combined signals"],
    ["DONE", "BibTeX checks: examples, rerun, 8-bit"],
    ["DONE", "Newer models in 16-bit; BibTeX in the chat"],
    ["DONE", "Gemma 4 pretrained: the best single answer"],
    ["PAPER", "All of it in the draft paper (14 pages); main results on the poster"],
    ["LEFT", "Optional GPU run: the probe inside the BibTeX prompt"],
    ["LEFT", "Fake titles on the hardest multiple choice; more pretrained models"],
  ];
  plan.forEach(([tag, text], i) => {
    const y = 1.56 + i * 0.36;
    const done = tag === "DONE", left = tag === "LEFT";
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.06, y: y + 0.06, w: 0.56, h: 0.22, rectRadius: 0.04,
      fill: { color: done ? C.blue : left ? C.white : C.dblue }, line: { color: done ? C.blue : left ? "C9CEF5" : C.dblue } });
    s.addText(tag, T({ x: 6.06, y: y + 0.06, w: 0.56, h: 0.22, fontSize: 7, bold: true, color: left ? C.dblue : C.white, align: "center", valign: "middle" }));
    s.addText(text, T({ x: 6.72, y, w: 2.75, h: 0.34, fontSize: 8, color: C.body, valign: "middle" }));
  });
  addNotes(s);
}

// The probe chart's reference series (the sample count): pptxgenjs styles every series of a line chart alike, so
// writeDeck() makes this one dashed and without markers.
function REF_SERIES(auc) { return `Counting (${auc.toFixed(3)})`; }

// pptxgenjs gives chart text a Latin font only; WPS then draws ± and ’ in chart labels with the
// theme's Chinese font (DengXian), so name the same font for East Asian and complex scripts too.
async function writeDeck() {
  const zip = await JSZip.loadAsync(await pres.write({ outputType: "nodebuffer" }));
  const ref = REF_SERIES(aucCount);
  let refDone = 0;
  for (const name of Object.keys(zip.files).filter((n) => /^ppt\/charts\/chart\d+\.xml$/.test(n))) {
    let xml = await zip.file(name).async("string");
    xml = xml.replace(/<a:latin typeface="([^"]+)"\/>(?!<a:ea)/g, '<a:latin typeface="$1"/><a:ea typeface="$1"/><a:cs typeface="$1"/>');
    xml = xml.replace(/<c:ser>[\s\S]*?<\/c:ser>/g, (ser) => {
      if (!ser.includes(`<c:v>${ref}</c:v>`)) return ser;
      refDone++;
      return ser.replace('<a:prstDash val="solid"/>', '<a:prstDash val="dash"/>').replace(/<c:symbol val="[^"]+"\/>/, '<c:symbol val="none"/>');
    });
    zip.file(name, xml);
  }
  if (refDone !== 1) throw new Error(`reference series patched ${refDone} times, expected 1`);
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
  console.log(`${notes.length} slides, notes ${total} words (about ${(total / 140).toFixed(1)} min at 140 words a minute), from ${path.relative(ROOT, SCRIPT_MD)}`);
  notes.forEach((sl) => console.log(`  ${sl.num} ${sl.title}: ${words(sl.text)} words`));
});
