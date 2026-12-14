// Build Minyan's slides for Update 3 (2026-11-16), in the team template of build_update2.js
// (10 x 5.625 in, Arial, blue accent 5B6CFF, presenter pill, key-message bar, page number =
// section number). They cover the work since the last update (session 3) and start each slide
// from the question the check answers. Numbers come from data/outputs/g4_bf16/analysis.
//
//   node tools/slides/build_update3.js   -> docs/slides/Generate_then_Select_Update3.pptx and _script.md
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const JSZip = require("jszip");

const ROOT = path.resolve(__dirname, "..", "..");
const ANALYSIS = path.join(ROOT, "data", "outputs", "g4_bf16", "analysis");
const FONT = "Arial";
const OUT = process.env.OUT || path.join(ROOT, "docs", "slides", "Generate_then_Select_Update3.pptx");

const C = {
  blue: "5B6CFF", dblue: "3442C8", tint: "EEF0FF", gray: "F3F4F6", coral: "E2614A", coralTint: "FFF1ED",
  text: "191919", body: "333333", muted: "8A8A8A", line: "A1A1A1", border: "E5E7EB", white: "FFFFFF", slate: "4B5563",
  bar: "B8BCC6",
};

function csv(name) {
  const [head, ...rows] = fs.readFileSync(path.join(ANALYSIS, name), "utf8").trim().split(/\r?\n/);
  const cols = head.split(",");
  return rows.map((r) => {
    const cells = r.match(/("[^"]*"|[^,]+)/g).map((c) => c.replace(/^"|"$/g, ""));
    return Object.fromEntries(cols.map((c, i) => [c, cells[i]]));
  });
}
const pct = (x, digits = 1) => +(100 * x).toFixed(digits);
const num = (n) => n.toLocaleString("en-US");

// ---- numbers -------------------------------------------------------------
const ladder = csv("session3_ladder.csv");
const passed = (level, condition) => pct(+ladder.find((r) => r.level === level && r.condition === condition)[">=3 of 4"]);
const yesno = Object.fromEntries(csv("session3_yesno.csv").map((r) => [r.level, pct(+r.AUC)]));
const likelihood = csv("session3_likelihood.csv");
const pmi = (level) => pct(+likelihood.find((r) => r.level === level && r.score.startsWith("PMI")).AUC);
const mcAuc = (level) => pct(+ladder.find((r) => r.level === level && r.condition === "standard").AUC);
const selection = csv("session3_selection.csv").filter((r) => r.papers === "test");
const sel = (score) => selection.find((r) => r.score === score);
const catchPapers = csv("session3_catch_by_paper.csv");
const labels = Object.fromEntries(csv("session3_labels.csv").map((r) => [r.paper_id, r]));
const known = catchPapers.filter((r) => r["L1 label"] === "known");
const share = (rows, col) => Math.round(100 * rows.filter((r) => r[col] === "True").length / rows.length);
const nKnown = known.length;
const nKnownBoth = known.filter((r) => r.both === "True").length;
const nHard = Object.values(labels).filter((r) => r.hard_known === "True").length;
const nHardBoth = catchPapers.filter((r) => r.both === "True" && labels[r.paper_id].hard_known === "True").length;
const gap = csv("session3_gap_by_bin.csv");
// Per-question shares of the catch trials (analysis/session3_summary.md, section 3).
const CATCH = { present: { right: 58.1, none: 36.7, wrong: 5.1 }, removed: { right: 72.1, none: 0, wrong: 27.9 } };

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";
pres.title = "Generate-then-Select: Update 3";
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

function frame(slide, num, section, title, key) {
  current = { num, section, title };
  slide.addText([{ text: num, options: { bold: true, color: C.blue } }, { text: `  ${section}`, options: { color: C.muted } }],
    T({ x: 0.5, y: 0.26, w: 4, h: 0.25, fontSize: 9, valign: "top", objectName: "Section label" }));
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.72, y: 0.22, w: 1.83, h: 0.31, rectRadius: 0.08,
    fill: { color: C.tint }, line: { color: C.tint }, objectName: "Presenter pill" });
  slide.addText([{ text: "Presenter  ", options: { color: C.muted } }, { text: "Minyan Xu", options: { bold: true, color: C.dblue } }],
    T({ x: 7.72, y: 0.22, w: 1.83, h: 0.31, fontSize: 8, align: "center", valign: "middle", objectName: "Presenter" }));
  slide.addText(title, T({ x: 0.5, y: 0.56, w: 9, h: 0.45, fontSize: 22, bold: true, color: C.text, valign: "middle", objectName: "Title" }));
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 4.66, w: 9.05, h: 0.4, rectRadius: 0.06,
    fill: { color: C.tint }, line: { color: C.tint }, objectName: "Key message" });
  slide.addText(key, T({ x: 0.68, y: 4.66, w: 8.7, h: 0.4, fontSize: 9.5, bold: true, color: C.dblue, valign: "middle", objectName: "Key message text" }));
  slide.addText(num, T({ x: 9.05, y: 5.25, w: 0.5, h: 0.22, fontSize: 7, color: C.muted, align: "right", valign: "top", objectName: "Page number" }));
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

