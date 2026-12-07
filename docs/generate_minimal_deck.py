"""Generate a concise, editable PowerPoint companion to the project report."""

from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "generated" / "OSINT_Copilot_Minimal_Presentation.pptx"
INFO = json.loads((ROOT / "docs" / "project_info.json").read_text(encoding="utf-8"))

BG = RGBColor(249, 248, 245)
NAVY = RGBColor(22, 37, 55)
SLATE = RGBColor(80, 94, 108)
BLUE = RGBColor(47, 91, 132)
PALE = RGBColor(226, 232, 236)
WHITE = RGBColor(255, 255, 255)
FONT = "Liberation Serif"


def rect(slide, x, y, w, h, fill=None, line=None, radius=False):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill or BG
    shape.line.fill.background() if line is None else None
    if line is not None:
        shape.line.color.rgb = line
        shape.line.width = Pt(0.7)
    return shape


def text(slide, content, x, y, w, h, size=20, color=NAVY, bold=False,
         align=PP_ALIGN.LEFT, margin=0, valign=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = Inches(margin)
    frame.margin_top = frame.margin_bottom = Inches(margin)
    frame.vertical_anchor = valign
    para = frame.paragraphs[0]
    para.alignment = align
    para.space_before = Pt(0)
    para.space_after = Pt(0)
    run = para.add_run()
    run.text = content
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return box


def slide_base(prs, number, heading=None, kicker="PROJECT REPORT"):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = BG
    text(slide, kicker, 0.77, 0.31, 4.5, 0.22, 10, SLATE, True)
    rect(slide, 0.77, 0.72, 11.78, 0.012, PALE)
    if heading:
        text(slide, heading, 0.77, 0.96, 11.75, 0.56, 29, NAVY, True)
    rect(slide, 0.77, 7.06, 11.78, 0.012, PALE)
    text(slide, "Vulkans  ·  PE-B13-29", 0.77, 7.16, 4, 0.17, 9, SLATE)
    text(slide, f"{number:02d}", 12.05, 7.16, 0.5, 0.17, 9, SLATE, align=PP_ALIGN.RIGHT)
    return slide


def add_card(slide, x, y, w, h, number, title, body):
    rect(slide, x, y, w, h, WHITE, PALE, radius=True)
    text(slide, number, x + 0.22, y + 0.18, 0.45, 0.35, 15, BLUE, True)
    text(slide, title, x + 0.22, y + 0.64, w - 0.44, 0.45, 19, NAVY, True)
    text(slide, body, x + 0.22, y + 1.17, w - 0.44, h - 1.34, 15.5, SLATE)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.33)
    prs.slide_height = Inches(7.5)

    # 1 — Academic title slide, with no separate agenda or index.
    slide = slide_base(prs, 1, kicker="SCSE4041 MINI PROJECT  /  DECEMBER 2026")
    rect(slide, 0.77, 1.5, 0.09, 3.9, BLUE)
    text(slide, "OSINT Copilot", 1.12, 1.6, 11.25, 0.82, 40, NAVY, True)
    text(slide, "AI-Powered Threat Intelligence Researcher", 1.12, 2.5, 10.9, 1.1, 27, NAVY)
    text(slide, "A concise, evidence-grounded defensive OSINT prototype", 1.12, 4.05, 10.4, 0.55, 20, SLATE)
    text(slide, "Vulkans  ·  Team PE-B13-29", 1.12, 5.58, 6.7, 0.35, 17, BLUE, True)
    text(slide, "Bhavyam · Navneet · Vansh · Anirudh Singh · Om Sharma", 1.12, 6.02, 11, 0.34, 16, SLATE)

    # 2 — Purpose and boundaries.
    slide = slide_base(prs, 2, "Problem and scope")
    text(slide, "Public records are useful; unsupported conclusions are costly.", 0.78, 1.77, 11.7, 0.55, 23, NAVY, True)
    rect(slide, 0.78, 2.58, 5.64, 2.64, WHITE, PALE, radius=True)
    text(slide, "INPUT", 1.08, 2.86, 2.2, 0.3, 13, BLUE, True)
    text(slide, "A domain or public IPv4/IPv6 address", 1.08, 3.37, 4.95, 1.18, 22, NAVY)
    rect(slide, 6.75, 2.58, 5.78, 2.64, WHITE, PALE, radius=True)
    text(slide, "OUTPUT", 7.05, 2.86, 2.2, 0.3, 13, BLUE, True)
    text(slide, "A short report with findings tied to exact evidence IDs", 7.05, 3.37, 5.02, 1.25, 22, NAVY)
    text(slide, "Scope: passive public data. No port scanning, exploitation, ownership claim or proof of compromise.",
         0.78, 5.62, 11.65, 0.76, 18, SLATE)

    # 3 — Flow in four clear steps.
    slide = slide_base(prs, 3, "How the prototype works")
    add_card(slide, 0.78, 1.85, 2.78, 3.45, "01", "Validate", "Normalize input and block unsafe non-public IP ranges.")
    add_card(slide, 3.77, 1.85, 2.78, 3.45, "02", "Collect", "Query public DNS and RDAP; add certificate history for domains.")
    add_card(slide, 6.76, 1.85, 2.78, 3.45, "03", "Ground", "Assign source, time, status and evidence ID; apply limited rules.")
    add_card(slide, 9.75, 1.85, 2.78, 3.45, "04", "Report", "Verify AI findings or use the deterministic fallback.")
    text(slide, "Streamlit presents the evidence ledger and exports JSON or Markdown.", 0.78, 5.71, 11.7, 0.45, 19, SLATE)

    # 4 — Final prompt design.
    slide = slide_base(prs, 4, "Final prompt workflow")
    rect(slide, 0.78, 1.84, 5.63, 3.67, WHITE, PALE, radius=True)
    text(slide, "P1  /  Evidence analyzer", 1.11, 2.18, 4.9, 0.47, 22, NAVY, True)
    text(slide, "Creates cautious candidate findings from collected evidence and deterministic rules.",
         1.11, 2.91, 4.83, 1.35, 20, SLATE)
    text(slide, "Output: findings + coverage note", 1.11, 4.75, 4.87, 0.35, 16, BLUE)
    rect(slide, 6.9, 1.84, 5.63, 3.67, WHITE, PALE, radius=True)
    text(slide, "P2  /  Report verifier", 7.23, 2.18, 4.9, 0.47, 22, NAVY, True)
    text(slide, "Checks each claim against the authoritative evidence and composes the final report.",
         7.23, 2.91, 4.83, 1.35, 20, SLATE)
    text(slide, "Output: cited report + limitations", 7.23, 4.75, 4.87, 0.35, 16, BLUE)
    text(slide, "Both use strict JSON schemas; Python rejects findings without valid evidence IDs.",
         0.78, 5.92, 11.7, 0.5, 18, SLATE)

    # 5 — Results and limits, with clearly qualified claims.
    slide = slide_base(prs, 5, "Evaluation and limits")
    text(slide, "21 / 21", 0.84, 1.87, 3.1, 0.75, 38, NAVY, True)
    text(slide, "automated tests passed", 0.84, 2.64, 3.3, 0.5, 17, SLATE)
    text(slide, "15 / 15", 4.73, 1.87, 3.1, 0.75, 38, NAVY, True)
    text(slide, "recorded input cases passed", 4.73, 2.64, 3.45, 0.5, 17, SLATE)
    text(slide, "10", 9.0, 1.87, 2.65, 0.75, 38, NAVY, True)
    text(slide, "example.com evidence records", 9.0, 2.64, 3.1, 0.7, 17, SLATE)
    rect(slide, 0.78, 3.6, 11.75, 0.017, PALE)
    text(slide, "What these results show", 0.84, 3.91, 4.4, 0.39, 19, NAVY, True)
    text(slide, "Safe input handling, reproducible reporting and one cited informational finding in the saved demo.",
         0.84, 4.45, 11.45, 0.78, 18, SLATE)
    text(slide, "Still to evaluate", 0.84, 5.44, 4.4, 0.39, 19, NAVY, True)
    text(slide, "Live model accuracy, latency and cost; public sources can also be stale or rate-limited.",
         0.84, 5.95, 11.45, 0.62, 18, SLATE)

    # 6 — A brief prompt-sheet pointer, matching the final report section.
    slide = slide_base(prs, 6, "Final prompt sheet")
    text(slide, "Two prompts. One citation rule.", 0.78, 1.8, 11.7, 0.55, 26, NAVY, True)
    text(slide, "P1 — Evidence analyzer", 0.84, 2.68, 5.3, 0.42, 21, BLUE, True)
    text(slide, "Use supplied evidence only. Separate observation from interpretation. State uncertainty.",
         0.84, 3.25, 5.38, 1.25, 19, SLATE)
    text(slide, "P2 — Report verifier", 6.7, 2.68, 5.3, 0.42, 21, BLUE, True)
    text(slide, "Remove or rewrite claims that cannot be traced to an exact evidence ID.",
         6.7, 3.25, 5.38, 1.25, 19, SLATE)
    rect(slide, 0.78, 5.1, 11.75, 0.017, PALE)
    text(slide, "Full system and user prompt text, variables, settings and sample outputs are in the companion PDF.",
         0.84, 5.48, 11.42, 0.86, 18, NAVY)

    # 7 — Contribution list from project_info.json, no table.
    slide = slide_base(prs, 7, "Team contributions")
    for index, member in enumerate(INFO["members"]):
        y = 1.73 + index * 0.98
        rect(slide, 0.78, y, 11.75, 0.85, WHITE, PALE, radius=True)
        text(slide, member["name"], 1.02, y + 0.13, 2.15, 0.27, 18, NAVY, True)
        text(slide, member["enrollment"], 1.02, y + 0.48, 2.15, 0.2, 10, SLATE)
        text(slide, member["tasks"], 3.28, y + 0.18, 7.72, 0.47, 16, SLATE)
        text(slide, f"{member['contribution']}%", 11.35, y + 0.22, 0.85, 0.3, 19, BLUE, True,
             align=PP_ALIGN.RIGHT)
    text(slide, "Total contribution: 100%", 9.85, 6.78, 2.62, 0.2, 12, NAVY, True,
         align=PP_ALIGN.RIGHT)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUTPUT)
    return OUTPUT


if __name__ == "__main__":
    print(build())
