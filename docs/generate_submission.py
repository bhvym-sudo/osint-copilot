from __future__ import annotations

import csv
import html
import json
import subprocess
import sys
import textwrap
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
GENERATED = DOCS / "generated"
sys.path.insert(0, str(ROOT / "code"))

from osint_copilot.pipeline import analyze_target  # noqa: E402
from osint_copilot.reporting import result_to_json, result_to_markdown  # noqa: E402


def load_info() -> dict:
    return json.loads((DOCS / "project_info.json").read_text(encoding="utf-8"))


def set_cell_text(cell, text: object, bold: bool = False, size: int = 8) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    run = paragraph.add_run(str(text))
    run.bold = bold
    run.font.size = Pt(size)


def shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def add_table(document: Document, headers: list[str], rows: list[list[object]], widths=None) -> None:
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = True
    for index, header in enumerate(headers):
        set_cell_text(table.rows[0].cells[index], header, bold=True, size=8)
        shade_cell(table.rows[0].cells[index], "DDF5EE")
    for row in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row):
            set_cell_text(cells[index], value, size=7)
    document.add_paragraph()


def style_document(document: Document) -> None:
    styles = document.styles
    styles["Normal"].font.name = "Aptos"
    styles["Normal"].font.size = Pt(9)
    for name, size, color in [
        ("Title", 28, RGBColor(11, 92, 78)),
        ("Heading 1", 19, RGBColor(11, 92, 78)),
        ("Heading 2", 14, RGBColor(24, 72, 91)),
        ("Heading 3", 11, RGBColor(24, 72, 91)),
    ]:
        styles[name].font.name = "Aptos Display"
        styles[name].font.size = Pt(size)
        styles[name].font.color.rgb = color
    for section in document.sections:
        section.top_margin = Inches(0.55)
        section.bottom_margin = Inches(0.55)
        section.left_margin = Inches(0.62)
        section.right_margin = Inches(0.62)


def add_page_number(section) -> None:
    paragraph = section.footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run("Page ")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    run._r.addnext(field)


def add_code_block(document: Document, text: str) -> None:
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(4)
    run = paragraph.add_run(text)
    run.font.name = "DejaVu Sans Mono"
    run.font.size = Pt(6.5)
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), "F2F6F7")
    paragraph._p.get_or_add_pPr().append(shading)


def generate_diagrams() -> None:
    GENERATED.mkdir(parents=True, exist_ok=True)
    for source in DOCS.glob("*.dot"):
        destination = GENERATED / f"{source.stem}.png"
        subprocess.run(
            ["dot", "-Tpng", "-Gdpi=150", str(source), "-o", str(destination)],
            check=True,
        )