function circle(slide, x, y, label, fill) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: 0.26, h: 0.26, fill: { color: fill }, line: { color: fill } });
  slide.addText(label, T({ x, y, w: 0.26, h: 0.26, fontSize: 9, bold: true, color: C.white, align: "center", valign: "middle" }));
}

const axis = { catAxisLabelColor: C.body, valAxisLabelColor: C.muted, catAxisLabelFontFace: FONT, valAxisLabelFontFace: FONT,
  catAxisLabelFontSize: 8, valAxisLabelFontSize: 7, valGridLine: { color: C.border, size: 0.5 }, catGridLine: { style: "none" },
  catAxisLineShow: false, valAxisLineShow: false, dataLabelFontFace: FONT, dataLabelFontSize: 7.5, dataLabelColor: C.body,
  legendFontFace: FONT, legendFontSize: 8, legendColor: C.body };

// ------------------------------------------------------------------ 01 Recap
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "01", "Recap", "Recap: The Model Picks Authors It Cannot Name",
    "Since the last update: we stress-tested the “known” label and looked for a better way to pick the true author.");
  lead(s, "One model (Qwen3-32B), 9,108 papers. The task: given a paper’s title and year, name its authors.");
  const cards = [
    [C.gray, C.slate, "ASKED OPENLY", "“Who are the authors of this paper?”", "2%", "of papers: most authors right (222 of 9,108)"],
    [C.tint, C.dblue, "MULTIPLE CHOICE", "The true author list among four lists", "70%", "of papers: the true list is picked. The team calls them “known”."],
    [C.coralTint, C.coral, "OUR METHOD: GENERATE, THEN SELECT", "Ask 50 times, keep the names that recur", "+29%", "true authors, and 80% fewer invented names (last update)"],
  ];
  cards.forEach(([fill, col, tag, how, big, text], i) => {
    const x = 0.5 + i * 3.083;
    card(s, x, 1.48, 2.883, 1.34, fill, tag);
    s.addText(tag, T({ x: x + 0.16, y: 1.58, w: 2.6, h: 0.2, fontSize: 7.5, bold: true, color: col, charSpacing: 0.5, valign: "middle" }));
    s.addText(how, T({ x: x + 0.16, y: 1.8, w: 2.6, h: 0.26, fontSize: 9.5, color: C.text, valign: "middle" }));
    s.addText(big, T({ x: x + 0.16, y: 2.14, w: 1.05, h: 0.56, fontSize: 24, bold: true, color: col, valign: "middle" }));
    s.addText(text, T({ x: x + 1.22, y: 2.14, w: 1.55, h: 0.56, fontSize: 8.5, color: C.body, valign: "middle" }));
  });
  card(s, 0.5, 2.98, 3.6, 1.5, C.gray, "The gap");
  s.addText("The gap we study", T({ x: 0.66, y: 3.08, w: 3.3, h: 0.26, fontSize: 10.5, bold: true, color: C.text }));
  s.addText("The model seems to know many authors that it cannot write down. Two jobs follow:",
    T({ x: 0.66, y: 3.38, w: 3.3, h: 0.4, fontSize: 9, color: C.body, valign: "top" }));
  s.addText([{ text: "Measure  ", options: { bold: true, color: C.text } }, { text: "Is “known” real?", options: { color: C.body, breakLine: true } },
    { text: "Method  ", options: { bold: true, color: C.text } }, { text: "Get the names out, using outputs only.", options: { color: C.body } }],
    T({ x: 0.66, y: 3.82, w: 3.3, h: 0.56, fontSize: 9, valign: "top", paraSpaceAfter: 3 }));
  card(s, 4.3, 2.98, 5.25, 1.5, C.tint, "New");
  s.addText("New in this update: three questions", T({ x: 4.46, y: 3.08, w: 4.9, h: 0.26, fontSize: 10.5, bold: true, color: C.dblue }));
  const news = [["Is “known” real?", "a “none of the above” check, a leak, a strict label"],
    ["Does it matter how we ask?", "choose, yes/no, or probability"],
    ["Can we pick the true author better?", "scores beyond counting"]];
  news.forEach(([h, t], i) => {
    const y = 3.42 + i * 0.34;
    circle(s, 4.46, y, String(i + 1), C.blue);
    s.addText([{ text: `${h}  `, options: { bold: true, color: C.text } }, { text: t, options: { color: C.body } }],
      T({ x: 4.82, y, w: 4.6, h: 0.26, fontSize: 9, valign: "middle" }));
  });
  addNotes(s, [
    "Let me start with a short recap, because everything today builds on it. We give Qwen3-32B a paper’s title and year and ask who wrote it. Asked openly, it gets most authors right for only about 2 percent of papers.",
    "But if we show it four author lists, it picks the true one for 70 percent of papers. The team calls these papers known: the model seems to hold the answer but cannot write it down.",
    "My track tries to get those names out using only the model’s outputs: ask fifty times, and keep the names that come back again and again. Last time I showed that this names 29 percent more true authors and invents 80 percent fewer names.",
    "Since then I asked three questions. Is the known label real? Does it matter how we ask? And can we pick the true author better than by counting?",
  ]);
}

