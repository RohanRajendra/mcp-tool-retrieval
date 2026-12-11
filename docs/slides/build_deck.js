// Builds docs/slides/presentation.pptx. See docs/slides/README.md for how to run it.
// Slides are added one at a time as they are approved.
const path = require("path");
const pptxgen = require("pptxgenjs");

const SKILL_DIR = process.env.PPTX_SKILL_DIR;
if (!SKILL_DIR) throw new Error("Set PPTX_SKILL_DIR to the pptx skill folder (see README.md).");
const { applyTheme } = require(path.join(SKILL_DIR, "scripts", "apply_theme.js"));

const OUT = path.join(__dirname, "presentation.pptx");

// Change this to your name, then rebuild.
const PRESENTER = "Your Name";

const THEME = {
  name: "CS6200 Tool Retrieval",
  headFontFace: "Montserrat",
  bodyFontFace: "Lato",
  colors: {
    dk1: "1F2933", // main text, dark charcoal
    lt1: "F7F3EC", // background, soft off-white
    dk2: "6B7280", // muted gray: footers, subtitles
    lt2: "ECE5D9", // card fill, a shade darker than the background
    accent1: "6B4226", // the one accent: dark brown
    accent2: "8C6A4F",
    accent3: "A8927D",
    accent4: "3E4C59",
    accent5: "9AA1AB",
    accent6: "C9BBA8",
    hlink: "6B4226",
    folHlink: "8C6A4F",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in, 16:9
pres.title = "Retrieval Task for an Agent Orchestration System";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const W = 13.333;

// ---------- Layouts ----------
pres.defineSlideMaster({
  title: "TITLE",
  background: { color: HEX.lt1 },
  objects: [
    // short rule under the title
    { line: { x: W / 2 - 1.25, y: 3.6, w: 2.5, h: 0, line: { color: HEX.accent1, width: 2 } } },
    { placeholder: { options: { name: "title", type: "title", x: 1.0, y: 1.2, w: W - 2.0, h: 2.15,
        fontFace: THEME.headFontFace, fontSize: 44, bold: true, color: C.text1, align: "center", valign: "bottom", margin: 0 },
        text: "" } },
    { placeholder: { options: { name: "presenter", type: "body", x: 1.0, y: 3.85, w: W - 2.0, h: 0.55,
        fontFace: THEME.bodyFontFace, fontSize: 24, color: C.text1, align: "center", valign: "middle", margin: 0 },
        text: "" } },
    { placeholder: { options: { name: "subtitle", type: "body", x: 1.0, y: 4.45, w: W - 2.0, h: 0.5,
        fontFace: THEME.bodyFontFace, fontSize: 20, color: C.text2, align: "center", valign: "middle", margin: 0 },
        text: "" } },
  ],
});

pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: HEX.lt1 },
  slideNumber: { x: W - 1.1, y: 6.9, w: 0.6, h: 0.35, fontFace: THEME.bodyFontFace, fontSize: 12, color: HEX.dk2, align: "right" },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.45, w: W - 1.2, h: 0.9,
        fontFace: THEME.headFontFace, fontSize: 36, bold: true, color: C.text1, align: "left", valign: "middle", margin: 0 },
        text: "" } },
  ],
});

// ---------- Slide 1: Title ----------
pres.addSection({ title: "Title" });
{
  const s = pres.addSlide({ masterName: "TITLE", sectionTitle: "Title" });
  s.addText("Retrieval Task for an Agent Orchestration System", { placeholder: "title" });
  s.addText(PRESENTER, { placeholder: "presenter" });
  s.addText("CS6200 Information Retrieval Project · Fall 2026", { placeholder: "subtitle" });
  s.addNotes("Hi, I'm " + PRESENTER + ". My project asks how an AI agent can find the right tool among hundreds.");
}

// ---------- Shared helpers for content slides ----------
const X0 = 0.6, XW = W - 1.2; // content area
function heading(s, text, y, name, x = X0, w = XW) {
  s.addText(text, { x, y, w, h: 0.45, fontSize: 20, bold: true, color: C.accent1, margin: 0, valign: "middle", isTextBox: true, objectName: name });
}
function footer(s, text) {
  s.addText(text, { x: X0, y: 6.9, w: XW - 1.0, h: 0.35, fontSize: 12, color: C.text2, margin: 0, valign: "middle", isTextBox: true, objectName: "Footer" });
}

