"""Build the concise, paper-style project report from repository evidence."""

from __future__ import annotations

import csv
import json
from collections import Counter
from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "generated" / "OSINT_Copilot_Minimal_Project_Report.pdf"
INFO = json.loads((ROOT / "docs" / "project_info.json").read_text(encoding="utf-8"))
TESTS = list(csv.DictReader((ROOT / "test-data" / "test_table.csv").open(encoding="utf-8")))

INK = colors.HexColor("#17212d")
MUTED = colors.HexColor("#53616f")
RULE = colors.HexColor("#c8ced4")


styles = {
    "title": ParagraphStyle(
        "Title", fontName="Times-Bold", fontSize=18, leading=21,
        textColor=INK, alignment=TA_CENTER, spaceAfter=6,
    ),
    "subtitle": ParagraphStyle(
        "Subtitle", fontName="Times-Roman", fontSize=10.3, leading=13,
        textColor=MUTED, alignment=TA_CENTER, spaceAfter=12,
    ),
    "heading": ParagraphStyle(
        "Heading", fontName="Times-Bold", fontSize=11, leading=13.2,
        textColor=INK, spaceBefore=9, spaceAfter=4,
    ),
    "subheading": ParagraphStyle(
        "Subheading", fontName="Times-Bold", fontSize=9.5, leading=11.5,
        textColor=INK, spaceBefore=8, spaceAfter=3,
    ),
    "body": ParagraphStyle(
        "Body", fontName="Times-Roman", fontSize=9.5, leading=13.2,
        textColor=INK, alignment=TA_JUSTIFY, spaceAfter=5,
    ),
    "small": ParagraphStyle(
        "Small", fontName="Times-Roman", fontSize=8.4, leading=11.2,
        textColor=INK, alignment=TA_LEFT, spaceAfter=5,
    ),
    "prompt": ParagraphStyle(
        "Prompt", fontName="Times-Roman", fontSize=8.45, leading=10.65,
        textColor=INK, alignment=TA_LEFT, leftIndent=8, spaceAfter=2,
    ),
    "label": ParagraphStyle(
        "Label", fontName="Times-Bold", fontSize=8.3, leading=10.5,
        textColor=MUTED, spaceBefore=7, spaceAfter=3,
    ),
    "reference": ParagraphStyle(
        "Reference", fontName="Times-Roman", fontSize=8.2, leading=10.4,
        textColor=MUTED, spaceAfter=3,
    ),
}


def p(text: str, style: str = "body") -> Paragraph:
    return Paragraph(text, styles[style])


def add_section(story: list, number: str, title: str, text: str) -> None:
    story.append(p(f"{number}. {title}", "heading"))
    story.append(p(text))


def prompt_lines(story: list, text: str) -> None:
    for line in text.splitlines():
        if not line.strip():
            story.append(Spacer(1, 3))
        else:
            story.append(p(escape(line).replace("  ", "&nbsp;&nbsp;"), "prompt"))