// ------------------------------------------------------------------ 02 Catch trials
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "02", "None of the above", "Is “Known” Real? Adding “None of the Above”",
    `Only half of the “known” papers pass both checks; the rest reject the true list or accept a wrong one.`);
  lead(s, "If the model truly knows a paper, it should also notice when the true list is missing. So we add a fourth option.");
  const chips = (y, items, right) => items.forEach((t, i) => {
    const x = 0.5 + i * 1.345;
    const on = i === right;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 1.265, h: 0.3, rectRadius: 0.05,
      fill: { color: on ? C.blue : C.white }, line: { color: on ? C.blue : C.border } });
    s.addText(t, T({ x, y, w: 1.265, h: 0.3, fontSize: 8.5, bold: on, color: on ? C.white : C.body, align: "center", valign: "middle" }));
  });
  s.addText([{ text: "Check 1  ", options: { bold: true, color: C.text } }, { text: "The true list is one of the options", options: { color: C.body } },
    { text: "    (blue = the right choice)", options: { color: C.muted, fontSize: 8 } }],
    T({ x: 0.5, y: 1.46, w: 5.3, h: 0.24, fontSize: 9.5, valign: "middle" }));
  chips(1.72, ["True list", "Wrong list", "Wrong list", "None of the above"], 0);
  s.addText([{ text: "Check 2  ", options: { bold: true, color: C.text } }, { text: "The true list is removed", options: { color: C.body } }],
    T({ x: 0.5, y: 2.14, w: 5.3, h: 0.24, fontSize: 9.5, valign: "middle" }));
  chips(2.4, ["Wrong list", "Wrong list", "Wrong list", "None of the above"], 3);
  s.addText("What the model chose (% of questions, all 9,108 papers)",
    T({ x: 0.5, y: 2.86, w: 5.3, h: 0.24, fontSize: 9.5, bold: true, color: C.text, valign: "middle" }));
  const cats = ["Check 1", "Check 2"];
  s.addChart(pres.charts.BAR, [
    { name: "The right choice", labels: cats, values: [CATCH.present.right, CATCH.removed.right] },
    { name: "“None”, although the true list is there", labels: cats, values: [CATCH.present.none, CATCH.removed.none] },
    { name: "A wrong list", labels: cats, values: [CATCH.present.wrong, CATCH.removed.wrong] },
  ], { ...axis, x: 0.4, y: 3.06, w: 5.5, h: 1.5, barDir: "bar", barGrouping: "stacked", barGapWidthPct: 45,
    chartColors: [C.blue, C.slate, C.coral], showValue: true, dataLabelPosition: "ctr", dataLabelFormatCode: "0;-0;;",
    dataLabelColor: C.white, dataLabelFontSize: 8, dataLabelFontBold: true, catAxisOrientation: "maxMin",
    valAxisMinVal: 0, valAxisMaxVal: 100, valAxisHidden: true, valGridLine: { style: "none" }, showLegend: true, legendPos: "b",
    catAxisLabelFontSize: 8.5 });
  card(s, 6.05, 1.46, 3.5, 3.02, C.tint, "Known papers");
  s.addText(`The ${num(nKnown)} “known” papers`, T({ x: 6.23, y: 1.58, w: 3.15, h: 0.26, fontSize: 10.5, bold: true, color: C.dblue }));
  s.addText("Per paper: right in at least 3 of the 4 option orders", T({ x: 6.23, y: 1.86, w: 3.15, h: 0.22, fontSize: 8, color: C.muted, valign: "middle" }));
  const rows = [[`${share(known, "hit")}%`, "pass check 1: they pick the true list when it is there"],
    [`${share(known, "reject")}%`, "pass check 2: they say “none” when it is removed"]];
  rows.forEach(([v, t], i) => {
    const y = 2.24 + i * 0.6;
    s.addText(v, T({ x: 6.23, y, w: 0.85, h: 0.46, fontSize: 18, bold: true, color: C.text, valign: "middle" }));
    s.addText(t, T({ x: 7.1, y, w: 2.3, h: 0.46, fontSize: 9, color: C.body, valign: "middle" }));
  });
  s.addShape(pres.shapes.LINE, { x: 6.23, y: 3.5, w: 3.15, h: 0, line: { color: "C9CEF5", width: 0.75 } });
  s.addText(`${share(known, "both")}%`, T({ x: 6.23, y: 3.62, w: 1.25, h: 0.7, fontSize: 30, bold: true, color: C.dblue, valign: "middle" }));
  s.addText(`pass both checks: ${num(nKnownBoth)} papers`, T({ x: 7.5, y: 3.62, w: 1.9, h: 0.7, fontSize: 10, bold: true, color: C.text, valign: "middle" }));
  addNotes(s, [
    "First, is known real? If the model truly knows a paper, it should also notice when the true list is missing. So I added a fourth option, none of the above, and ran two checks.",
    "In check one the true list is there, and the model should pick it. In check two I remove the true list, so the right answer is none of the above.",
    "Look at the bars. In check one the model picks the true list in 58 percent of questions, but in 37 percent it says none, although the truth is right there. In check two it correctly says none in 72 percent, but in 28 percent it accepts a wrong list.",
    `Now take the ${num(nKnown)} known papers. Only ${share(known, "both")} percent of them pass both checks. So about half of known is solid, and for the other half the model is not sure.`,
  ]);
}

