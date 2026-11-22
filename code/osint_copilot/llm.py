from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from openai import OpenAI

from .models import Evidence, Finding, Target


PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROMPT_DIR = PROJECT_ROOT / "prompts" / "final"


FINDING_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "finding_id": {"type": "string"},
        "title": {"type": "string"},
        "observation": {"type": "string"},
        "interpretation": {"type": "string"},
        "severity": {
            "type": "string",
            "enum": ["informational", "low", "medium", "high", "critical"],
        },
        "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
        "evidence_ids": {"type": "array", "items": {"type": "string"}},
        "recommended_verification": {"type": "string"},
        "limitations": {"type": "string"},
    },
    "required": [
        "finding_id",
        "title",
        "observation",
        "interpretation",
        "severity",
        "confidence",
        "evidence_ids",
        "recommended_verification",
        "limitations",
    ],
}


ANALYSIS_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "findings": {"type": "array", "items": FINDING_SCHEMA},
        "coverage_note": {"type": "string"},
    },
    "required": ["findings", "coverage_note"],
}


REPORT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "executive_summary": {"type": "string"},
        "overall_posture": {
            "type": "string",
            "enum": [
                "insufficient evidence",
                "informational observations",
                "potential configuration gaps",
                "verified high-priority findings",
            ],
        },
        "findings": {"type": "array", "items": FINDING_SCHEMA},
        "recommendations": {"type": "array", "items": {"type": "string"}},
        "limitations": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "executive_summary",
        "overall_posture",
        "findings",
        "recommendations",
        "limitations",
    ],
}


def _load_prompt(prompt_id: str) -> tuple[str, str]:
    text = (PROMPT_DIR / f"{prompt_id}.txt").read_text(encoding="utf-8")
    try:
        system_part, user_part = text.split("---USER---", 1)
        system = system_part.split("---SYSTEM---", 1)[1].strip()
    except (IndexError, ValueError) as exc:
        raise RuntimeError(f"Prompt {prompt_id} has invalid section markers") from exc
    return system, user_part.strip()


def _render(template: str, **values: object) -> str:
    rendered = template
    for key, value in values.items():
        rendered = rendered.replace("{" + key + "}", str(value))
    return rendered


def _call_structured(
    client: OpenAI,
    *,
    model: str,
    system: str,
    user: str,
    schema_name: str,
    schema: dict[str, Any],
) -> dict[str, Any]:
    response = client.responses.create(
        model=model,
        instructions=system,
        input=user,
        reasoning={"effort": "medium"},
        text={
            "format": {
                "type": "json_schema",
                "name": schema_name,
                "strict": True,
                "schema": schema,
            }
        },
    )
    if not response.output_text:
        raise RuntimeError("The model returned no structured output")
    return json.loads(response.output_text)


def _finding_from_dict(item: dict[str, Any], valid_evidence: set[str]) -> Finding | None:
    cited = [str(value) for value in item.get("evidence_ids", []) if str(value) in valid_evidence]
    if not cited:
        return None
    try:
        return Finding(
            finding_id=str(item["finding_id"])[:50],
            title=str(item["title"])[:160],
            observation=str(item["observation"])[:1200],
            interpretation=str(item["interpretation"])[:1200],
            severity=item["severity"],
            confidence=item["confidence"],
            evidence_ids=cited,
            recommended_verification=str(item["recommended_verification"])[:1000],
            limitations=str(item["limitations"])[:1000],
        )
    except (KeyError, TypeError, ValueError):
        return None


def run_prompt_workflow(
    target: Target,
    evidence: list[Evidence],
    rule_findings: list[Finding],
    *,
    api_key: str | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    """Run the two final prompts and reject any finding without valid evidence IDs."""
    resolved_key = api_key or os.getenv("OPENAI_API_KEY")
    if not resolved_key:
        raise RuntimeError("OPENAI_API_KEY is not configured")
    resolved_model = model or os.getenv("OPENAI_MODEL", "gpt-6.2-sol")
    client = OpenAI(api_key=resolved_key, timeout=45.0, max_retries=1)

    evidence_json = json.dumps([item.to_dict() for item in evidence], ensure_ascii=False, indent=2)
    rules_json = json.dumps([item.to_dict() for item in rule_findings], ensure_ascii=False, indent=2)

    system_1, template_1 = _load_prompt("P1_evidence_analyzer")
    analysis = _call_structured(
        client,
        model=resolved_model,
        system=system_1,
        user=_render(
            template_1,
            target=target.canonical,
            target_type=target.target_type,
            evidence_json=evidence_json,
            rule_findings_json=rules_json,
        ),
        schema_name="osint_evidence_analysis",
        schema=ANALYSIS_SCHEMA,
    )

    system_2, template_2 = _load_prompt("P2_report_verifier")
    report = _call_structured(
        client,
        model=resolved_model,
        system=system_2,
        user=_render(
            template_2,
            target=target.canonical,
            target_type=target.target_type,
            evidence_json=evidence_json,
            draft_analysis_json=json.dumps(analysis, ensure_ascii=False, indent=2),
        ),
        schema_name="verified_osint_report",
        schema=REPORT_SCHEMA,
    )

    valid_evidence = {item.evidence_id for item in evidence}
    parsed_findings = [
        parsed
        for item in report.get("findings", [])
        if isinstance(item, dict)
        and (parsed := _finding_from_dict(item, valid_evidence)) is not None
    ]
    if not parsed_findings:
        raise RuntimeError("The model returned no findings with valid evidence citations")

    report["findings"] = parsed_findings
    report["model"] = resolved_model
    return report