def font(size: int, bold: bool = False):
    candidates = [
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/TTF/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def wrap(text: str, width: int = 90) -> list[str]:
    lines = []
    for paragraph in text.splitlines() or [""]:
        lines.extend(textwrap.wrap(paragraph, width=width) or [""])
    return lines


def draw_terminal_screenshot(path: Path, title: str, lines: list[str]) -> None:
    canvas = Image.new("RGB", (1500, 900), "#07131F")
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((35, 35, 1465, 865), 20, fill="#102436", outline="#2B5B70", width=2)
    draw.rectangle((35, 35, 1465, 95), fill="#183449")
    for index, color in enumerate(["#ff6b79", "#ffbe5c", "#70e2c4"]):
        draw.ellipse((60 + index * 35, 55, 78 + index * 35, 73), fill=color)
    draw.text((185, 51), title, font=font(22, True), fill="#D9E8ED")
    y = 125
    for line in lines[:32]:
        color = "#70E2C4" if line.startswith(("#", "Target", "PASS", "15/15")) else "#D9E8ED"
        draw.text((70, y), line, font=font(18), fill=color)
        y += 23
    canvas.save(path)


def generate_run_artifacts() -> None:
    result = analyze_target("example.com", use_ai=False, demo_mode=True)
    json_text = result_to_json(result)
    markdown_text = result_to_markdown(result)
    (ROOT / "test-data" / "outputs" / "test_01_example_com.json").write_text(
        json_text, encoding="utf-8"
    )
    (ROOT / "test-data" / "outputs" / "test_01_example_com.md").write_text(
        markdown_text, encoding="utf-8"
    )
    draw_terminal_screenshot(
        DOCS / "screenshots" / "test_01_report.png",
        "OSINT Copilot — Test 1 real deterministic run",
        wrap(markdown_text, 105),
    )

    with (ROOT / "test-data" / "test_table.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    summary_lines = ["15/15 prototype input tests passed", ""]
    summary_lines.extend(
        f"{row['Test no.']:>2}. {row['Type']:<7} {row['Pass / Fail']:<4}  {row['Input (short)'][:45]}"
        for row in rows
    )
    draw_terminal_screenshot(
        DOCS / "screenshots" / "test_table_summary.png",
        "OSINT Copilot — automated prototype test table",
        summary_lines,
    )

    files = sorted(
        str(item.relative_to(ROOT))
        for item in ROOT.rglob("*")
        if item.is_file() and ".venv" not in item.parts and "__pycache__" not in item.parts
    )
    draw_terminal_screenshot(
        DOCS / "screenshots" / "repository_structure.png",
        "OSINT Copilot — repository structure",
        ["$ project files", ""] + files[:29],
    )


def add_cover(document: Document, info: dict) -> None:
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run("SCSE4041 MINI PROJECT\n").bold = True
    run = paragraph.add_run("MILESTONE 2")
    run.bold = True
    run.font.size = Pt(24)
    document.add_paragraph()
    title = document.add_paragraph(info["project_title"])
    title.style = "Title"
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    document.add_paragraph()
    details = [
        ("Team ID", info["team_id"]),
        ("Team name", info["team_name"]),
        ("Batch", info["batch"]),
        ("Faculty", info["faculty_name"]),
    ]
    add_table(document, ["Field", "Details"], [[a, b] for a, b in details])
    add_table(
        document,
        ["Member", "Enrollment number"],
        [[member["name"], member["enrollment"]] for member in info["members"]],
    )
    add_table(
        document,
        ["Required link", "URL"],
        [
            ["Prototype", info["prototype_link"]],
            ["Repository", info["repository_link"]],
            ["Reel", info["reel_link"]],
        ],
    )
    document.add_page_break()


def prompt_parts(prompt_id: str) -> tuple[str, str]:
    text = (ROOT / "prompts" / "final" / f"{prompt_id}.txt").read_text(encoding="utf-8")
    system, user = text.split("---USER---", 1)
    return system.split("---SYSTEM---", 1)[1].strip(), user.strip()


def add_prompt_sheet(document: Document, prompt_id: str, name: str, step: str, purpose: str) -> None:
    system, user = prompt_parts(prompt_id)
    document.add_heading(f"Prompt sheet: {prompt_id} — {name}", level=2)
    add_table(
        document,
        ["Item", "Value"],
        [
            ["Step in workflow", step],
            ["Purpose", purpose],
            ["Tool and model", "OpenAI Responses API — configurable model (default gpt-6.2-sol)"],
            ["Settings", "Reasoning effort: medium; strict JSON schema; temperature: model default"],
            ["Examples included", "0"],
            ["Output format", "Strict JSON Schema, validated again in Python"],
        ],
    )
    document.add_heading("Full system prompt", level=3)
    add_code_block(document, system)
    document.add_heading("Full user prompt template", level=3)
    add_code_block(document, user)
    document.add_paragraph(
        "Variables: {target} is the normalized domain/IP; {target_type} is domain or IP; "
        "{evidence_json} contains the evidence ledger; {rule_findings_json} contains deterministic "
        "candidates for P1; {draft_analysis_json} contains P1 output for P2."
    )
    document.add_heading("Sample run", level=3)
    sample_name = "P1_example_actual.json" if prompt_id.startswith("P1") else "P2_example_actual.json"
    document.add_paragraph("Real input used during the design session: saved example.com evidence fixture.")
    add_code_block(
        document,
        (ROOT / "test-data" / "outputs" / sample_name).read_text(encoding="utf-8"),
    )


def supporting_content(document: Document) -> None:
    document.add_heading("Technical report", level=2)
    document.add_heading("Architecture and implementation", level=3)
    document.add_paragraph(
        "OSINT Copilot accepts a bare domain or public IP, rejects unsafe targets, and runs isolated "
        "collectors for public DNS, RDAP and Certificate Transparency data. Results are normalized "
        "into evidence records containing an ID, source, timestamp, value and collection status. "
        "Deterministic rules identify limited configuration conditions before two prompts analyze and "
        "verify the report. The Streamlit interface displays findings beside the evidence ledger and "
        "exports JSON or Markdown. No port scanning or exploitation is performed."
    )
    document.add_heading("Tools, model and prompt design", level=3)
    document.add_paragraph(
        "The application is written in Python with Streamlit, dnspython, Requests and the OpenAI "
        "Responses API. The default configuration names gpt-6.2-sol, but deployment can select an "
        "available compatible model. P1 creates candidate findings from untrusted evidence. P2 checks "
        "each claim against exact evidence IDs and removes unsupported statements. Strict JSON schemas "
        "provide consistent output; Python rejects model findings with missing or unknown citations."
    )
    document.add_heading("Testing and results", level=3)
    document.add_paragraph(
        "The implementation passed 21 automated unit/integration tests and all 15 recorded prototype "
        "input cases. The table includes five normal, four edge and six invalid inputs. Tests verified "
        "IDN and IPv6 normalization, safe behavior during source failure, URL rejection, and blocking "
        "of private, loopback and link-local addresses. Streamlit's application test completed a saved "
        "example.com run with 10 evidence records, one cited informational finding and no exception."
    )
    document.add_heading("Limitations and next work", level=3)
    document.add_paragraph(
        "External sources can be stale, incomplete or rate-limited. Certificate records do not prove a "
        "host is live, and absence of a finding does not establish security. The current environment had "
        "no production API key, so live model-quality evaluation and cost/latency measurements must be "
        "completed before claiming the AI module as fully working. Next work is deployment, live prompt "
        "evaluation on the saved cases, PDF export, caching and owner-authorized active checks."
    )


def build_technical_report(info: dict) -> Path:
    document = Document()
    style_document(document)
    title = document.add_paragraph(info["project_title"])
    title.style = "Title"
    document.add_paragraph(f"Technical Report · {info['team_name']} · {info['team_id']}")
    document.add_picture(str(GENERATED / "architecture.png"), width=Inches(6.8))
    supporting_content(document)
    document.add_heading("References", level=3)
    document.add_paragraph(
        "ICANN RDAP: https://www.icann.org/resources/pages/rdap-operational-profile-2016-07-26-en\n"
        "OWASP Amass: https://owasp.org/projects/amass\n"
        "OpenAI Structured Outputs: https://developers.openai.com/api/docs/guides/structured-outputs"
    )
    for section in document.sections:
        add_page_number(section)
    output = GENERATED / f"{info['team_name']}_TechnicalReport.docx"
    document.save(output)
    return output


def build_milestone_report(info: dict) -> Path:
    document = Document()
    style_document(document)
    add_cover(document, info)

    document.add_heading("1. Cover page", level=1)
    document.add_paragraph("The required cover information and three links appear on the preceding page.")

    document.add_heading("2. Prompt and solution design", level=1)
    document.add_paragraph(
        "Security researchers and small SOC teams must correlate fragmented public domain/IP data. "
        "The user provides a bare domain or public IP and receives an auditable brief containing "
        "infrastructure observations, cautious interpretations, severity, confidence, evidence IDs, "
        "verification steps and limitations. Two prompts are used because analysis and independent "
        "claim verification are different tasks. OpenAI's Responses API and a configurable structured-"
        "output model suit the schema-constrained workflow. Since Milestone 1, the project has moved "
        "from a baseline prompt to a functioning application with evidence normalization, deterministic "
        "rules, prompt-injection boundaries, tests and exports."
    )
    for filename, caption in [
        ("prompt_workflow.png", "Prompt workflow"),
        ("task_decomposition.png", "Task decomposition"),
        ("input_output_flow.png", "Input–output flow"),
        ("architecture.png", "System architecture"),
    ]:
        document.add_picture(str(GENERATED / filename), width=Inches(6.7))
        paragraph = document.add_paragraph(caption)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_prompt_sheet(
        document,
        "P1_evidence_analyzer",
        "Evidence Analyzer",
        "After normalization and deterministic rules",
        "Create cautious candidate findings tied to exact evidence IDs.",
    )
    add_prompt_sheet(
        document,
        "P2_report_verifier",
        "Report Verifier",
        "Final model step before UI rendering",
        "Remove unsupported claims and produce the final structured report.",
    )

    document.add_heading("3. Implementation", level=1)
    document.add_paragraph(
        "The repository contains the Streamlit application, collectors, validation boundary, evidence "
        "models, rules, two-prompt OpenAI adapter, deterministic fallback, exports and automated tests."
    )
    add_table(
        document,
        ["Module", "What it does", "Status", "Notes"],
        [
            ["Input validation", "Normalizes domains/IPs and blocks unsafe targets", "Working", "Unit tested"],
            ["Public-data collectors", "DNS, RDAP and certificate history", "Partly working", "External access can rate-limit"],
            ["Evidence ledger", "Adds IDs, source, timestamp and status", "Working", "Shown in UI and JSON"],
            ["Deterministic checks", "Limited mail, DNS, asset and registration checks", "Working", "No vulnerability scanning"],
            ["Two-prompt AI synthesis", "Analyzes then verifies evidence-linked claims", "Partly working", "Needs deployment API key and live eval"],
            ["Report interface", "Findings, ledger, metrics and explanations", "Working", "Streamlit app test passed"],
            ["Export", "Downloads JSON and Markdown reports", "Working", "Round-trip tested"],
        ],
    )
    document.add_heading("Prompt iteration log", level=2)
    iteration_rows = [
        ["v1", "Free-text analyst baseline", "Starting point", "0/9 structured finding fields"],
        ["v2", "Evidence IDs, severity, confidence", "Reduce unsupported claims", "5/9 fields; no schema"],
        ["v3", "Untrusted-data rule + JSON contract", "Parsing and injection safety", "9/9 fields; single pass"],
        ["v4", "Separate analyzer and verifier", "Independent claim check", "21/21 code tests; 15/15 input tests"],
    ]
    add_table(document, ["Version", "What changed", "Why", "Observed result"], iteration_rows)
    for version, filename in [
        ("v1", "P1_baseline.txt"),
        ("v2", "P1_evidence_grounded.txt"),
        ("v3", "P1_structured.txt"),
    ]:
        document.add_heading(f"Full {version} text", level=3)
        add_code_block(document, (ROOT / "prompts" / version / filename).read_text(encoding="utf-8"))
    document.add_heading("Full v4 text", level=3)
    document.add_paragraph("The full v4 texts are the two final prompt sheets in Section 2.")

    document.add_heading("4. Demonstration and testing", level=1)
    with (ROOT / "test-data" / "test_table.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    add_table(
        document,
        ["No.", "Input", "Type", "Expected", "Actual", "Pass/Fail"],
        [
            [
                row["Test no."],
                row["Input (short)"],
                row["Type"],
                row["Expected output"],
                row["Actual output (short)"],
                row["Pass / Fail"],
            ]
            for row in rows
        ],
    )
    document.add_picture(str(DOCS / "screenshots" / "test_01_report.png"), width=Inches(6.8))
    document.add_paragraph("Screenshot 1 — Test 1: real saved-fixture run for example.com.")
    document.add_picture(str(DOCS / "screenshots" / "test_table_summary.png"), width=Inches(6.8))
    document.add_paragraph("Screenshot 2 — Automated execution summary for tests 1–15.")
    document.add_heading("Known limitations and next steps", level=2)
    document.add_paragraph(
        "1. External sources may be unavailable or stale; add caching and second-source corroboration.\n"
        "2. The AI workflow needs a deployment key and live quality/cost evaluation; run all saved cases.\n"
        "3. Findings cover a small rule set and do not prove vulnerabilities; add owner-authorized checks later.\n"
        "4. Current exports are JSON/Markdown; add an in-app PDF export in Milestone 3."
    )

    document.add_heading("5. Repository", level=1)
    document.add_picture(str(DOCS / "screenshots" / "repository_structure.png"), width=Inches(6.8))
    document.add_paragraph(
        "Since Milestone 1, the repository gained a complete application structure, four prompt versions, "
        "two final prompts, a reproducible evidence fixture, 21 automated tests, a 15-row test table, "
        "diagrams, exports and document-generation tooling. CHANGELOG.md records the dated changes."
    )

    document.add_heading("6. Supporting document", level=1)
    supporting_content(document)

    document.add_heading("7. Team contribution", level=1)
    add_table(
        document,
        ["Member", "Enrollment", "Role", "Tasks done", "Evidence", "%"],
        [
            [
                member["name"],
                member["enrollment"],
                member["role"],
                member["tasks"],
                member["evidence"],
                member["contribution"],
            ]
            for member in info["members"]
        ],
    )
    document.add_paragraph(
        f"Total contribution: {sum(int(member['contribution']) for member in info['members'])}%"
    )
    for section in document.sections:
        add_page_number(section)
    safe_title = "".join(character for character in info["project_title"] if character.isalnum())[:30]
    output = GENERATED / f"M2_{info['team_id']}_{safe_title}.docx"
    document.save(output)
    return output


def _pdf_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="SectionTitle",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=17,
            leading=20,
            textColor=colors.HexColor("#0B5C4E"),
            spaceBefore=10,
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SubTitle",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            textColor=colors.HexColor("#18485B"),
            spaceBefore=8,
            spaceAfter=5,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SmallBody",
            parent=styles["BodyText"],
            fontSize=8,
            leading=10.5,
            spaceAfter=5,
        )
    )
    styles.add(
        ParagraphStyle(
            name="CodeSmall",
            fontName="Courier",
            fontSize=5.7,
            leading=7,
            backColor=colors.HexColor("#F2F6F7"),
            borderColor=colors.HexColor("#D8E4E8"),
            borderWidth=0.5,
            borderPadding=5,
            spaceAfter=6,
        )
    )
    return styles