// ------------------------------------------------------------------ 03 Leak
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "03", "Test design", "A Leak in the Original Paper’s Hard Test",
    `With the leak closed, ${Math.round(passed("L4", "standard"))}% of papers pass instead of ${Math.round(passed("L4r", "standard"))}%: the model knows the group better than the exact paper.`);
  lead(s, "The original paper’s hardest test replaces one author with a real collaborator. It can be solved without knowing the paper.");
  s.addText([{ text: "Example: “Gradient-based learning applied to document recognition” (1998).  " },
    { text: "Red", options: { bold: true, color: C.coral } }, { text: " = the collaborator swapped in." }],
    T({ x: 0.5, y: 1.4, w: 9.05, h: 0.22, fontSize: 8.5, color: C.muted, valign: "middle" }));
  const truth = ["Y. LeCun", "L. Bottou", "Y. Bengio", "P. Haffner"];
  const designs = [
    { x: 0.5, fill: C.coralTint, col: C.coral, head: "Original design: each wrong list swaps a different author",
      swaps: [[1, "G. Hinton"], [3, "J. Bruna"], [2, "A. Szlam"]],
      note: "Every name in list A also appears in other lists, and A is the only such list. Comparing the options is enough to find it.",
      own: passed("L4r", "standard"), other: passed("L4r", "title_swapped") },
    { x: 5.13, fill: C.tint, col: C.dblue, head: "Our fix: every wrong list swaps the same position",
      swaps: [[1, "G. Hinton"], [1, "J. Bruna"], [1, "A. Szlam"]],
      note: "The four lists now differ in one name only. Nothing but knowing the paper points to A.",
      own: passed("L4", "standard"), other: passed("L4", "title_swapped") },
  ];
  designs.forEach((d) => {
    card(s, d.x, 1.68, 4.42, 2.2, d.fill, d.head);
    s.addText(d.head, T({ x: d.x + 0.16, y: 1.76, w: 4.1, h: 0.26, fontSize: 10, bold: true, color: d.col, valign: "middle" }));
    const options = [truth.map((n) => [n, false]), ...d.swaps.map(([pos, name]) => truth.map((n, i) => (i === pos ? [name, true] : [n, false])))];
    options.forEach((names, r) => {
      const y = 2.08 + r * 0.33;
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: d.x + 0.16, y, w: 4.1, h: 0.29, rectRadius: 0.04, fill: { color: C.white }, line: { color: C.border } });
      s.addShape(pres.shapes.OVAL, { x: d.x + 0.22, y: y + 0.045, w: 0.2, h: 0.2, fill: { color: r ? C.slate : C.blue }, line: { color: r ? C.slate : C.blue } });
      s.addText("ABCD"[r], T({ x: d.x + 0.22, y: y + 0.045, w: 0.2, h: 0.2, fontSize: 7.5, bold: true, color: C.white, align: "center", valign: "middle" }));
      const runs = names.flatMap(([n, swapped], i) => [
        { text: n, options: swapped ? { bold: true, color: C.coral } : { color: C.body } },
        ...(i < names.length - 1 ? [{ text: ", ", options: { color: C.body } }] : [])]);
      if (!r) runs.push({ text: "    true list", options: { color: C.blue, bold: true, fontSize: 7.5 } });
      s.addText(runs, T({ x: d.x + 0.5, y, w: 3.7, h: 0.29, fontSize: 9, valign: "middle" }));
    });
    s.addText(d.note, T({ x: d.x + 0.16, y: 3.42, w: 4.1, h: 0.4, fontSize: 8.5, color: C.body, valign: "middle" }));
    s.addText([{ text: "Papers that pass:  ", options: { color: C.muted } },
      { text: `${Math.round(d.own)}%`, options: { bold: true, color: C.text, fontSize: 13 } }, { text: " with the right title    ", options: { color: C.body } },
      { text: `${Math.round(d.other)}%`, options: { bold: true, color: d.col, fontSize: 13 } }, { text: " with another paper’s title", options: { color: C.body } }],
      T({ x: d.x, y: 3.98, w: 4.42, h: 0.4, fontSize: 9, valign: "middle" }));
  });
  addNotes(s, [
    "Second, a problem in how hard tests are built. The original paper’s hardest test keeps the true list and replaces one author with a real collaborator. Here is a famous example, the LeNet paper.",
    "On the left is the original design: each wrong list swaps a different author. Notice that every name in the true list also appears in the other lists, and it is the only list like that. A model can find it by comparing the options, without knowing the paper. And it does: even when we show another paper’s title, 41 percent of papers still pass.",
    "On the right is our fix: every wrong list swaps the same position, so the four lists differ in exactly one name. With another paper’s title, only 15 percent pass, which is our floor.",
    "And with the right title, only 36 percent pass instead of 65. So the model often knows the group, but not exactly who wrote this paper.",
  ]);
}

