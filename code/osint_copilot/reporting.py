from __future__ import annotations

import json

from .models import AnalysisResult


def result_to_json(result: AnalysisResult) -> str:
    return json.dumps(result.to_dict(), indent=2, ensure_ascii=False)


def result_to_markdown(result: AnalysisResult) -> str:
    lines = [
        "# OSINT Copilot Intelligence Report",
        "",
        f"**Target:** {result.target.canonical}",
        f"**Target type:** {result.target.target_type}",
        f"**Generated:** {result.generated_at}",
        f"**Analysis mode:** {result.analysis_mode}",
        f"**Overall posture:** {result.overall_posture}",
        "",
        "## Executive summary",
        "",
        result.executive_summary,
        "",
        "## Recon snapshot",
        "",
    ]
    for item in result.recon_snapshot:
        lines.append(f"- **{item['title']}:** {item['detail']} [{', '.join(item['evidence_ids'])}]")
    lines.extend([
        "",
        "## Findings",
        "",
    ])
    for finding in result.findings:
        lines.extend(
            [
                f"### {finding.finding_id}: {finding.title}",
                "",
                f"- **Severity:** {finding.severity}",
                f"- **Confidence:** {finding.confidence}",
                f"- **Observation:** {finding.observation}",
                f"- **Interpretation:** {finding.interpretation}",
                f"- **Evidence:** {', '.join(finding.evidence_ids)}",
                f"- **Verify next:** {finding.recommended_verification}",
                f"- **Limitation:** {finding.limitations}",
                "",
            ]
        )
    lines.extend(["## Recommendations", ""])
    lines.extend([f"- {item}" for item in result.recommendations])
    lines.extend(["", "## Limitations", ""])
    lines.extend([f"- {item}" for item in result.limitations])
    return "\n".join(lines)