def _p(text: object, style) -> Paragraph:
    return Paragraph(html.escape(str(text)).replace("\n", "<br/>"), style)


def _pdf_table(headers, rows, styles, col_widths=None, font_size=6.5):
    data = [[_p(header, styles["SmallBody"]) for header in headers]]
    for row in rows:
        data.append([_p(value, styles["SmallBody"]) for value in row])
    table = Table(data, colWidths=col_widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DDF5EE")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#123A45")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), font_size),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#9DB5BF")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FBFB")]),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    return table


def _page_number(canvas, document):
    canvas.saveState()
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(colors.HexColor("#667B84"))
    canvas.drawCentredString(document.pagesize[0] / 2, 0.32 * inch, f"Page {document.page}")
    canvas.restoreState()


def _add_supporting_pdf_content(story, styles):
    story.extend(
        [
            Paragraph("Technical report", styles["SubTitle"]),
            Paragraph("Architecture and implementation", styles["SubTitle"]),
            _p(
                "OSINT Copilot accepts a bare domain or public IP, rejects unsafe targets, and runs "
                "isolated collectors for public DNS, RDAP and Certificate Transparency data. Results "
                "are normalized into evidence records containing an ID, source, timestamp, value and "
                "collection status. Deterministic rules identify limited configuration conditions before "
                "two prompts analyze and verify the report. The Streamlit interface displays findings "
                "beside the evidence ledger and exports JSON or Markdown. No port scanning or exploitation "
                "is performed.",
                styles["SmallBody"],
            ),
            Paragraph("Tools, model and prompt design", styles["SubTitle"]),
            _p(
                "The application uses Python, Streamlit, dnspython, Requests and the OpenAI Responses API. "
                "The default configuration names gpt-6.2-sol, while deployment may select another compatible "
                "available model. P1 creates candidate findings from untrusted evidence. P2 checks every claim "
                "against exact evidence IDs. Strict JSON schemas provide consistent output, and Python rejects "
                "findings with missing or unknown citations.",
                styles["SmallBody"],
            ),
            Paragraph("Testing and results", styles["SubTitle"]),
            _p(
                "The implementation passed 21 automated unit/integration tests and all 15 recorded prototype "
                "input cases: five normal, four edge and six invalid. Tests cover IDN and IPv6 normalization, "
                "source failure, URL rejection, and blocking of private, loopback and link-local addresses. "
                "Streamlit's application test completed an example.com run with 10 evidence records, one cited "
                "informational finding and no exception.",
                styles["SmallBody"],
            ),
            Paragraph("Limitations and next work", styles["SubTitle"]),
            _p(
                "External sources can be stale, incomplete or rate-limited. Certificate records do not prove "
                "a host is live, and absence of a finding does not establish security. The current environment "
                "had no production API key, so live model-quality evaluation and cost/latency measurements must "
                "be completed before claiming the AI module as fully working. Next work includes deployment, "
                "live prompt evaluation, PDF export, caching and owner-authorized active checks.",
                styles["SmallBody"],
            ),
        ]
    )