// ------------------------------------------------------------------ 04 Strict label
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  const lo = gap[0], hi = gap[gap.length - 1];
  frame(s, "04", "Strict label", "How Many Papers Does the Model Really Know?",
    `Under strict checks “known” shrinks from ${num(nKnown)} to ${num(nHard)} papers; for the least-cited papers, from ${Math.round(100 * lo.l1)}% to ${Math.round(100 * lo.all)}%.`);
  lead(s, "Every method in the team is tested on the “known” papers. So we count how many stay “known” under stricter checks.");
  const rows = [
    ["Known on the team test", nKnown, C.blue],
    ["… and pass both “none of the above” checks", nKnownBoth, C.bar],
    ["Known at every difficulty level", nHard, C.dblue],
    ["… and pass both “none of the above” checks", nHardBoth, C.bar],
  ];
  rows.forEach(([label, n, col], i) => {
    const y = 1.5 + i * 0.6;
    const w = 3.45 * n / nKnown;
    s.addText(label, T({ x: 0.5, y, w: 4.3, h: 0.22, fontSize: 9, color: C.body, valign: "middle" }));
    s.addShape(pres.shapes.RECTANGLE, { x: 0.5, y: y + 0.24, w, h: 0.24, fill: { color: col }, line: { color: col } });
    s.addText(num(n), T({ x: 0.5 + w + 0.1, y: y + 0.2, w: 0.9, h: 0.32, fontSize: 12, bold: true, color: C.text, valign: "middle" }));
  });
  s.addText("Difficulty levels: wrong lists from the same years, similar topics and equally famous teams, one co-author swapped, and the model’s own wrong answers.",
    T({ x: 0.5, y: 3.98, w: 4.3, h: 0.5, fontSize: 8, color: C.muted, valign: "middle" }));
  s.addText("Papers whose true list the model picks (%), by citations",
    T({ x: 5.05, y: 1.46, w: 4.5, h: 0.24, fontSize: 9.5, bold: true, color: C.text, valign: "middle" }));
  const bins = gap.map((b) => b.citation_bin.replace("-", "–"));
  s.addChart(pres.charts.LINE, [
    { name: "On the team test", labels: bins, values: gap.map((b) => pct(+b.l1)) },
    { name: "At every difficulty level", labels: bins, values: gap.map((b) => pct(+b.all)) },
  ], { ...axis, x: 4.95, y: 1.68, w: 4.7, h: 2.85, chartColors: [C.blue, C.coral], lineSize: 2, lineDataSymbol: "circle",
    lineDataSymbolSize: 5, showLegend: true, legendPos: "t", valAxisMinVal: 0, valAxisMaxVal: 100, valAxisMajorUnit: 20,
    catAxisLabelFontSize: 6.5, catAxisLabelRotate: 315, catAxisLabelFrequency: 1 });
  addNotes(s, [
    "Putting the checks together: how many papers does the model really know?",
    `On the team test, ${num(nKnown)} papers are known. About half of them, ${num(nKnownBoth)}, also pass both none-of-the-above checks. If we require a paper to pass every difficulty level I built, including the swap test and the model’s own wrong answers, ${num(nHard)} remain. And ${num(nHardBoth)} pass everything.`,
    `On the right you see this by citations. The upper line is the team test, the lower line is every level. For the least-cited papers, recognition falls from ${Math.round(100 * lo.l1)} percent to ${Math.round(100 * lo.all)} percent. Even for the most-cited papers it is ${Math.round(100 * hi.all)} percent, not 100.`,
    "This matters for all of us, because every method is evaluated on the known papers. My suggestion is to report results on both the normal and the strict label.",
  ]);
}