// ---------- Slide 2: Motivation ----------
pres.addSection({ title: "Background" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Background" });
  s.addText("Motivation", { placeholder: "title" });

  // Row 1: the flow
  heading(s, "Agents must find tools before using them", 1.55, "Flow heading");
  const steps = ["Developer request", "Retriever", "Top-10 tools", "Agent"];
  const bw = 2.5, bh = 1.0, by = 2.15;
  const gap = (XW - steps.length * bw) / (steps.length - 1);
  steps.forEach((label, i) => {
    const x = X0 + i * (bw + gap);
    const hero = label === "Retriever";
    s.addText(label, {
      shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.12, x, y: by, w: bw, h: bh,
      fill: { color: hero ? C.accent1 : C.background2 }, line: { type: "none" },
      fontSize: 20, bold: hero, color: hero ? C.background1 : C.text1, align: "center", valign: "middle",
      objectName: "Flow step " + (i + 1) + ": " + label,
    });
    if (i < steps.length - 1) {
      s.addShape(pres.shapes.LINE, {
        x: x + bw + 0.12, y: by + bh / 2, w: gap - 0.24, h: 0,
        line: { color: C.text2, width: 2, endArrowType: "triangle" }, objectName: "Flow arrow " + (i + 1),
      });
    }
    if (hero) {
      s.addText("14 servers · 388 tools", {
        x, y: by + bh + 0.08, w: bw, h: 0.4, fontSize: 18, italic: true, color: C.text2, align: "center", valign: "top", margin: 0,
        isTextBox: true, objectName: "Collection size",
      });
    }
  });

  // Row 2: three reasons
  heading(s, "Why classic retrieval falls short", 3.95, "Cards heading");
  const reasons = [
    "The agent writes the search, not a person",
    "One request often needs several tools",
    "Vendors ship duplicate tools, different names",
  ];
  const cg = 0.4, cw = (XW - 2 * cg) / 3, cy = 4.55, ch = 1.75;
  reasons.forEach((t, i) => {
    const x = X0 + i * (cw + cg);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x, y: cy, w: cw, h: ch, rectRadius: 0.12, fill: { color: C.background2 }, line: { type: "none" }, objectName: "Reason card " + (i + 1),
    });
    s.addText(String(i + 1), {
      x: x + 0.3, y: cy + 0.2, w: 0.6, h: 0.5, fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: C.accent1,
      margin: 0, valign: "middle", isTextBox: true, objectName: "Reason number " + (i + 1),
    });
    s.addText(t, {
      x: x + 0.3, y: cy + 0.75, w: cw - 0.6, h: 0.85, fontSize: 20, color: C.text1, margin: 0, valign: "top",
      isTextBox: true, objectName: "Reason text " + (i + 1),
    });
  });

  footer(s, "ToolRet (arXiv 2503.01763): strong IR models do poorly at tool retrieval");
  s.addNotes(
    "Before this course, I worked on a multi-agent orchestration system. Each agent could reach many tool servers, " +
    "so for every user request it first had to pick a few tools. We used the retrieval methods we knew, and they picked " +
    "tools poorly. An outside framework we plugged in did much better. This project is my attempt to understand why. " +
    "The cards are my guesses at the reasons.\n\nTransition: Here's a concrete case."
  );
}

// ---------- Slide 3: Motivation example ----------
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Background" });
  s.addText("Motivation", { placeholder: "title" });
  heading(s, "Same job, different vendors", 1.55, "Duplicate heading");
  // Tool text verbatim from data/tools.jsonl (description excerpts: first sentences, cut at "…")
  const tools = [
    { server: "Reference filesystem server (MCP project)", name: "move_file",
      desc: "Move or rename files and directories. Can move files between directories and rename them in a single operation. …",
      inputs: "Inputs: source, destination" },
    { server: "j0hanz filesystem server", name: "move",
      desc: "Move, rename, or copy files and directories inside the roots. …",
      inputs: "Inputs: moves, copy, overwrite" },
  ];
  const mid = 0.9, tw = (XW - mid) / 2, ty = 2.15, th = 2.75;
  tools.forEach((t, i) => {
    const x = X0 + i * (tw + mid);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: ty, w: tw, h: th, rectRadius: 0.12, fill: { color: C.background2 }, line: { type: "none" }, objectName: "Tool card " + t.name });
    s.addText([
      { text: t.server, options: { fontSize: 16, color: C.text2, breakLine: true, paraSpaceAfter: 6 } },
      { text: t.name, options: { fontFace: "Courier New", fontSize: 32, bold: true, color: C.accent1, breakLine: true, paraSpaceAfter: 10 } },
      { text: "“" + t.desc + "”", options: { fontSize: 18, italic: true, color: C.text1, breakLine: true, paraSpaceAfter: 10 } },
      { text: t.inputs, options: { fontSize: 16, color: C.text2 } },
    ], { x: x + 0.3, y: ty + 0.2, w: tw - 0.6, h: th - 0.4, margin: 0, valign: "top", isTextBox: true, objectName: "Tool text " + t.name });
  });
  s.addText("≈", { x: X0 + tw, y: ty, w: mid, h: th, fontFace: "Arial", fontSize: 44, bold: true, color: C.accent1, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "Roughly equal sign" });
  s.addText([
    { text: "Both are right answers", options: { bold: true, color: C.accent1 } },
    { text: "  ·  but each one takes space in the agent's context", options: { color: C.text1 } },
  ], { x: X0, y: 5.3, w: XW, h: 0.5, fontSize: 22, margin: 0, valign: "middle", isTextBox: true, objectName: "Duplicate takeaway" });
  footer(s, "Tool names and descriptions as each server returns them (descriptions cut at …)");
  s.addNotes(
    "Here's a concrete case: moving a file is called move_file on one server and just move on another. Both are " +
    "correct, so a good system should find both. But showing both still uses up the agent's limited context.\n\n" +
    "Transition: To test those guesses, I built a test set from real servers."
  );
}