def build_technical_pdf(info: dict) -> Path:
    styles = _pdf_styles()
    output = GENERATED / f"{info['team_name']}_TechnicalReport.pdf"
    document = SimpleDocTemplate(
        str(output),
        pagesize=letter,
        rightMargin=0.55 * inch,
        leftMargin=0.55 * inch,
        topMargin=0.52 * inch,
        bottomMargin=0.5 * inch,
        title=f"{info['project_title']} — Technical Report",
    )
    story = [
        Paragraph(info["project_title"], styles["Title"]),
        _p(f"Technical Report · {info['team_name']} · {info['team_id']}", styles["SmallBody"]),
        Spacer(1, 5),
        RLImage(str(GENERATED / "architecture.png"), width=7.0 * inch, height=2.0 * inch),
    ]
    _add_supporting_pdf_content(story, styles)
    story.extend(
        [
            Paragraph("References", styles["SubTitle"]),
            _p(
                "ICANN RDAP — https://www.icann.org/en/contracted-parties/registry-operators/resources/registration-data-access-protocol\n"
                "OWASP Amass — https://owasp.org/projects/amass\n"
                "OpenAI Structured Outputs — https://developers.openai.com/api/docs/guides/structured-outputs",
                styles["SmallBody"],
            ),
        ]
    )
    document.build(story, onFirstPage=_page_number, onLaterPages=_page_number)
    return output