// ------------------------------------------------------------------ 05 Formats
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "05", "How we ask", "Does It Matter How We Ask? Choosing Beats Probability",
    "Recognition holds information that generation probability lacks: this is why we select after generating.");
  lead(s, "The same true and wrong lists, tested in three ways. Score: how often the true list beats a wrong one (50% = coin flip).");
  const ways = [
    [C.blue, "Choose", "“Which of these four lists is the author list?”"],
    [C.slate, "Yes or no", "“Is this the author list?” One list at a time."],
    [C.coral, "Probability", "No question: how likely is the model to write this list itself, given the title?"],
  ];
  ways.forEach(([col, head, text], i) => {
    const y = 1.46 + i * 1.02;
    card(s, 0.5, y, 3.25, 0.92, C.gray, head);
    circle(s, 0.64, y + 0.12, String(i + 1), col);
    s.addText(head, T({ x: 1.0, y: y + 0.1, w: 2.6, h: 0.3, fontSize: 10.5, bold: true, color: C.text, valign: "middle" }));
    s.addText(text, T({ x: 1.0, y: y + 0.4, w: 2.62, h: 0.46, fontSize: 8.5, color: C.body, valign: "top" }));
  });
  const groups = ["Wrong lists: other papers’ teams", "Wrong lists: the model’s own wrong answers"];
  s.addChart(pres.charts.BAR, [
    { name: "1 Choose", labels: groups, values: [mcAuc("L1"), mcAuc("L5")] },
    { name: "2 Yes or no", labels: groups, values: [yesno.L1, yesno.L5] },
    { name: "3 Probability", labels: groups, values: [pmi("L1"), pmi("L5")] },
  ], { ...axis, x: 3.9, y: 1.4, w: 5.75, h: 2.3, barDir: "col", barGrouping: "clustered", barGapWidthPct: 70,
    chartColors: [C.blue, C.slate, C.coral], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0",
    valAxisMinVal: 50, valAxisMaxVal: 100, valAxisMajorUnit: 10, showLegend: true, legendPos: "t", catAxisLabelFontSize: 8.5 });
  card(s, 4.0, 3.74, 5.55, 0.74, C.coralTint, "Finding");
  s.addText([{ text: "Against its own wrong answers, the model’s probability is almost blind ", options: { color: C.body } },
    { text: `(${Math.round(pmi("L5"))}%)`, options: { bold: true, color: C.coral } },
    { text: ": it finds its own mistakes as likely as the truth. Choosing still works ", options: { color: C.body } },
    { text: `(${Math.round(mcAuc("L5"))}%)`, options: { bold: true, color: C.dblue } }, { text: ".", options: { color: C.body } }],
    T({ x: 4.16, y: 3.74, w: 5.25, h: 0.74, fontSize: 9.5, valign: "middle" }));
  addNotes(s, [
    "Third question: does it matter how we ask? I took the same true and wrong lists and tested them in three ways. One, choose: which of these four lists is right? Two, yes or no: is this list right, one list at a time. Three, probability: we ask nothing, and measure how likely the model is to write this list itself.",
    "The score is how often the true list beats a wrong one; 50 percent is a coin flip.",
    "When the wrong lists come from other papers, all three work, and choosing is best at 90 percent. But look at the right group, where the wrong lists are the model’s own wrong answers. Probability drops to 57 percent, almost a coin flip, because the model finds its own mistakes as likely as the truth. Choosing still reaches 71 percent.",
    "So recognition holds information that generation probability does not. That is exactly why our method generates first and selects afterwards.",
  ]);
}