function box(s, text, x, y, w, h, hero, name, extra = {}) {
  s.addText(text, Object.assign({
    shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.12, x, y, w, h,
    fill: { color: hero ? C.accent1 : C.background2 }, line: { type: "none" },
    fontSize: 20, bold: hero, color: hero ? C.background1 : C.text1, align: "center", valign: "middle", margin: 4,
    objectName: name,
  }, extra));
}
function arrow(s, x, y, w, h, name) {
  s.addShape(pres.shapes.LINE, { x, y, w, h, line: { color: C.text2, width: 2, endArrowType: "triangle" }, objectName: name });
}

// ---------- Slide 4: Setup ----------
pres.addSection({ title: "Setup" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Setup" });
  s.addText("Setup", { placeholder: "title" });

  // Stat cards
  const stats = [
    ["40", "developer requests\n18 are multi-step"],
    ["1,912", "tool–request pairs\ngraded 0–3"],
    ["0.79", "judge agreement (kappa)\nClaude vs Gemini"],
  ];
  const cg = 0.4, cw = (XW - 2 * cg) / 3, cy = 1.6, ch = 1.7;
  stats.forEach(([num, label], i) => {
    const x = X0 + i * (cw + cg);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: cy, w: cw, h: ch, rectRadius: 0.12, fill: { color: C.background2 }, line: { type: "none" }, objectName: "Stat card " + (i + 1) });
    s.addText(num, { x: x + 0.3, y: cy + 0.2, w: cw - 0.6, h: 0.8, fontFace: THEME.headFontFace, fontSize: 44, bold: true, color: C.accent1, margin: 0, valign: "middle", isTextBox: true, objectName: "Stat number " + (i + 1) });
    s.addText(label, { x: x + 0.3, y: cy + 1.0, w: cw - 0.6, h: 0.5, fontSize: 20, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "Stat label " + (i + 1) });
  });

  // Grade scale
  s.addText("Grades", { x: X0, y: 3.55, w: 1.0, h: 0.45, fontSize: 18, bold: true, color: C.text1, margin: 0, valign: "middle", isTextBox: true, objectName: "Grade scale label" });
  const grades = [["3", "does the job", true], ["2", "does part of it", true], ["1", "related, can't do it", false], ["0", "not relevant", false]];
  const gx0 = X0 + 1.0, gg = 0.2, gw = (XW - 1.0 - 3 * gg) / 4;
  grades.forEach(([g, label, useful], i) => {
    s.addText([
      { text: g + "  ", options: { bold: true } },
      { text: label, options: {} },
    ], {
      shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.08, x: gx0 + i * (gw + gg), y: 3.55, w: gw, h: 0.45,
      fill: { color: useful ? C.accent1 : C.accent5 }, line: { type: "none" }, fontSize: 18, color: C.background1,
      align: "center", valign: "middle", margin: 0, objectName: "Grade " + g,
    });
  });

  // Pipeline
  const steps = [["Request", false], ["Query rewriting", true], ["BM25 + Dense", false], ["Hybrid (RRF)", false], ["Reranker", true], ["Top 10", false]];
  const bw = 1.75, bh = 1.0, by = 4.3;
  const gap = (XW - steps.length * bw) / (steps.length - 1);
  steps.forEach(([label, hero], i) => {
    const x = X0 + i * (bw + gap);
    box(s, label, x, by, bw, bh, hero, "Pipeline step " + (i + 1) + ": " + label);
    if (i < steps.length - 1) arrow(s, x + bw + 0.05, by + bh / 2, gap - 0.1, 0, "Pipeline arrow " + (i + 1));
  });
  // Tool expansion feeds the BM25 + Dense step from below
  const ix = X0 + 2 * (bw + gap);
  const ex = ix - 0.35, ew = bw + 0.7, ey = 5.75, eh = 0.75;
  box(s, "Tool expansion", ex, ey, ew, eh, true, "Pipeline: Tool expansion");
  s.addShape(pres.shapes.LINE, { x: ix + bw / 2, y: by + bh + 0.05, w: 0, h: ey - by - bh - 0.1, flipV: true,
    line: { color: C.text2, width: 2, endArrowType: "triangle" }, objectName: "Expansion arrow" });
  // Legend
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: X0 + XW - 4.3, y: 5.98, w: 0.3, h: 0.3, rectRadius: 0.05, fill: { color: C.accent1 }, line: { type: "none" }, objectName: "Legend swatch" });
  s.addText("Added on top of the baselines", { x: X0 + XW - 3.9, y: 5.93, w: 3.9, h: 0.4, fontSize: 16, color: C.text2, margin: 0, valign: "middle", isTextBox: true, objectName: "Legend text" });

  footer(s, "Judges: Claude Opus 5.5 (main) · Gemini 3.8 Flash (second judge) · " + PRESENTER + " (review)");
  s.addNotes(
    "To test this, I collected tools live from 14 real MCP servers and froze the list. I wrote 40 developer requests " +
    "before reading any tool descriptions, so my wording couldn't copy theirs. I ran the requests through each system, " +
    "and Claude graded the tools they found from 0 to 3. Gemini graded them " +
    "again, and the two agreed well. I reviewed the grades and had the uneven ones fixed. Then I compared standard " +
    "search methods with two upgrades that work the way an agent would. The first one, rewriting, breaks a request " +
    "into one search per step.\n\nSee docs/slides/slide4_setup.md for background answers."
  );
}