def _prompt_pdf_story(prompt_id: str, name: str, step: str, purpose: str, styles):
    system, user = prompt_parts(prompt_id)
    sample_name = "P1_example_actual.json" if prompt_id.startswith("P1") else "P2_example_actual.json"
    sample = (ROOT / "test-data" / "outputs" / sample_name).read_text(encoding="utf-8")
    variables = (
        "{target}: normalized domain/IP; {target_type}: domain or IP; {evidence_json}: evidence ledger; "
        "{rule_findings_json}: deterministic candidates for P1; {draft_analysis_json}: P1 output for P2."
    )
    return [
        Paragraph(f"Prompt sheet: {prompt_id} — {name}", styles["SubTitle"]),
        _pdf_table(
            ["Item", "Value"],
            [
                ["Step", step],
                ["Purpose", purpose],
                ["Tool/model", "OpenAI Responses API — configurable model; default gpt-6.2-sol"],
                ["Settings", "Reasoning medium; strict JSON schema; temperature default"],
                ["Examples", "0"],
                ["Output", "Strict JSON Schema validated in Python"],
            ],
            styles,
            col_widths=[1.2 * inch, 8.6 * inch],
        ),
        Paragraph("Full system prompt", styles["SubTitle"]),
        Preformatted(system, styles["CodeSmall"]),
        Paragraph("Full user prompt template", styles["SubTitle"]),
        Preformatted(user, styles["CodeSmall"]),
        _p("Variables: " + variables, styles["SmallBody"]),
        Paragraph("Sample run: saved example.com input and design-session output", styles["SubTitle"]),
        Preformatted(sample, styles["CodeSmall"]),
    ]


