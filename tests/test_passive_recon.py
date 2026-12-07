from __future__ import annotations

from subprocess import CompletedProcess

from osint_copilot.collectors import collect_subfinder, collect_whois
from osint_copilot.models import Evidence, Target
from osint_copilot.snapshot import build_recon_snapshot


def test_subfinder_filters_out_of_scope_names(monkeypatch) -> None:
    target = Target("example.com", "example.com", "domain")
    monkeypatch.setattr("osint_copilot.collectors.shutil.which", lambda name: "/usr/bin/subfinder")

    def fake_run(args, **kwargs):
        assert args[1:3] == ["-d", "example.com"]
        assert "-active" not in args
        return CompletedProcess(args, 0, "www.example.com\nelsewhere.com\ndev.example.com\n", "")

    monkeypatch.setattr("osint_copilot.collectors.subprocess.run", fake_run)
    result = collect_subfinder(target)
    assert result.evidence[0].value == ["dev.example.com", "www.example.com"]
    assert not result.issues


def test_subfinder_missing_binary_is_a_recoverable_issue(monkeypatch) -> None:
    monkeypatch.setattr("osint_copilot.collectors.shutil.which", lambda name: None)
    result = collect_subfinder(Target("example.com", "example.com", "domain"))
    assert not result.evidence
    assert result.issues[0].collector == "subfinder"


def test_whois_keeps_only_selected_fields(monkeypatch) -> None:
    target = Target("example.com", "example.com", "domain")
    monkeypatch.setattr("osint_copilot.collectors.shutil.which", lambda name: "/usr/bin/whois")
    monkeypatch.setattr(
        "osint_copilot.collectors.subprocess.run",
        lambda args, **kwargs: CompletedProcess(
            args, 0, "Registrar: Example Registrar\nName Server: ns1.example.net\nPrivacy: private\n", ""
        ),
    )
    result = collect_whois(target)
    assert result.evidence[0].value == {
        "registrar": ["Example Registrar"], "name server": ["ns1.example.net"]
    }


def test_snapshot_reports_values_with_exact_evidence_ids() -> None:
    target = Target("example.com", "example.com", "domain")
    evidence = [
        Evidence("DNS-A-01", "dns", "A", ["192.0.2.1"], "test"),
        Evidence("DNS-NS-01", "dns", "NS", ["ns1.example.net"], "test"),
        Evidence("SUBFINDER-01", "passive_subdomains", "names", ["dev.example.com"], "test"),
    ]
    snapshot = build_recon_snapshot(target, evidence)
    assert [item["title"] for item in snapshot] == ["DNS addresses", "Nameservers", "Passive subdomains"]
    assert snapshot[2]["evidence_ids"] == ["SUBFINDER-01"]