// ---------- Slide 5: Setup example ----------
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Setup" });
  s.addText("Setup", { placeholder: "title" });
  const pg = 0.4, pw = (XW - pg) / 2;
  const LX = X0, RX = X0 + pw + pg;
  const hy = 1.45, cy = 1.95, ch = 1.3, ay = cy + ch + 0.05, sy = 3.6, sh = 0.85, sg = 0.1;

  // Left: query rewriting (verbatim from data/queries.jsonl q28 and data/rewrites.jsonl q28)
  heading(s, "Query rewriting: one search per step", hy, "Rewriting heading", LX, pw);
  s.addText("“Tag the current commit as v2.1.0 and publish a GitHub release for it with notes from the merged PRs”", {
    shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.12, x: LX, y: cy, w: pw, h: ch,
    fill: { color: C.background2 }, line: { type: "none" }, fontSize: 20, italic: true, color: C.text1,
    align: "left", valign: "middle", margin: [6, 14, 6, 14], objectName: "Request q28",
  });
  arrow(s, LX + pw / 2, ay, 0, sy - ay - 0.05, "Rewriting arrow");
  const rewrites = ["Create Git tag v2.1.0 at current commit", "Fetch merged pull requests from GitHub", "Create a GitHub release for v2.1.0 with release notes"];
  rewrites.forEach((t, i) => {
    const y = sy + i * (sh + sg);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: LX, y, w: pw, h: sh, rectRadius: 0.1, fill: { color: C.background2 }, line: { type: "none" }, objectName: "Step query box " + (i + 1) });
    s.addText(String(i + 1), { x: LX + 0.2, y, w: 0.4, h: sh, fontFace: THEME.headFontFace, fontSize: 24, bold: true, color: C.accent1, margin: 0, valign: "middle", isTextBox: true, objectName: "Step number " + (i + 1) });
    s.addText(t, { x: LX + 0.7, y, w: pw - 0.9, h: sh, fontSize: 20, color: C.text1, margin: 0, valign: "middle", isTextBox: true, objectName: "Step query " + (i + 1) });
  });

  // Right: tool expansion (verbatim from data/expansions.jsonl, io.github.j0hanz/filesystem-mcp::move)
  heading(s, "Tool expansion: example requests per tool", hy, "Expansion heading", RX, pw);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: RX, y: cy, w: pw, h: ch, rectRadius: 0.12, fill: { color: C.background2 }, line: { type: "none" }, objectName: "Tool card move" });
  s.addText([
    { text: "move", options: { fontFace: "Courier New", fontSize: 28, bold: true, color: C.accent1, breakLine: true } },
    { text: "Tool on the j0hanz filesystem server", options: { fontSize: 18, color: C.text2 } },
  ], { x: RX + 0.3, y: cy, w: pw - 0.6, h: ch, margin: 0, valign: "middle", isTextBox: true, objectName: "Tool card text" });
  arrow(s, RX + pw / 2, ay, 0, sy - ay - 0.05, "Expansion arrow");
  const examples = ["Rename src/oldComponent.tsx to src/NewComponent.tsx.", "Move assets/logo.svg to public/images/logo.svg.", "Copy template.json to config.json."];
  examples.forEach((t, i) => {
    const y = sy + i * (sh + sg);
    s.addText("“" + t + "”", {
      shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.1, x: RX, y, w: pw, h: sh,
      fill: { color: C.background2 }, line: { type: "none" }, fontSize: 20, italic: true, color: C.text1,
      align: "left", valign: "middle", margin: [4, 14, 4, 14], objectName: "Example request " + (i + 1),
    });
  });
  s.addText("3 of 5 examples shown", { x: RX, y: sy + 3 * (sh + sg) - 0.05, w: pw, h: 0.35, fontSize: 14, color: C.text2, align: "right", margin: 0, valign: "middle", isTextBox: true, objectName: "Examples caption" });

  footer(s, "Real outputs from Gemini 3.8 Flash");
  s.addNotes(
    "For example, \"tag this commit and publish a release with notes from the merged PRs\" became three searches: " +
    "create the tag, fetch the merged PRs, create the release. Expansion has an LLM write example requests for each " +
    "tool, so tools speak the user's language. Last, a reranker tries to push duplicates down.\n\n" +
    "Transition: So, did the agent-style upgrades help?"
  );
}