def prompt_sheet(story: list, prompt_id: str, short_name: str, step: str, purpose: str,
                 variables: str, sample_file: str) -> None:
    raw = (ROOT / "prompts" / "final" / f"{prompt_id}.txt").read_text(encoding="utf-8")
    system, user = raw.split("---USER---", 1)
    system = system.split("---SYSTEM---", 1)[1].strip()
    user = user.strip()
    sample = json.loads((ROOT / "test-data" / "outputs" / sample_file).read_text(encoding="utf-8"))

    story.append(PageBreak())
    story.append(p("Final prompt sheet", "heading"))
    story.append(p(f"{prompt_id} — {short_name}", "subheading"))
    story.append(p(
        f"<b>Workflow step:</b> {step} &nbsp; <b>Purpose:</b> {purpose}<br/>"
        "<b>Tool/model:</b> OpenAI Responses API; configurable model (repository default: gpt-6.2-sol).<br/>"
        "<b>Settings:</b> reasoning effort medium; strict JSON schema; temperature at model default; zero examples.",
        "small",
    ))
    story.append(p("FULL SYSTEM PROMPT", "label"))
    prompt_lines(story, system)
    story.append(p("FULL USER PROMPT TEMPLATE", "label"))
    prompt_lines(story, user)
    story.append(p("VARIABLES AND OUTPUT", "label"))
    story.append(p(variables, "small"))

    if prompt_id.startswith("P1"):
        finding = sample["findings"][0]
        sample_text = (
            f"Saved <i>example.com</i> design-session output: {escape(finding['finding_id'])} — "
            f"{escape(finding['title'])}; severity {escape(finding['severity'])}; "
            f"evidence IDs {escape(', '.join(finding['evidence_ids']))}. "
            f"Coverage note: {escape(sample['coverage_note'])}"
        )
    else:
        sample_text = (
            "Saved <i>example.com</i> design-session output: "
            f"overall posture <i>{escape(sample['overall_posture'])}</i>; "
            f"{len(sample['findings'])} informational finding; "
            f"evidence IDs {escape(', '.join(sample['findings'][0]['evidence_ids']))}. "
            f"Summary: {escape(sample['executive_summary'])}"
        )
    story.append(p("SAMPLE RUN", "label"))
    story.append(p(sample_text, "small"))
    story.append(p(f"Complete saved output: <i>test-data/outputs/{sample_file}</i>.", "reference"))


def page_frame(canvas, doc) -> None:
    canvas.saveState()
    width, height = A4
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.45)
    canvas.line(22 * mm, height - 19 * mm, width - 22 * mm, height - 19 * mm)
    canvas.setFont("Times-Roman", 7.8)
    canvas.setFillColor(MUTED)
    canvas.drawString(22 * mm, height - 16.5 * mm, "OSINT COPILOT  /  PROJECT REPORT")
    canvas.line(22 * mm, 18 * mm, width - 22 * mm, 18 * mm)
    canvas.drawString(22 * mm, 14 * mm, "Vulkans  ·  PE-B13-29")
    canvas.drawRightString(width - 22 * mm, 14 * mm, str(doc.page))
    canvas.restoreState()


