from __future__ import annotations

from osint_copilot.models import Evidence, Target
from osint_copilot.rules import apply_rules


def evidence(evidence_id: str, value, status: str = "observed") -> Evidence:
    return Evidence(evidence_id, "test", evidence_id, value, "unit-test", status=status)


def test_mail_domain_without_dmarc_or_spf_is_flagged_cautiously() -> None:
    target = Target("mail.test", "mail.test", "domain")
    findings = apply_rules(
        target,
        [
            evidence("DNS-MX-01", ["10 mail.mail.test."]),
            evidence("DNS-TXT-01", ["google-site-verification=value"]),
            evidence("DNS-DMARC-01", [], "no_answer"),
            evidence("DNS-NS-01", ["ns1.example.net.", "ns2.example.net."]),
        ],
    )
    ids = {finding.finding_id for finding in findings}
    assert {"MAIL-001", "MAIL-002"}.issubset(ids)
    assert all("vulnerability" not in finding.observation.lower() for finding in findings)


def test_environment_name_is_informational_not_vulnerability() -> None:
    target = Target("example.com", "example.com", "domain")
    findings = apply_rules(target, [evidence("CT-01", ["dev.example.com"])])
    assert findings[0].finding_id == "ASSET-001"
    assert findings[0].severity == "informational"
    assert "do not prove" in findings[0].interpretation


def test_no_trigger_returns_explicit_coverage_finding() -> None:
    target = Target("8.8.8.8", "8.8.8.8", "ip")
    findings = apply_rules(target, [evidence("RDAP-01", {"name": "GOOGLE"})])
    assert len(findings) == 1
    assert findings[0].finding_id == "INFO-001"


def test_monitoring_only_dmarc_is_flagged_without_claiming_spoofing() -> None:
    target = Target("example.com", "example.com", "domain")
    findings = apply_rules(target, [
        evidence("DNS-MX-01", ["10 mail.example.com"]),
        evidence("DNS-DMARC-01", ['"v=DMARC1; p=none"']),
        evidence("DNS-TXT-01", ['"v=spf1 -all"']),
    ])
    finding = next(item for item in findings if item.finding_id == "MAIL-003")
    assert finding.evidence_ids == ["DNS-MX-01", "DNS-DMARC-01"]
    assert "does not prove spoofing" in finding.interpretation


def test_subfinder_environment_name_cites_subfinder() -> None:
    target = Target("example.com", "example.com", "domain")
    findings = apply_rules(target, [evidence("SUBFINDER-01", ["test.example.com"])])
    assert findings[0].finding_id == "ASSET-001"
    assert findings[0].evidence_ids == ["SUBFINDER-01"]


def test_failed_collection_does_not_produce_a_fake_finding() -> None:
    target = Target("example.com", "example.com", "domain")
    assert apply_rules(target, [evidence("DNS-A-01", [], "collector_error")]) == []