const FIG = path.join(__dirname, "..", "..", "results", "figures");

// ---------- Slide 6: Results, what worked ----------
pres.addSection({ title: "Results" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Results: what worked", { placeholder: "title" });
  // Original figure, unedited (1800 x 930 px)
  const iw = 7.8, ih = iw * 930 / 1800, ix = X0 + 0.1, iy = 1.85;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: X0, y: iy - 0.1, w: iw + 0.2, h: ih + 0.2, rectRadius: 0.08, fill: { color: "FFFFFF" }, line: { type: "none" }, objectName: "Figure card" });
  s.addImage({ path: path.join(FIG, "headline_ndcg.png"), x: ix, y: iy, w: iw, h: ih, objectName: "Headline nDCG figure",
    altText: "Bar chart of nDCG@10 by retrieval system: BM25 0.381, Dense 0.495, Hybrid 0.489, plus query rewriting 0.597, plus tool expansion 0.578, plus both 0.664 (+0.175 vs hybrid, p = 0.0001)." });
  // Callout level with the "+ both" bar (bar centre is at 73.2% of the image height)
  const barY = iy + 0.732 * ih;
  const cx = X0 + iw + 0.2 + 0.4, cw = X0 + XW - cx, chh = 2.0;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: cx, y: barY - chh / 2, w: cw, h: chh, rectRadius: 0.12, fill: { color: C.background2 }, line: { type: "none" }, objectName: "Result callout card" });
  s.addText([
    { text: "0.49 → 0.66", options: { fontFace: THEME.headFontFace, fontSize: 30, bold: true, color: C.accent1, breakLine: true, paraSpaceAfter: 6 } },
    { text: "Better on 34 of 40 requests", options: { fontSize: 20, color: C.text1, breakLine: true } },
    { text: "Significant (p = 0.0001)", options: { fontSize: 20, color: C.text1 } },
  ], { x: cx + 0.25, y: barY - chh / 2, w: cw - 0.4, h: chh, margin: 0, valign: "middle", isTextBox: true, objectName: "Result callout text" });
  const ax0 = ix + iw * 1640 / 1800, ax1 = cx - 0.08; // arrow points left, from callout towards the bar's label
  s.addShape(pres.shapes.LINE, { x: ax0, y: barY, w: ax1 - ax0, h: 0, flipH: true,
    line: { color: C.accent1, width: 2, endArrowType: "triangle" }, objectName: "Callout arrow" });
  s.addNotes(
    "Here's the main result. The score is nDCG at 10: from zero to one, higher when the right tools sit near the top " +
    "of the list. Plain hybrid search scores 0.49. With both upgrades, it's 0.66. That gain is significant, and it's " +
    "better on 34 of the 40 requests."
  );
}

