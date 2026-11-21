"""Render the editable Markdown report with markdown-it and ReportLab.

Windows defaults to Microsoft YaHei. Else set REPORT_FONT and REPORT_BOLD_FONT
to CJK-capable TrueType fonts. The supplied PDF has already been visually checked.
"""
from __future__ import annotations

import os
import textwrap
from html import escape
from pathlib import Path

from markdown_it import MarkdownIt
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Preformatted


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    regular = Path(os.getenv("REPORT_FONT", "C:/Windows/Fonts/msyh.ttc"))
    bold = Path(os.getenv("REPORT_BOLD_FONT", "C:/Windows/Fonts/msyhbd.ttc"))
    if not regular.exists() or not bold.exists():
        raise SystemExit("Set REPORT_FONT and REPORT_BOLD_FONT to CJK-capable TrueType fonts")
    pdfmetrics.registerFont(TTFont("Body", str(regular), subfontIndex=0))
    pdfmetrics.registerFont(TTFont("BodyBold", str(bold), subfontIndex=0))
    pdfmetrics.registerFontFamily("Body", normal="Body", bold="BodyBold", italic="Body", boldItalic="BodyBold")
    styles = {
        "body": ParagraphStyle("body", fontName="Body", fontSize=10.8, leading=18.5, spaceAfter=10,
                               wordWrap="CJK", textColor=colors.HexColor("#243447")),
        "h1": ParagraphStyle("h1", fontName="BodyBold", fontSize=20, leading=29, spaceAfter=13,
                             textColor=colors.HexColor("#173C58"), wordWrap="CJK"),
        "h2": ParagraphStyle("h2", fontName="BodyBold", fontSize=15, leading=22, spaceBefore=9, spaceAfter=10,
                             textColor=colors.HexColor("#173C58"), keepWithNext=True, wordWrap="CJK"),
        "h3": ParagraphStyle("h3", fontName="BodyBold", fontSize=11, leading=17, spaceBefore=7, spaceAfter=6,
                             textColor=colors.HexColor("#196B79"), keepWithNext=True, wordWrap="CJK"),
        "code": ParagraphStyle("code", fontName="Courier", fontSize=8, leading=10.5,
                               backColor=colors.HexColor("#EFF4F6"), borderPadding=8, spaceAfter=12),
        "cell": ParagraphStyle("cell", fontName="Body", fontSize=9.1, leading=14.5, wordWrap="CJK"),
    }

    def inline(token):
        out = []
        for child in token.children or []:
            if child.type == "text":
                out.append(escape(child.content))
            elif child.type in {"softbreak", "hardbreak"}:
                out.append("<br/>" if child.type == "hardbreak" else " ")
            elif child.type == "code_inline":
                out.append('<font color="#196B79">' + escape(child.content) + "</font>")
            elif child.type == "strong_open": out.append("<b>")
            elif child.type == "strong_close": out.append("</b>")
            elif child.type == "em_open": out.append("<i>")
            elif child.type == "em_close": out.append("</i>")
            elif child.type == "link_open": out.append('<link href="' + escape(child.attrGet("href") or "", quote=True) + '">')
            elif child.type == "link_close": out.append("</link>")
        return "".join(out)

    tokens = MarkdownIt("commonmark", {"html": True}).enable("table").parse(
        (ROOT / "report/Project_Report_zh.md").read_text(encoding="utf-8"))
    story, index = [], 0
    in_list = False
    while index < len(tokens):
        token = tokens[index]
        if token.type in {"heading_open", "paragraph_open"}:
            style = styles.get(token.tag, styles["body"])
            if index + 1 < len(tokens) and tokens[index + 1].type == "inline":
                text = inline(tokens[index + 1])
                if in_list and token.type == "paragraph_open": text = "• " + text
                story.append(Paragraph(text, style))
                index += 2
        elif token.type == "fence":
            code = "\n".join(textwrap.fill(line, width=88, replace_whitespace=False, drop_whitespace=False)
                              if len(line) > 88 else line for line in token.content.rstrip().splitlines())
            story.append(Preformatted(code, styles["code"]))
        elif token.type == "html_block" and "pagebreak" in token.content:
            story.append(PageBreak())
        elif token.type == "table_open":
            rows, row = [], []
            while index < len(tokens) and tokens[index].type != "table_close":
                current = tokens[index]
                if current.type == "tr_open": row = []
                elif current.type == "inline": row.append(Paragraph(inline(current), styles["cell"]))
                elif current.type == "tr_close": rows.append(row)
                index += 1
            table = Table(rows, colWidths=[110, 232, 145], repeatRows=1, hAlign="LEFT")
            table.setStyle(TableStyle([
                ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#DFECF0")),
                ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F5F8FA")]),
                ("VALIGN", (0,0), (-1,-1), "TOP"), ("LINEBELOW", (0,0), (-1,0), .6, colors.HexColor("#87A7B7")),
                ("LEFTPADDING", (0,0), (-1,-1), 7), ("RIGHTPADDING", (0,0), (-1,-1), 7),
                ("TOPPADDING", (0,0), (-1,-1), 7), ("BOTTOMPADDING", (0,0), (-1,-1), 7),
            ]))
            story.extend([table, Spacer(1, 10)])
        elif token.type in {"bullet_list_open", "ordered_list_open"}: in_list = True
        elif token.type in {"bullet_list_close", "ordered_list_close"}: in_list = False
        index += 1

    def decorate(canvas, doc):
        width, height = A4
        canvas.setStrokeColor(colors.HexColor("#D5E2E8"))
        canvas.line(54, height - 40, width - 54, height - 40)
        canvas.setFont("Body", 8)
        canvas.setFillColor(colors.HexColor("#5B7180"))
        canvas.drawString(54, height - 31, "NLP FINAL PROJECT / 实现与验证")
        canvas.drawString(54, 30, "v1.4  |  2026-11-19  |  Mid_Test 协作系统实验")
        canvas.drawRightString(width - 54, 30, str(doc.page))

    target = ROOT / "output/pdf/Project_Report_zh.pdf"
    target.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(target), pagesize=A4, leftMargin=54, rightMargin=54,
                            topMargin=54, bottomMargin=48, title="多智能体协作系统的六项任务与验证",
                            author="", subject="NLP Final Project implementation and validation")
    doc.build(story, onFirstPage=decorate, onLaterPages=decorate)
    print(target)


if __name__ == "__main__":
    main()