def build() -> Path:
    counts = Counter(row["Type"] for row in TESTS)
    passed = sum(row["Pass / Fail"] == "Pass" for row in TESTS)
    author_names = ", ".join(member["name"] for member in INFO["members"])
    story: list = []
    story.append(p("OSINT Copilot: AI-Powered Threat Intelligence Researcher", "title"))
    story.append(p(
        f"Vulkans · Team {escape(INFO['team_id'])}<br/>{escape(author_names)}<br/>"
        "SCSE4041 Mini Project · December 2026", "subtitle"
    ))
    story.append(HRFlowable(width="100%", thickness=0.65, color=RULE, spaceAfter=10))
    story.append(p("Abstract", "heading"))
    story.append(p(
        "OSINT Copilot is a defensive prototype that turns public domain and IP records into "
        "short, auditable intelligence reports. It validates targets, collects DNS, RDAP and "
        "Certificate Transparency data, assigns evidence IDs, and applies limited deterministic "
        "checks. An optional two-prompt workflow drafts findings and verifies their citations "
        "against the evidence ledger; a deterministic report remains available when AI is "
        "unconfigured. In the repository's recorded evaluation, 21 automated tests passed, "
        f"and {passed}/{len(TESTS)} input cases passed. These results establish prototype behavior, "
        "not live model accuracy or vulnerability detection performance."
    ))
    story.append(p("<b>Keywords:</b> OSINT; evidence grounding; defensive security; structured outputs; prompt verification.", "small"))

    add_section(story, "1", "Problem and scope",
        "Public intelligence sources expose useful context, but raw records are easy to overstate. "
        "The project targets a SOC analyst or student who needs a quick, traceable first pass over "
        "a domain or public IP. The input is a bare target; the output is a report with observations, "
        "interpretations, severity, confidence, supporting evidence IDs and follow-up checks. "
        "The prototype does not probe services, scan ports, establish asset ownership or prove compromise.")

    add_section(story, "2", "Method and implementation",
        "Input validation normalizes domains, internationalized names and IP addresses while "
        "blocking private, loopback, link-local and other non-public IP ranges. Independent "
        "collectors query public DNS and RDAP; domains also use Certificate Transparency history. "
        "Each result records its source, timestamp, status, value and evidence ID. Deterministic "
        "rules flag a small set of possible configuration concerns. The Streamlit interface presents "
        "the report and evidence ledger and exports JSON or Markdown.")
    story.append(p(
        "<b>Analysis flow:</b> target validation → public-source collection → evidence ledger → "
        "deterministic rules → P1 candidate findings → P2 evidence verification → report. "
        "P1 and P2 receive untrusted source content as data. Both request strict JSON output, "
        "and Python discards model findings without a valid evidence citation.", "small"
    ))

    add_section(story, "3", "Evaluation",
        f"The local suite passed 21/21 automated tests. The saved input table passed {passed}/{len(TESTS)} "
        f"cases ({counts['Normal']} normal, {counts['Edge']} edge, {counts['Invalid']} invalid). "
        "Cases include IDN and IPv6 handling, malformed URLs, private addresses and an injected "
        "multiline target. A saved example.com demonstration produced 10 evidence records and one "
        "cited informational finding. Prompt development progressed through four versions: a "
        "free-text baseline, evidence-linked findings, structured JSON with an untrusted-data rule, "
        "and the final two-stage workflow. The saved P1 and P2 outputs illustrate the format, but "
        "live model-quality evaluation is still pending.")

    add_section(story, "4", "Limitations and conclusion",
        "Public records may be stale, incomplete or rate-limited; Certificate Transparency names "
        "may be historical. A missing record does not prove safety, and a named host does not prove "
        "a live or vulnerable service. The automated tests and saved samples do not measure live AI "
        "accuracy, latency or cost. Within those limits, the prototype demonstrates a practical "
        "evidence-led workflow for cautious first-pass triage.")
    story.append(p("Repository evidence", "heading"))
    story.append(p(
        "[1] <i>README.md</i>; <i>code/osint_copilot/</i> (implementation).<br/>"
        "[2] <i>tests/</i>; <i>test-data/test_table.csv</i> (evaluation).<br/>"
        "[3] <i>prompts/iteration_log.md</i>; <i>prompts/final/</i> (prompt history and final text).",
        "reference",
    ))

    prompt_sheet(
        story, "P1_evidence_analyzer", "Evidence analyzer", "1 of 2",
        "Draft concise evidence-linked findings.",
        "<b>{target}</b>: normalized domain or IP; <b>{target_type}</b>: domain or IP; "
        "<b>{evidence_json}</b>: collected evidence ledger; <b>{rule_findings_json}</b>: "
        "deterministic candidate findings. Output: strict JSON with <i>findings</i> and "
        "<i>coverage_note</i>; each finding has nine required fields.",
        "P1_example_actual.json",
    )
    prompt_sheet(
        story, "P2_report_verifier", "Report verifier", "2 of 2",
        "Check claims and compose the final report.",
        "<b>{target}</b>: normalized domain or IP; <b>{target_type}</b>: domain or IP; "
        "<b>{evidence_json}</b>: authoritative evidence ledger; <b>{draft_analysis_json}</b>: "
        "P1 output. Output: strict JSON with <i>executive_summary</i>, <i>overall_posture</i>, "
        "<i>findings</i>, <i>recommendations</i> and <i>limitations</i>.",
        "P2_example_actual.json",
    )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUTPUT), pagesize=A4, rightMargin=22 * mm, leftMargin=22 * mm,
        topMargin=25 * mm, bottomMargin=23 * mm,
        title="OSINT Copilot — Minimal Project Report",
        author="Vulkans",
    )
    doc.build(story, onFirstPage=page_frame, onLaterPages=page_frame)
    return OUTPUT


if __name__ == "__main__":
    print(build())
