from __future__ import annotations

import json
from pathlib import Path

from .collectors import CollectorOutput, collect_all
from .codex_cli import run_codex_workflow
from .llm import run_prompt_workflow
from .models import AnalysisResult, CollectionIssue, Evidence, Finding
from .rules import apply_rules
from .snapshot import build_recon_snapshot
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


def _fallback_summary(target_name: str, snapshot: list[dict], meaningful: list[Finding]) -> str:
    if not snapshot:
        return f"No concrete public-source observations were available for {target_name}. Check collection issues and source coverage."
    highlights = "; ".join(
        f"{item['title']}: {item['detail'][:125]} [{', '.join(item['evidence_ids'])}]"
        for item in snapshot[:2]
    )
    conclusion = (
        f"Potential condition to verify: {meaningful[0].title} [{', '.join(meaningful[0].evidence_ids)}]."
        if meaningful else "No specific configuration issue was flagged by the limited rules."
    )
    return f"For {target_name}, observed {highlights}. {conclusion}"


def _recommendations(snapshot: list[dict], issues: list[CollectionIssue], findings: list[Finding]) -> list[str]:
    titles = {item["title"] for item in snapshot}
    recommendations = [item.recommended_verification for item in findings if item.severity != "informational"]
    if "Passive subdomains" in titles or "Certificate history" in titles:
        recommendations.append("Verify ownership and current DNS for discovered names before treating them as active assets.")
    if "Mail records" in titles:
        recommendations.append("Compare observed SPF and DMARC records with the domain owner's intended mail policy.")
    if issues:
        recommendations.append("Retry failed or unavailable sources before relying on this inventory as complete.")
    if not recommendations:
        recommendations.append("Review the cited records and validate scope before any deeper assessment.")
    return list(dict.fromkeys(recommendations))[:5]


def _ai_failure_message(exc: Exception, backend: str) -> str:
    detail = str(exc)
    if "credit_balance_exhausted" in detail:
        return "OpenAI project credit balance is exhausted. Add credits to the API project and retry."
    if "invalid_api_key" in detail or "Error code: 401" in detail:
        return "OpenAI rejected the API key. Check the project key in .env."
    if "model_not_found" in detail or "Error code: 404" in detail:
        return "The configured OpenAI model is unavailable to this API project. Check OPENAI_MODEL."
    if backend == "codex":
        return f"Codex CLI failed: {str(exc)[:180]}"
    return f"OpenAI request failed: {type(exc).__name__}. Review API access and retry."


def analyze_target(
    value: str,
    *,
    use_ai: bool = True,
    api_key: str | None = None,
    model: str | None = None,
    demo_mode: bool = False,
    ai_backend: str = "api",
) -> AnalysisResult:
    if ai_backend not in {"api", "codex", "none"}:
        raise ValueError("AI backend must be api, codex, or none")
    target = validate_target(value, allow_non_public=demo_mode)
    collected = _load_demo_fixture(target.canonical) if demo_mode else collect_all(target)
    rule_findings = apply_rules(target, collected.evidence)
    snapshot = build_recon_snapshot(target, collected.evidence)

    meaningful = [finding for finding in rule_findings if finding.severity != "informational"]
    result = AnalysisResult(
        target=target,
        evidence=collected.evidence,
        collection_issues=collected.issues,
        findings=rule_findings,
        executive_summary=_fallback_summary(target.canonical, snapshot, meaningful),
        overall_posture=(
            "potential configuration gaps" if meaningful else
            "informational observations" if snapshot else "insufficient evidence"
        ),
        recommendations=_recommendations(snapshot, collected.issues, rule_findings),
        limitations=[
            "Coverage uses public DNS, RDAP, Certificate Transparency and optional local subfinder/WHOIS data.",
            "It does not scan ports, exploit systems, or prove that a hostname is currently active.",
            "Public-source coverage and freshness vary; absence of evidence is not evidence of safety.",
        ],
        analysis_mode="deterministic evidence report",
        recon_snapshot=snapshot,
    )

    if use_ai and ai_backend != "none":
        try:
            if ai_backend == "codex":
                report = run_codex_workflow(target, collected.evidence, rule_findings)
            else:
                report = run_prompt_workflow(
                    target, collected.evidence, rule_findings, api_key=api_key, model=model,
                )
            result.findings = report["findings"]
            result.executive_summary = str(report["executive_summary"])
            result.overall_posture = str(report["overall_posture"])
            recommendations = [str(item).strip() for item in report["recommendations"] if str(item).strip()]
            if not recommendations:
                recommendations = [
                    finding.recommended_verification
                    for finding in result.findings
                    if finding.recommended_verification.strip()
                ]
            result.recommendations = list(dict.fromkeys(recommendations))[:10] or _recommendations(
                snapshot, collected.issues, result.findings
            )
            result.limitations = [str(item) for item in report["limitations"]][:10]
            result.analysis_mode = f"two-prompt AI workflow ({ai_backend})"
            result.model = report["model"]
        except Exception as exc:
            result.collection_issues.append(
                CollectionIssue(
                    "AI analysis",
                    f"AI workflow unavailable; deterministic report used. {_ai_failure_message(exc, ai_backend)}",
                )
            )
    return result

