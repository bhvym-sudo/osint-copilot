from __future__ import annotations

import json
import subprocess

from osint_copilot import codex_cli
from osint_copilot.pipeline import analyze_target


def test_codex_exec_uses_schema_and_excludes_api_keys(tmp_path, monkeypatch):
    seen = {}

    def fake_run(command, **kwargs):
        seen["command"] = command
        seen["kwargs"] = kwargs
        return subprocess.CompletedProcess(command, 0, '{"ok": true}', "")

    monkeypatch.setenv("OPENAI_API_KEY", "must-not-reach-codex")
    monkeypatch.setenv("CODEX_API_KEY", "must-not-reach-codex")
    monkeypatch.setattr(codex_cli.subprocess, "run", fake_run)
    result = codex_cli._call_codex(
        workdir=tmp_path, stage="test", system="Only use evidence.",
        user="Evidence: public DNS", schema={"type": "object"},
    )

    assert result == {"ok": True}
    assert seen["command"][:2] == ["codex", "exec"]
    assert "--sandbox" in seen["command"] and "read-only" in seen["command"]
    assert "--output-schema" in seen["command"]
    assert json.loads((tmp_path / "test_schema.json").read_text()) == {"type": "object"}
    assert "Only use evidence." in seen["kwargs"]["input"]
    assert "Evidence: public DNS" in seen["kwargs"]["input"]
    assert "OPENAI_API_KEY" not in seen["kwargs"]["env"]
    assert "CODEX_API_KEY" not in seen["kwargs"]["env"]


def test_pipeline_selects_codex_backend(monkeypatch):
    called = []

    def fake_workflow(target, evidence, rule_findings):
        called.append(target.canonical)
        return {
            "findings": rule_findings,
            "executive_summary": "Evidence-based summary.",
            "overall_posture": "informational observations",
            "recommendations": ["Review public records."],
            "limitations": ["Passive sources only."],
            "model": "Codex CLI (ChatGPT sign-in)",
        }

    monkeypatch.setattr("osint_copilot.pipeline.run_codex_workflow", fake_workflow)
    result = analyze_target("example.com", demo_mode=True, ai_backend="codex")
    assert called == ["example.com"]
    assert result.analysis_mode == "two-prompt AI workflow (codex)"
    assert result.executive_summary == "Evidence-based summary."


def test_empty_ai_recommendations_use_finding_verification(monkeypatch):
    def fake_workflow(target, evidence, rule_findings):
        return {
            "findings": rule_findings,
            "executive_summary": "Evidence-based summary.",
            "overall_posture": "informational observations",
            "recommendations": [],
            "limitations": ["Passive sources only."],
            "model": "Codex CLI (ChatGPT sign-in)",
        }

    monkeypatch.setattr("osint_copilot.pipeline.run_codex_workflow", fake_workflow)
    result = analyze_target("example.com", demo_mode=True, ai_backend="codex")
    assert result.recommendations
    assert result.recommendations[0] == result.findings[0].recommended_verification