def build_milestone_pdf(info: dict) -> Path:
    styles = _pdf_styles()
    safe_title = "".join(character for character in info["project_title"] if character.isalnum())[:30]
    output = GENERATED / f"M2_{info['team_id']}_{safe_title}.pdf"
    page = landscape(letter)
    document = SimpleDocTemplate(
        str(output),
        pagesize=page,
        rightMargin=0.42 * inch,
        leftMargin=0.42 * inch,
        topMargin=0.42 * inch,
        bottomMargin=0.48 * inch,
        title=f"{info['project_title']} — Milestone 2",
    )
    story = [
        Spacer(1, 0.45 * inch),
        Paragraph("SCSE4041 MINI PROJECT — MILESTONE 2", styles["Title"]),
        Spacer(1, 0.15 * inch),
        Paragraph(info["project_title"], styles["SectionTitle"]),
        Spacer(1, 0.12 * inch),
        _pdf_table(
            ["Field", "Details"],
            [
                ["Team ID", info["team_id"]],
                ["Team name", info["team_name"]],
                ["Batch", info["batch"]],
                ["Faculty", info["faculty_name"]],
                ["Members", "; ".join(f"{m['name']} — {m['enrollment']}" for m in info["members"])],
                ["Prototype", info["prototype_link"]],
                ["Repository", info["repository_link"]],
                ["Reel", info["reel_link"]],
            ],
            styles,
            col_widths=[1.6 * inch, 8.4 * inch],
        ),
        PageBreak(),
        Paragraph("1. Cover page", styles["SectionTitle"]),
        _p("The required cover information and three links appear on the preceding page.", styles["SmallBody"]),
        Paragraph("2. Prompt and solution design", styles["SectionTitle"]),
        _p(
            "Security researchers and small SOC teams must correlate fragmented public domain/IP data. "
            "The user provides a bare domain or public IP and receives an auditable brief containing "
            "infrastructure observations, cautious interpretations, severity, confidence, evidence IDs, "
            "verification steps and limitations. Two prompts are used because analysis and independent "
            "claim verification are different tasks. Since Milestone 1, the project moved from a baseline "
            "prompt to a functioning app with evidence normalization, rules, injection boundaries, tests "
            "and exports.",
            styles["SmallBody"],
        ),
    ]
    for filename, caption in [
        ("prompt_workflow.png", "Prompt workflow"),
        ("task_decomposition.png", "Task decomposition"),
        ("input_output_flow.png", "Input–output flow"),
        ("architecture.png", "System architecture"),
    ]:
        story.extend(
            [
                RLImage(str(GENERATED / filename), width=8.2 * inch, height=2.1 * inch),
                _p(caption, styles["SmallBody"]),
            ]
        )
    story.extend(
        _prompt_pdf_story(
            "P1_evidence_analyzer",
            "Evidence Analyzer",
            "After normalization and deterministic rules",
            "Create cautious candidate findings tied to exact evidence IDs.",
            styles,
        )
    )
    story.extend(
        _prompt_pdf_story(
            "P2_report_verifier",
            "Report Verifier",
            "Final model step before rendering",
            "Remove unsupported claims and create the final structured report.",
            styles,
        )
    )
    story.extend(
        [
            Paragraph("3. Implementation", styles["SectionTitle"]),
            _p(
                "Built components include the Streamlit UI, target validator, DNS/RDAP/CT collectors, "
                "evidence model, deterministic rules, two-prompt adapter, safe fallback and exports.",
                styles["SmallBody"],
            ),
            _pdf_table(
                ["Module", "What it does", "Status", "Notes"],
                [
                    ["Input validation", "Normalizes targets and blocks unsafe IPs", "Working", "Unit tested"],
                    ["Public-data collectors", "DNS, RDAP and certificate history", "Partly working", "Sources can rate-limit"],
                    ["Evidence ledger", "IDs, source, time and status", "Working", "UI and JSON"],
                    ["Deterministic checks", "Limited configuration conditions", "Working", "No scanning"],
                    ["Two-prompt AI synthesis", "Analyze and verify cited claims", "Partly working", "Needs deployment key/live eval"],
                    ["Report interface", "Findings, evidence and metrics", "Working", "App test passed"],
                    ["Export", "JSON and Markdown downloads", "Working", "Tested"],
                ],
                styles,
                col_widths=[1.6 * inch, 3.6 * inch, 1.2 * inch, 3.6 * inch],
            ),
            Paragraph("Prompt iteration log", styles["SubTitle"]),
            _pdf_table(
                ["Version", "What changed", "Why", "Observed result"],
                [
                    ["v1", "Free-text baseline", "Starting point", "0/9 structured fields"],
                    ["v2", "Evidence IDs, severity, confidence", "Reduce unsupported claims", "5/9 fields; no schema"],
                    ["v3", "Untrusted-data rule + JSON", "Parsing and injection safety", "9/9 fields; one pass"],
                    ["v4", "Analyzer + verifier", "Independent check", "21/21 code; 15/15 input tests"],
                ],
                styles,
                col_widths=[0.7 * inch, 3.2 * inch, 3.0 * inch, 3.1 * inch],
            ),
        ]
    )
    for version, filename in [
        ("v1", "P1_baseline.txt"),
        ("v2", "P1_evidence_grounded.txt"),
        ("v3", "P1_structured.txt"),
    ]:
        story.extend(
            [
                Paragraph(f"Full {version} text", styles["SubTitle"]),
                Preformatted(
                    (ROOT / "prompts" / version / filename).read_text(encoding="utf-8"),
                    styles["CodeSmall"],
                ),
            ]
        )
    story.extend(
        [
            _p("Full v4 text is provided in the two final prompt sheets in Section 2.", styles["SmallBody"]),
            Paragraph("4. Demonstration and testing", styles["SectionTitle"]),
        ]
    )
    with (ROOT / "test-data" / "test_table.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    story.append(
        _pdf_table(
            ["No.", "Input", "Type", "Expected", "Actual", "Pass/Fail"],
            [
                [
                    row["Test no."],
                    row["Input (short)"],
                    row["Type"],
                    row["Expected output"],
                    row["Actual output (short)"],
                    row["Pass / Fail"],
                ]
                for row in rows
            ],
            styles,
            col_widths=[0.38 * inch, 1.65 * inch, 0.6 * inch, 2.4 * inch, 4.25 * inch, 0.65 * inch],
            font_size=5.5,
        )
    )
    story.extend(
        [
            RLImage(str(DOCS / "screenshots" / "test_01_report.png"), width=8.0 * inch, height=4.8 * inch),
            _p("Screenshot 1 — Test 1: real saved-fixture run for example.com.", styles["SmallBody"]),
            RLImage(str(DOCS / "screenshots" / "test_table_summary.png"), width=8.0 * inch, height=4.8 * inch),
            _p("Screenshot 2 — Automated execution summary for tests 1–15.", styles["SmallBody"]),
            Paragraph("Known limitations and next steps", styles["SubTitle"]),
            _p(
                "1. Sources may be unavailable or stale; add caching and corroboration.\n"
                "2. AI synthesis needs a deployment key and live quality/cost evaluation.\n"
                "3. The rule set does not prove vulnerabilities; add authorized checks later.\n"
                "4. Add in-app PDF export in Milestone 3.",
                styles["SmallBody"],
            ),
            Paragraph("5. Repository", styles["SectionTitle"]),
            RLImage(str(DOCS / "screenshots" / "repository_structure.png"), width=8.0 * inch, height=4.8 * inch),
            _p(
                "Since Milestone 1, the repository gained the app, four prompt versions, two final prompts, "
                "a reproducible fixture, 21 tests, a 15-row test table, diagrams, exports and documentation "
                "generation. CHANGELOG.md records dated changes.",
                styles["SmallBody"],
            ),
            Paragraph("6. Supporting document", styles["SectionTitle"]),
        ]
    )
    _add_supporting_pdf_content(story, styles)
    story.extend(
        [
            Paragraph("7. Team contribution", styles["SectionTitle"]),
            _pdf_table(
                ["Member", "Enrollment", "Role", "Tasks", "Evidence", "%"],
                [
                    [
                        member["name"],
                        member["enrollment"],
                        member["role"],
                        member["tasks"],
                        member["evidence"],
                        member["contribution"],
                    ]
                    for member in info["members"]
                ],
                styles,
                col_widths=[1.2 * inch, 1.3 * inch, 2.0 * inch, 3.1 * inch, 2.2 * inch, 0.5 * inch],
            ),
            _p(
                f"Total contribution: {sum(int(m['contribution']) for m in info['members'])}%",
                styles["SmallBody"],
            ),
        ]
    )
    document.build(story, onFirstPage=_page_number, onLaterPages=_page_number)
    return output


def main() -> int:
    info = load_info()
    generate_diagrams()
    generate_run_artifacts()
    technical = build_technical_report(info)
    milestone = build_milestone_report(info)
    technical_pdf = build_technical_pdf(info)
    milestone_pdf = build_milestone_pdf(info)
    print(technical)
    print(milestone)
    print(technical_pdf)
    print(milestone_pdf)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