// ------------------------------------------------------------------ 06 Selection
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  const count = sel("sample count (of 50)"), combo = sel("logistic on tune: count + reverse");
  frame(s, "06", "Selection", "Picking the True Author: Counting Plus a Reverse Check",
    "Counting is still the best single score; the reverse check is the only one that adds to it (top pick +4 points).");
  lead(s, "For each paper we take the 10 names its 50 samples give most often. Which score best separates true authors from invented names?");
  const scores = [
    ["Count", "how many of the 50 samples name the candidate"],
    ["Ask", "“Is X an author of this paper?” Yes or no"],
    ["Probability", "how likely the model is to answer with this name"],
    ["Probability − prior", "the same, minus how likely the name is for any paper"],
    ["Reverse check", "author first: how likely is this paper’s title to follow?"],
  ];
  scores.forEach(([head, text], i) => {
    const y = 1.5 + i * 0.58;
    s.addShape(pres.shapes.OVAL, { x: 0.5, y: y + 0.07, w: 0.1, h: 0.1, fill: { color: i === 0 || i === 4 ? C.blue : C.bar }, line: { color: i === 0 || i === 4 ? C.blue : C.bar } });
    s.addText(head, T({ x: 0.72, y, w: 3.6, h: 0.24, fontSize: 10, bold: true, color: C.text, valign: "middle" }));
    s.addText(text, T({ x: 0.72, y: y + 0.24, w: 3.6, h: 0.24, fontSize: 8.5, color: C.body, valign: "middle" }));
  });
  s.addText("How often a true author scores above an invented name (%, test papers)",
    T({ x: 4.6, y: 1.46, w: 4.95, h: 0.24, fontSize: 9.5, bold: true, color: C.text, valign: "middle" }));
  const bars = [["Count", count], ["Ask", sel("P(True)")], ["Probability", sel("log P(a | title)")],
    ["Probability − prior", sel("PMI: log P(a | title) - log P(a)")], ["Reverse check", sel("log P(title | a), reference list")],
    ["Count + reverse check", combo]];
  s.addChart(pres.charts.BAR, [{ name: "AUC", labels: bars.map((b) => b[0]), values: bars.map((b) => pct(+b[1].AUC)) }],
    { ...axis, x: 4.5, y: 1.66, w: 5.1, h: 1.98, barDir: "bar", barGapWidthPct: 45,
      chartColors: [C.blue, C.bar, C.bar, C.bar, C.bar, C.dblue], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0",
      dataLabelFontSize: 8.5, dataLabelFontBold: true, catAxisOrientation: "maxMin", valAxisMinVal: 50, valAxisMaxVal: 80,
      valAxisHidden: true, valGridLine: { style: "none" }, showLegend: false, catAxisLabelFontSize: 8.5 });
  card(s, 4.6, 3.7, 4.95, 0.78, C.tint, "Reverse check");
  s.addText([{ text: "Reverse check  ", options: { bold: true, color: C.dblue } },
    { text: "“LeCun, Y. et al. (1998). ___” Is this paper’s title a likely continuation? Reference lists are written author first. ", options: { color: C.body } },
    { text: `Added to the count, the top pick is a true author more often: ${pct(+count["top-1 true"])}% → ${pct(+combo["top-1 true"])}%.`, options: { bold: true, color: C.text } }],
    T({ x: 4.76, y: 3.7, w: 4.65, h: 0.78, fontSize: 8.5, valign: "middle" }));
  addNotes(s, [
    "Last, the selection step itself. For each paper I take the ten names that the fifty samples give most often, and I ask which score best separates true authors from invented names.",
    "Counting, how many samples name the candidate, gets 74 percent. Asking the model, is X an author, is worse, at 60. The probability of writing the name is 69, and correcting it for common names makes it worse, not better.",
    "The interesting one is the reverse check. Instead of going from the title to the author, I write the author first, as in a reference list, and measure how likely the model is to continue with this paper’s title.",
    "Alone it gets 64, but it is the only score that adds to counting. Together they reach 77 percent, and the top pick is a true author four points more often.",
  ]);
}