// ---------- Slide 7: Results, why it worked ----------
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Results: why it worked", { placeholder: "title" });
  const hy = 1.45, top = 1.95;

  // Left: step-coverage half of the original figure, cropped in PowerPoint (file untouched; 2100 x 900 px)
  const fullH = 3.7, fullW = fullH * 2100 / 900, cropX = fullW * 1040 / 2100, cropW = fullW * 1060 / 2100;
  const lw = cropW + 0.2;
  heading(s, "More steps covered", hy, "Steps heading", X0, lw);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: X0, y: top, w: lw, h: fullH + 0.55, rectRadius: 0.08, fill: { color: "FFFFFF" }, line: { type: "none" }, objectName: "Figure card" });
  s.addImage({ path: path.join(FIG, "single_vs_multistep.png"), x: X0 + 0.1, y: top + 0.1, w: fullW, h: fullH, // full size; sizing crops it
    sizing: { type: "crop", x: cropX, y: 0, w: cropW, h: fullH }, objectName: "Step coverage figure",
    altText: "Bar chart of step coverage@10 for hybrid, hybrid_rw and hybrid_rw_ex. One-step requests: 0.909, 0.909, 1.000. Multi-step requests: 0.593, 0.727, 0.852." });
  // Callout under the "2+ steps" group (group centre at 75.8% of the cropped width)
  // The crop drops the figure's legend (it sits in the other half), so restate it with the figure's own colors.
  const legend = [["0072B2", "hybrid"], ["E69F00", "+ rewriting"], ["D55E00", "+ both"]];
  let lx = X0 + 0.25;
  legend.forEach(([col, name], i) => {
    s.addShape(pres.shapes.RECTANGLE, { x: lx, y: top + fullH + 0.22, w: 0.2, h: 0.2, fill: { color: col }, line: { type: "none" }, objectName: "Legend swatch " + (i + 1) });
    const tw = 0.12 + name.length * 0.085;
    s.addText(name, { x: lx + 0.28, y: top + fullH + 0.15, w: tw, h: 0.34, fontSize: 14, color: C.text1, margin: 0, valign: "middle", isTextBox: true, objectName: "Legend label " + (i + 1) });
    lx += 0.28 + tw + 0.3;
  });
  const cy = top + fullH + 0.62;
  s.addText([
    { text: "59% → 85%", options: { fontSize: 20, bold: true, color: C.accent1 } },
    { text: " of steps found on 2+ step requests", options: { fontSize: 20, color: C.text1 } },
  ], { x: X0, y: cy, w: lw, h: 0.75, margin: 0, valign: "middle", isTextBox: true, objectName: "Steps callout" });

  // Right: q13 example (verbatim from data/queries.jsonl, runs/*.tsv, data/judgments/claude.jsonl)
  const RX = X0 + lw + 0.4, RW = X0 + XW - RX;
  heading(s, "Tools match the user's words", hy, "Wording heading", RX, RW);
  s.addText("“What's inside the config folder of my project, including all its subfolders?”", {
    shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.12, x: RX, y: top, w: RW, h: 1.0,
    fill: { color: C.background2 }, line: { type: "none" }, fontSize: 20, italic: true, color: C.text1,
    align: "left", valign: "middle", margin: [6, 14, 6, 14], objectName: "Request q13",
  });
  const colG = 0.3, colW = (RW - colG) / 2;
  const cols = [
    ["Plain hybrid: top 5", [["compose_config", 0], ["registry_image_config", 0], ["compose_list", 0], ["config_inspect", 0], ["compose_ps", 0]]],
    ["With both upgrades: top 5", [["list_directory", 2], ["directory_tree", 3], ["list", 3], ["find_files", 1], ["create_directory", 0]]],
  ];
  const rowY0 = 3.5, rowH = 0.48, rowG = 0.1;
  cols.forEach(([title, rows], c) => {
    const x = RX + c * (colW + colG);
    s.addText(title, { x, y: 3.05, w: colW, h: 0.4, fontSize: 18, bold: true, color: C.text1, margin: 0, valign: "middle", isTextBox: true, objectName: "Column title " + (c + 1) });
    rows.forEach(([tool, grade], i) => {
      const y = rowY0 + i * (rowH + rowG);
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: colW, h: rowH, rectRadius: 0.08, fill: { color: C.background2 }, line: { type: "none" }, objectName: "Result row " + (c + 1) + "." + (i + 1) });
      s.addText(tool, { x: x + 0.15, y, w: colW - 0.75, h: rowH, fontSize: 18, color: C.text1, margin: 0, valign: "middle", isTextBox: true,
        objectName: "Result " + (c + 1) + "." + (i + 1) + " " + tool });
      s.addText(String(grade), {
        shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.06, x: x + colW - 0.5, y: y + 0.06, w: 0.4, h: rowH - 0.12,
        fill: { color: grade >= 2 ? C.accent1 : C.accent5 }, line: { type: "none" }, fontSize: 16, bold: true, color: C.background1,
        align: "center", valign: "middle", margin: 0, objectName: "Grade " + (c + 1) + "." + (i + 1),
      });
    });
  });
  s.addText("Badge = relevance grade 0–3 · brown = useful (2 or 3)", {
    x: RX, y: rowY0 + 5 * (rowH + rowG) + 0.02, w: RW, h: 0.35, fontSize: 14, color: C.text2, margin: 0, valign: "middle", isTextBox: true, objectName: "Grade legend",
  });
  s.addNotes(
    "Why does it work? First, steps. On multi-step requests, the old system found a tool for 59% of the steps. With both " +
    "upgrades, it's 85%. Second, wording. Take \"What's inside the config folder of my project?\" Plain search returned " +
    "nine Docker tools in its top 10, and none of them helped. With the upgrades, the top three were folder-listing tools.\n\n" +
    "Transition: But one thing didn't go as expected."
  );
}

