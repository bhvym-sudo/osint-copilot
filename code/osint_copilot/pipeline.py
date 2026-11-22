from __future__ import annotations

import json
from pathlib import Path

from .collectors import CollectorOutput, collect_all
from .llm import run_prompt_workflow
from .models import AnalysisResult, CollectionIssue, Evidence
from .rules import apply_rules
from .validation import validate_target


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _load_demo_fixture(target_name: str) -> CollectorOutput:
    fixture_name = target_name.replace(".", "_").replace(":", "_") + ".json"
    path = PROJECT_ROOT / "test-data" / "fixtures" / fixture_name
    if not path.exists():
        raise ValueError(f"No reproducible demo fixture exists for {target_name}.")
    payload = json.loads(path.read_text(encoding="utf-8"))
    return CollectorOutput(
        evidence=[Evidence(**item) for item in payload.get("evidence", [])],
        issues=[CollectionIssue(**item) for item in payload.get("collection_issues", [])],
    )


def _fallback_summary(target_name: str, evidence_count: int, findings_count: int) -> str:
    return (
        f"OSINT Copilot collected {evidence_count} evidence records for {target_name} "
        f"and produced {findings_count} evidence-linked finding(s). Findings describe "
        "observable public data and do not confirm exploitation or ownership."
    )


def analyze_target(
    value: str,
    *,
    use_ai: bool = True,
    api_key: str | None = None,
    model: str | None = None,
    demo_mode: bool = False,
) -> AnalysisResult:
    target = validate_target(value, allow_non_public=demo_mode)
    collected = _load_demo_fixture(target.canonical) if demo_mode else collect_all(target)
    rule_findings = apply_rules(target, collected.evidence)

    meaningful = [finding for finding in rule_findings if finding.severity != "informational"]
    result = AnalysisResult(
        target=target,
        evidence=collected.evidence,
        collection_issues=collected.issues,
        findings=rule_findings,
        executive_summary=_fallback_summary(target.canonical, len(collected.evidence), len(rule_findings)),
        overall_posture="potential configuration gaps" if meaningful else "insufficient evidence",
        recommendations=[
            finding.recommended_verification for finding in rule_findings[:5]
        ],
        limitations=[
            "This prototype uses public DNS, RDAP, and Certificate Transparency data only.",
            "It does not scan ports, exploit systems, or prove that a hostname is currently active.",
            "Public-source coverage and freshness vary; absence of evidence is not evidence of safety.",
        ],
        analysis_mode="deterministic evidence report",
    )

    if use_ai:
        try:
            report = run_prompt_workflow(
                target,
                collected.evidence,
                rule_findings,
                api_key=api_key,
                model=model,
            )
            result.findings = report["findings"]
            result.executive_summary = str(report["executive_summary"])
            result.overall_posture = str(report["overall_posture"])
            result.recommendations = [str(item) for item in report["recommendations"]][:10]
            result.limitations = [str(item) for item in report["limitations"]][:10]
            result.analysis_mode = "two-prompt AI workflow"
            result.model = report["model"]
        except Exception as exc:
            result.collection_issues.append(
                CollectionIssue(
                    "AI analysis",
                    f"AI workflow unavailable; deterministic report used. {str(exc)[:240]}",
                )
            )
    return result