// ------------------------------------------------------------------ 07 Summary
{
  const s = pres.addSlide({ masterName: "TEAM_CONTENT" });
  frame(s, "07", "Summary", "What We Learned and What Comes Next",
    "Generate-then-select uses outputs only; with a strict label it sets a clean bar for the white-box methods.");
  s.addText("What we learned", T({ x: 0.5, y: 1.14, w: 5.0, h: 0.26, fontSize: 10.5, bold: true, color: C.text, valign: "middle" }));
  const learned = [
    ["“Known” is smaller than it looks", `${num(nKnown)} papers on the team test, ${num(nHard)} under strict checks. About half of the known papers fail a “none of the above” check.`],
    ["The model recognizes what its probability cannot tell", `Against its own wrong answers: choosing ${Math.round(mcAuc("L5"))}%, probability ${Math.round(pmi("L5"))}%. This supports generating first and selecting second.`],
    ["Best selector so far: count + reverse check", `True vs invented names: ${Math.round(pct(+sel("sample count (of 50)").AUC))}% → ${Math.round(pct(+sel("logistic on tune: count + reverse").AUC))}%. The top pick is a true author 4 points more often.`],
  ];
  learned.forEach(([h, t], i) => {
    const y = 1.5 + i * 1.0;
    card(s, 0.5, y, 5.2, 0.9, C.gray, h);
    circle(s, 0.64, y + 0.12, String(i + 1), C.blue);
    s.addText(h, T({ x: 1.0, y: y + 0.09, w: 4.55, h: 0.3, fontSize: 10.5, bold: true, color: C.text, valign: "middle" }));
    s.addText(t, T({ x: 1.0, y: y + 0.4, w: 4.55, h: 0.44, fontSize: 8.5, color: C.body, valign: "top" }));
  });
  card(s, 5.9, 1.14, 3.65, 3.34, C.tint, "Plan");
  s.addText("Where we are in the plan", T({ x: 6.06, y: 1.24, w: 3.3, h: 0.26, fontSize: 10.5, bold: true, color: C.dblue }));
  const plan = [
    ["DONE", "Harder recognition test with controls"],
    ["DONE", "Failure split: never generated or not chosen"],
    ["DONE", "Selection scores against baselines"],
    ["NEXT", "Reach more true authors per token: ask for authors not yet named"],
    ["11/30", "Same test papers as steering and J-Lens, in the draft paper"],
    ["12/14", "Final report and talk"],
  ];
  plan.forEach(([tag, text], i) => {
    const y = 1.62 + i * 0.46;
    const done = tag === "DONE";
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.06, y: y + 0.05, w: 0.56, h: 0.22, rectRadius: 0.04,
      fill: { color: done ? C.blue : C.white }, line: { color: done ? C.blue : "C9CEF5" } });
    s.addText(tag, T({ x: 6.06, y: y + 0.05, w: 0.56, h: 0.22, fontSize: 7, bold: true, color: done ? C.white : C.dblue, align: "center", valign: "middle" }));
    s.addText(text, T({ x: 6.72, y, w: 2.7, h: 0.34, fontSize: 8.5, color: C.body, valign: "middle" }));
  });
  addNotes(s, [
    `To sum up. One: known is smaller than it looks, ${num(nKnown)} papers on the team test but ${num(nHard)} under strict checks.`,
    "Two: the model can recognize what its own probability cannot tell, which supports generating first and selecting second.",
    "Three: the best selector so far is counting plus the reverse check.",
    "On the plan: the harder recognition test, the failure split and the selection scores are done. Next I will try ways to reach more true authors per token, such as asking for authors not yet named. And I will rerun everything on the team’s shared test papers, so that the three methods can be compared on the same papers in the draft due November 30. Thank you.",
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
  const md = ["# Talk script: Generate-then-Select, Update 3 (Minyan Xu)", "",
    `Seven slides, ${total} words: about ${Math.round(total / 140)} minutes at 140 words a minute. The same text is in each slide’s speaker notes.`, "",
    ...script.flatMap((sl) => [`## ${sl.num} ${sl.section}: ${sl.title}`, "", `*About ${Math.max(1, Math.round(words(sl.text) / 140 * 4) / 4)} min*`, "", sl.text, ""])];
  const mdPath = OUT.replace(/\.pptx$/, "_script.md");
  fs.writeFileSync(mdPath, md.join("\n"), "utf8");
  console.log(`wrote ${mdPath}`);
});