// ---------- Slide 8: Results, what didn't work ----------
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Results: what didn't work", { placeholder: "title" });
  const hy = 1.45, top = 1.95;

  // Left: original redundancy figure, unedited (1800 x 900 px)
  const lw = 6.0, iw = lw - 0.2, ih = iw * 900 / 1800;
  heading(s, "More duplicates, and they help", hy, "Duplicates heading", X0, lw);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: X0, y: top, w: lw, h: ih + 0.2, rectRadius: 0.08, fill: { color: "FFFFFF" }, line: { type: "none" }, objectName: "Figure card" });
  s.addImage({ path: path.join(FIG, "redundancy.png"), x: X0 + 0.1, y: top + 0.1, w: iw, h: ih, objectName: "Redundancy figure",
    altText: "Bar chart of relevant tools in the top 10 that repeat a job already shown, mean per query: bm25 1.15, dense 1.475, hybrid 1.525, hybrid_rw 1.875, hybrid_ex 1.875, hybrid_rw_ex 2.30, rerank_hybrid 1.45, rerank_hybrid_rw_ex 2.30." });
  const cy = top + ih + 0.35;
  s.addText([
    { text: "1.15 → 1.53 → 2.30", options: { fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: C.accent1, breakLine: true, paraSpaceAfter: 4 } },
    { text: "relevant repeats per top 10", options: { fontSize: 20, color: C.text1, breakLine: true } },
    { text: "BM25 → hybrid → both upgrades", options: { fontSize: 20, color: C.text2 } },
  ], { x: X0, y: cy, w: lw, h: 1.35, margin: 0, valign: "top", isTextBox: true, objectName: "Duplicates callout" });

  // Right: q17 before / after the reranker (verbatim from data/queries.jsonl, runs/*.tsv, data/judgments/claude.jsonl)
  const RX = X0 + lw + 0.4, RW = X0 + XW - RX;
  heading(s, "The reranker pushed a right answer down", hy, "Reranker heading", RX, RW);
  s.addText("“What's different between my feature branch and main?”", {
    shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.12, x: RX, y: top, w: RW, h: 0.95,
    fill: { color: C.background2 }, line: { type: "none" }, fontSize: 20, italic: true, color: C.text1,
    align: "left", valign: "middle", margin: [6, 14, 6, 14], objectName: "Request q17",
  });
  const colG = 0.3, colW = (RW - colG) / 2;
  const cols = [
    ["Hybrid: top 4", [["git_diff", "reference Git", 3, false], ["git_diff", "cyanheads Git", 3, true], ["create_branch", "GitHub", 0, false], ["git_init", "cyanheads Git", 0, false]]],
    ["After reranker: top 4", [["git_diff", "reference Git", 3, false], ["create_branch", "GitHub", 0, false], ["git_rebase", "cyanheads Git", 1, false], ["git_diff", "cyanheads Git", 3, true]]],
  ];
  const rowY0 = 3.5, rowH = 0.62, rowG = 0.1;
  cols.forEach(([title, rows], c) => {
    const x = RX + c * (colW + colG);
    s.addText(title, { x, y: 3.03, w: colW, h: 0.4, fontSize: 18, bold: true, color: C.text1, margin: 0, valign: "middle", isTextBox: true, objectName: "Column title " + (c + 1) });
    rows.forEach(([tool, server, grade, moved], i) => {
      const y = rowY0 + i * (rowH + rowG);
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: colW, h: rowH, rectRadius: 0.08, fill: { color: C.background2 },
        line: moved ? { color: C.accent1, width: 2 } : { type: "none" }, objectName: "Result row " + (c + 1) + "." + (i + 1) });
      s.addText([
        { text: tool, options: { fontSize: 18, color: C.text1, breakLine: true } },
        { text: server, options: { fontSize: 13, color: C.text2 } },
      ], { x: x + 0.15, y, w: colW - 0.75, h: rowH, margin: 0, valign: "middle", isTextBox: true, objectName: "Result " + (c + 1) + "." + (i + 1) + " " + tool });
      s.addText(String(grade), {
        shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.06, x: x + colW - 0.5, y: y + (rowH - 0.36) / 2, w: 0.4, h: 0.36,
        fill: { color: grade >= 2 ? C.accent1 : C.accent5 }, line: { type: "none" }, fontSize: 16, bold: true, color: C.background1,
        align: "center", valign: "middle", margin: 0, objectName: "Grade " + (c + 1) + "." + (i + 1),
      });
    });
  });
  s.addText("Outlined: the same tool, moved from rank 2 to rank 4", {
    x: RX, y: rowY0 + 4 * (rowH + rowG) + 0.02, w: RW, h: 0.35, fontSize: 14, color: C.text2, margin: 0, valign: "middle", isTextBox: true, objectName: "Move legend",
  });
  s.addNotes(
    "Now the surprise. I expected duplicates to be a problem, so I built a reranker that pushes look-alike tools down. It didn't help. The best system actually shows more duplicates, and they're all relevant: the same job, often from different vendors. Here, two Git servers each have a git_diff that does the job. The reranker pushed one below tools that don't help. Similar text often just means another right answer." +
    "\n\nTransition: So, what does this mean, and what's left?"
  );
}

