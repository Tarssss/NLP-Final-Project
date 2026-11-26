"""Build the 5-minute Mid-Test presentation (7 slides) — v1.7.1."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent

# ---- palette ----
BG_DARK = RGBColor(0x0E, 0x14, 0x20)
BG_LIGHT = RGBColor(0xFF, 0xFF, 0xFF)
PRIMARY = RGBColor(0x1D, 0x5B, 0x8C)
PRIMARY_DK = RGBColor(0x14, 0x40, 0x6B)
TINT = RGBColor(0xEA, 0xF1, 0xF7)
ACCENT = RGBColor(0xE8, 0xA3, 0x3D)
BAD = RGBColor(0xB4, 0x48, 0x3C)
OK = RGBColor(0x2E, 0x7D, 0x46)
TEXT = RGBColor(0x16, 0x20, 0x2E)
MUTED = RGBColor(0x5E, 0x68, 0x75)
LIGHT = RGBColor(0xF2, 0xF6, 0xFB)
LINE = RGBColor(0xD5, 0xDE, 0xE8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "Arial"
W, H = 13.333, 7.5
M = 0.5

NOTES = {
    1: "5-minute format: straight to method. 10 seconds on the promise: the system plans, builds, tests, fixes, and signs off its own work.",
    2: "Method part 1 (architecture): walk the diagram left to right. Emphasize: nothing shared implicitly; two-phase SHA-256 revisions; independent evaluator. ~60 seconds.",
    3: "Method part 2 (skills/tools/sandbox): 14 SOPs as domain-general invariants; ~20 tools with hard boundaries; docker sandbox facts. ~60 seconds.",
    4: "Mid-test results (1 minute): the curve is the headline — 1/6 to 17/18 with the sandbox dip. Then the mechanical anchors: 9/9 hashes, 7/7 e2e, 100.0% sums, 201/409 mutex. Explicitly say why no LLM score.",
    5: "In-class outputs (1 minute): three real outputs produced end-to-end by the agent team — booking UI, usage dashboard, semiconductor deck with evidence gates. One mechanical fact each.",
    6: "Reflection (1 minute): worked — mechanical beats prose, invariants carried to untouched tasks, honesty held. Did not — process prosperity, cross-task contamination, planner variance + environment walls. Learned — evaluation independent of generation; fix classes; budget the tail.",
    7: "Close: slow down on 'fails loudly, diagnosably, and honestly.' Then Q&A.",
}


def add_slide(prs: Presentation, dark: bool = False):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = BG_DARK if dark else BG_LIGHT
    return slide


def txbox(slide, x, y, w, h, text, size, color=TEXT, bold=False, align=PP_ALIGN.LEFT,
          anchor=MSO_ANCHOR.TOP, spacing=None, wrap=True):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = wrap
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    first = True
    for line in text.split("\n"):
        para = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        para.alignment = align
        if spacing:
            para.line_spacing = spacing
        run = para.add_run()
        run.text = line
        run.font.name = FONT
        run.font.size = Pt(size)
        run.font.color.rgb = color
        run.font.bold = bold
    return box


def kicker(slide, text, x=M, y=0.36, color=ACCENT):
    return txbox(slide, x, y, 6.5, 0.3, text, 12, color=color, bold=True)


def title(slide, text, x=M, y=0.78, color=TEXT, size=30):
    return txbox(slide, x, y, W - 2 * M, 0.75, text, size, color=color, bold=True)


def hairline(slide, x, y, w):
    slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Pt(1.2))
    sh = slide.shapes[-1]
    sh.fill.solid()
    sh.fill.fore_color.rgb = LINE
    sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def card(slide, x, y, w, h, fill=TINT):
    slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh = slide.shapes[-1]
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.fill.background()
    sh.shadow.inherit = False
    sh.adjustments[0] = 0.06
    return sh


def arrow(slide, x, y, w, color=MUTED):
    slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(0.22))
    sh = slide.shapes[-1]
    sh.fill.solid()
    sh.fill.fore_color.rgb = color
    sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def notes(slide, idx):
    slide.notes_slide.notes_text_frame.text = NOTES[idx]


prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)

# ---------- S1 封面（深色，保留用户措辞） ----------
s = add_slide(prs, dark=True)
kicker(s, "N L P   G R O U P   P R O J E C T", y=0.9)
txbox(s, M, 1.5, W - 2 * M, 1.9,
      "Multi-Agent\nCollaboration System", 52, color=WHITE, bold=True, spacing=0.98)
txbox(s, M, 3.55, W - 2 * M, 0.6,
      "Plan  →  Build  →  Test  →  Fix  →  Sign off — its own work", 21, color=ACCENT, bold=True)
labels = ["PLAN", "BUILD", "TEST", "FIX", "SIGN OFF"]
bw, gap, y0 = 2.05, 0.42, 4.55
x = M
for i, lab in enumerate(labels):
    shp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y0), Inches(bw), Inches(0.62))
    shp.fill.solid()
    shp.fill.fore_color.rgb = ACCENT if i == 4 else RGBColor(0x24, 0x33, 0x50)
    shp.line.color.rgb = RGBColor(0x4A, 0x5A, 0x74)
    shp.line.width = Pt(1)
    shp.shadow.inherit = False
    shp.adjustments[0] = 0.18
    tf = shp.text_frame
    tf.margin_left = tf.margin_right = 0
    para = tf.paragraphs[0]
    para.alignment = PP_ALIGN.CENTER
    r = para.add_run()
    r.text = lab
    r.font.name = FONT
    r.font.size = Pt(13)
    r.font.bold = True
    r.font.color.rgb = BG_DARK if i == 4 else LIGHT
    x += bw
    if i < len(labels) - 1:
        arrow(s, x + 0.06, y0 + 0.2, gap - 0.12, color=RGBColor(0x5A, 0x6A, 0x84))
        x += gap
txbox(s, M, 6.7, W - 2 * M, 0.4,
      "v1.7.1  ·  HKGAI t2_hkgai-v3  ·  Docker sandbox  ·  2026-11-22", 12, color=MUTED)
notes(prs.slides[-1], 1)

# ---------- S2 Method 架构 ----------
s = add_slide(prs)
kicker(s, "METHOD · 2 MIN", color=PRIMARY)
title(s, "Architecture")
boxes = [
    (M, "Goal", TINT, TEXT),
    (2.05, "Planner\nDAG of subtasks", PRIMARY, WHITE),
    (4.35, "Manager\nMessage Bus", PRIMARY, WHITE),
    (6.65, "Workers\nDev · QA · Release …", PRIMARY_DK, WHITE),
    (9.15, "Artifacts\n+ Sign-off", TINT, TEXT),
]
y0 = 1.55
x = M
for i, (bx, label, fill, fg) in enumerate(boxes):
    shp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y0), Inches(2.1), Inches(1.05))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.fill.background()
    shp.shadow.inherit = False
    shp.adjustments[0] = 0.10
    tf = shp.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.08)
    for j, ln in enumerate(label.split("\n")):
        para = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
        para.alignment = PP_ALIGN.CENTER
        r = para.add_run()
        r.text = ln
        r.font.name = FONT
        r.font.size = Pt(13 if j == 0 else 11)
        r.font.bold = (j == 0)
        r.font.color.rgb = fg
    if i < len(boxes) - 1:
        arrow(s, x + 2.12, y0 + 0.42, 0.2)
    x += 2.3
shp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(4.35), Inches(3.05), Inches(2.1), Inches(0.8))
shp.fill.solid()
shp.fill.fore_color.rgb = WHITE
shp.line.color.rgb = PRIMARY
shp.line.width = Pt(1.5)
shp.shadow.inherit = False
tf = shp.text_frame
tf.margin_left = tf.margin_right = 0
para = tf.paragraphs[0]
para.alignment = PP_ALIGN.CENTER
r = para.add_run()
r.text = "Evaluator\nmechanical acceptance"
r.font.name = FONT
r.font.size = Pt(11)
r.font.color.rgb = PRIMARY
fb = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.38), Inches(2.62), Pt(1.5), Inches(0.43))
fb.fill.solid()
fb.fill.fore_color.rgb = MUTED
fb.line.fill.background()
fb.shadow.inherit = False
txbox(s, 5.55, 2.62, 3.2, 0.3, "retry loop · bounded backoff", 11, color=MUTED)
rows = [
    ("Isolated workspaces", "nothing shared implicitly — scoped reads, owner-applied revisions"),
    ("Two-phase revisions", "reviewer proposes · owner applies · SHA-256 gated, versioned"),
    ("Independent evaluator", "mechanical acceptance — never trusts agent self-claims"),
]
y = 4.55
for head, sub in rows:
    txbox(s, M, y, 3.4, 0.4, head, 17, color=PRIMARY, bold=True)
    txbox(s, 4.0, y + 0.02, W - 4.0 - M, 0.5, sub, 15, color=TEXT)
    hairline(s, M, y + 0.52, W - 2 * M)
    y += 0.72
notes(prs.slides[-1], 2)

# ---------- S3 Method 技能/工具/沙箱 ----------
s = add_slide(prs)
kicker(s, "METHOD · 2 MIN", color=PRIMARY)
title(s, "Skills, tools, sandbox")
cols = [
    ("14", "role skills", "SOPs injected by role — written as domain-general\ninvariants, incidents cited only as rationale"),
    ("~20", "tools, hard boundaries", "grants-scoped reads · two-phase revisions ·\nsign-off checklists · real-Chromium render checks"),
    ("docker", "sandbox by default", "no network · non-root · read-only FS ·\nmemory / CPU / process caps"),
]
x = M
for num, head, sub in cols:
    card(s, x, 1.72, 3.94, 4.5)
    txbox(s, x + 0.3, 2.0, 3.3, 1.0, num, 54, color=PRIMARY, bold=True)
    txbox(s, x + 0.3, 3.15, 3.3, 0.4, head, 17, color=TEXT, bold=True)
    txbox(s, x + 0.3, 3.65, 3.34, 1.6, sub.replace("\n", " "), 14, color=MUTED)
    x += 4.17
txbox(s, M, 6.35, W - 2 * M, 0.5,
      "Skills are written as domain-general invariants — incidents cited only as rationale, so improvements generalize beyond this benchmark.",
      14, color=MUTED)
notes(prs.slides[-1], 3)

# ---------- S4 Mid-test 结果 ----------
s = add_slide(prs)
kicker(s, "MID-TEST RESULTS · 1 MIN", color=PRIMARY)
title(s, "The completion curve")
chart_data = CategoryChartData()
chart_data.categories = ["First run", "After fixes", "Parallel ×3", "Serial ×3", "Sandbox dip", "Root cause fixed"]
chart_data.add_series("Tasks completed", (17, 83, 89, 94, 67, 100))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(M), Inches(1.72),
                        Inches(8.2), Inches(4.68), chart_data)
chart = gf.chart
chart.has_legend = False
plot = chart.plots[0]
plot.gap_width = 60
series = plot.series[0]
series.format.fill.solid()
series.format.fill.fore_color.rgb = PRIMARY
pts = list(series.points)
colors = [PRIMARY, PRIMARY, PRIMARY, PRIMARY, BAD, ACCENT]
for i, pt in enumerate(pts):
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = colors[i]
plot.has_data_labels = True
dl = plot.data_labels
dl.number_format = '0"%"'
dl.number_format_is_linked = False
dl.position = XL_LABEL_POSITION.OUTSIDE_END
dl.font.size = Pt(12)
dl.font.bold = True
dl.font.color.rgb = TEXT
va = chart.value_axis
va.maximum_scale = 110
va.minimum_scale = 0
va.has_major_gridlines = True
va.major_gridlines.format.line.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)
va.major_gridlines.format.line.width = Pt(0.5)
va.tick_labels.font.size = Pt(11)
va.tick_labels.font.color.rgb = MUTED
ca = chart.category_axis
ca.tick_labels.font.size = Pt(12)
ca.tick_labels.font.color.rgb = TEXT
card(s, 8.95, 1.72, 3.9, 4.68)
txbox(s, 9.2, 2.0, 3.4, 0.4, "Why no LLM score?", 17, color=PRIMARY, bold=True)
txbox(s, 9.2, 2.5, 3.45, 2.6,
      "No course-given rubric.\nInternal scores varied across versions.\nJudgments are not measurements.\n\nWe report what is objective: completion + mechanical checks.",
      14, color=TEXT, spacing=1.15)
txbox(s, M, 6.6, W - 2 * M, 0.5,
      "A task is completed only when every subtask finished and every mechanical acceptance check passed — file existence, hash matching, unit tests.",
      14, color=MUTED)
notes(prs.slides[-1], 4)

# ---------- S5 课堂实测产出 ----------
s = add_slide(prs)
kicker(s, "IN-CLASS TEST · 1 MIN", color=PRIMARY)
title(s, "The outputs — produced end-to-end by the agent team")
shots = [
    ("booking", "Booking system\nlive UI · conflict & success states"),
    ("dash_top", "Usage dashboard\nKPI cards + charts (QA-rendered)"),
    ("deck", "Semiconductor deck\nevidence gates, conditional sign-off"),
]
x = M
for name, cap in shots:
    src = f"/tmp/outputs/{name}.png"
    im = Image.open(src).convert("RGB")
    tw = 3.94
    th = 2.45
    target_ratio = tw / th
    w, h = im.size
    # cover 裁剪：图比框"宽"裁宽度，"窄/高"裁高度，居中取内容（不产生黑边）
    if w / h > target_ratio:
        new_w = int(round(h * target_ratio))
        left = (w - new_w) // 2
        im = im.crop((left, 0, left + new_w, h))
    else:
        new_h = int(round(w / target_ratio))
        top = (h - new_h) // 2
        im = im.crop((0, top, w, top + new_h))
    im.save(f"/tmp/outputs/{name}_slide.png")
    s.shapes.add_picture(f"/tmp/outputs/{name}_slide.png", Inches(x), Inches(1.72),
                         width=Inches(tw), height=Inches(th))
    txbox(s, x, 4.25, tw, 0.75, cap, 13, color=TEXT, spacing=1.05)
    x += 4.17
anchors = [
    ("9/9", "package files hash-match"),
    ("100.0%", "allocation sum (was 105%)"),
    ("201/409", "booking mutex holds"),
]
x = M
for num, lab in anchors:
    txbox(s, x, 5.1, 3.94, 0.5, num, 26, color=PRIMARY, bold=True)
    txbox(s, x, 5.62, 3.94, 0.4, lab, 13, color=MUTED)
    x += 4.17
txbox(s, M, 6.7, W - 2 * M, 0.5,
      "All outputs generated end-to-end by the agent team; every screenshot is a real render captured during verification.",
      14, color=MUTED)
notes(prs.slides[-1], 5)

# ---------- S6 Reflection ----------
s = add_slide(prs)
kicker(s, "REFLECTION · 1 MIN", color=PRIMARY)
title(s, "What worked, what did not, what we learned")
col_w = 6.17
txbox(s, M, 1.6, col_w, 0.4, "What worked", 19, color=OK, bold=True)
worked = [
    "Mechanical enforcement beats prose — diagnostics ended the 3 blind retries",
    "Invariants, not patches — gains carried to untouched tasks",
    "Honest under pressure — conditional sign-offs, unverified tags",
]
yy = 2.1
for it in worked:
    txbox(s, M, yy, col_w, 0.75, "·  " + it, 15, color=TEXT, spacing=1.1, wrap=True)
    yy += 0.85
x2 = 6.47 + M
txbox(s, x2, 1.6, col_w, 0.4, "What did not", 19, color=BAD, bold=True)
failed = [
    "“Process prosperity” — checklists converged, deliverable didn't",
    "Cross-task contamination — sign-off signed the previous proposal",
    "Planner variance + environment walls — 1-task plans, 429s, paywalls",
]
yy = 2.1
for it in failed:
    txbox(s, x2, yy, col_w, 0.75, "·  " + it, 15, color=TEXT, spacing=1.1, wrap=True)
    yy += 0.85
band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(M), Inches(5.3), Inches(W - 2 * M), Inches(1.5))
band.fill.solid()
band.fill.fore_color.rgb = TINT
band.line.fill.background()
band.shadow.inherit = False
txbox(s, M + 0.25, 5.45, W - 2 * M - 0.5, 0.35, "What we learned", 16, color=PRIMARY, bold=True)
txbox(s, M + 0.25, 5.85, W - 2 * M - 0.5, 0.85,
      "Evaluation must be independent of generation   ·   fix classes, not instances   ·   budget the tail of every plan",
      15, color=TEXT, spacing=1.15)
notes(prs.slides[-1], 6)

# ---------- S7 收尾（深色） ----------
s = add_slide(prs, dark=True)
kicker(s, "M I D - T E S T   ·   C L O S E", y=1.0)
txbox(s, M, 1.7, W - 2 * M, 1.8,
      "It fails loudly,\ndiagnosably, and honestly.", 46, color=WHITE, bold=True, spacing=1.0)
stats = [("17 / 18", "tasks completed\n— serial batch + fix-verification runs"),
         ("9/9", "package files\nhash-checked"),
         ("0", "silent approvals\n— gates held")]
x = M
for num, lab in stats:
    txbox(s, x, 4.35, 4.0, 1.0, num, 40, color=ACCENT, bold=True)
    txbox(s, x, 5.4, 4.0, 0.8, lab, 14, color=LIGHT)
    x += 4.2
txbox(s, M, 6.6, W - 2 * M, 0.5, "Thank you — questions?", 20, color=WHITE, bold=True)
notes(prs.slides[-1], 7)

out = ROOT / "docs" / "nlp_project_5min.pptx"
prs.save(str(out))
print(f"saved: {out} · slides: {len(prs.slides._sldIdLst)}")
