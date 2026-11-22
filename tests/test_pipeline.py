from __future__ import annotations

from osint_copilot.pipeline import analyze_target
from osint_copilot.reporting import result_to_json, result_to_markdown


def test_demo_pipeline_is_reproducible_and_exportable() -> None:
    result = analyze_target("example.com", use_ai=False, demo_mode=True)
    assert len(result.evidence) == 10
    assert result.findings
    assert result.analysis_mode == "deterministic evidence report"
    assert '"evidence"' in result_to_json(result)
    assert "# OSINT Copilot Intelligence Report" in result_to_markdown(result)


def test_demo_pipeline_does_not_claim_a_vulnerability() -> None:
    result = analyze_target("example.com", use_ai=False, demo_mode=True)
    combined = " ".join(
        [finding.observation + " " + finding.interpretation for finding in result.findings]
    ).lower()
    assert "confirmed vulnerability" not in combined