// ---------- Slide 9: Conclusion ----------
pres.addSection({ title: "Conclusion" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Conclusion" });
  s.addText("Conclusion", { placeholder: "title" });
  const hy = 1.55, top = 2.15;
  const lw = 7.4, RX = X0 + lw + 0.4, RW = X0 + XW - RX;

  // Left: what I learned (same numbered-card style as slide 2)
  heading(s, "What I learned", hy, "Learned heading", X0, lw);
  const cards = [
    { h: 1.75, runs: [
      { text: "Agent-style search beats classic search", options: { fontSize: 22, color: C.text1, breakLine: true, paraSpaceAfter: 4 } },
      { text: "0.49 → 0.66", options: { fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: C.accent1 } },
    ] },
    { h: 1.35, runs: [
      { text: "Look-alike tools are often right answers", options: { fontSize: 22, color: C.text1 } },
    ] },
  ];
  let y = top;
  cards.forEach((card, i) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: X0, y, w: lw, h: card.h, rectRadius: 0.12, fill: { color: C.background2 }, line: { type: "none" }, objectName: "Learned card " + (i + 1) });
    s.addText(String(i + 1), { x: X0 + 0.3, y, w: 0.5, h: card.h, fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: C.accent1, margin: 0, valign: "middle", isTextBox: true, objectName: "Learned number " + (i + 1) });
    s.addText(card.runs, { x: X0 + 1.0, y, w: lw - 1.3, h: card.h, margin: 0, valign: "middle", isTextBox: true, objectName: "Learned text " + (i + 1) });
    y += card.h + 0.3;
  });
  const leftBottom = y - 0.3;

  // Right: what's left
  heading(s, "What's left", hy, "Left heading", RX, RW);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: RX, y: top, w: RW, h: leftBottom - top, rectRadius: 0.12, fill: { color: C.background2 }, line: { type: "none" }, objectName: "Whats left card" });
  s.addText([
    { text: "Human check: 50 blind pairs", options: { bullet: { indent: 18 }, fontSize: 20, color: C.text1, breakLine: true, paraSpaceAfter: 14 } },
    { text: "Next: a reranker that knows each tool's job", options: { bullet: { indent: 18 }, fontSize: 20, color: C.text1 } },
  ], { x: RX + 0.3, y: top, w: RW - 0.6, h: leftBottom - top, margin: 0, valign: "middle", isTextBox: true, objectName: "Whats left list" });

  footer(s, "Limits: LLM judges for relevance · 40 requests · one Docker server holds 154 of 388 tools");
  s.addNotes(
    "So, back to my question. Classic retrieval struggles because an agent's search is different: requests have steps, " +
    "and tools don't use the user's words. Letting the agent rewrite the request, and giving each tool example requests, " +
    "fixed much of that. Removing duplicates by text didn't. It needs to know what job each tool does. Two AI judges " +
    "agreed well, but I still need my own check on 50 blind pairs before the report. Next, I'd build a reranker that " +
    "knows each tool's job. Thank you."
  );
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("Wrote " + OUT);
})();
