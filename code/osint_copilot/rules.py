from __future__ import annotations

from datetime import datetime, timezone

from .models import Evidence, Finding, Target


def _by_id(evidence: list[Evidence]) -> dict[str, Evidence]:
    return {item.evidence_id: item for item in evidence}


def _values(item: Evidence | None) -> list[str]:
    if item is None or not isinstance(item.value, list):
        return []
    return [str(value) for value in item.value]


def apply_rules(target: Target, evidence: list[Evidence]) -> list[Finding]:
    index = _by_id(evidence)
    findings: list[Finding] = []

    if target.target_type == "domain":
        mx = index.get("DNS-MX-01")
        txt = index.get("DNS-TXT-01")
        dmarc = index.get("DNS-DMARC-01")
        ns = index.get("DNS-NS-01")
        ct = index.get("CT-01")

        if _values(mx) and dmarc and dmarc.status == "no_answer":
            findings.append(
                Finding(
                    "MAIL-001",
                    "No DMARC record observed",
                    "The domain publishes MX records, but the public DNS query returned no DMARC TXT record.",
                    "This may reduce protection against direct domain spoofing; policy effectiveness still depends on SPF/DKIM alignment and mail configuration.",
                    "medium",
                    "high",
                    ["DNS-MX-01", "DNS-DMARC-01"],
                    "Confirm the result with the authoritative DNS provider and review the organization's intended mail policy.",
                    "A single public lookup cannot prove that every resolver sees the same state.",
                )
            )

        dmarc_values = [value.lower().strip('"') for value in _values(dmarc)]
        if _values(mx) and any(
            "v=dmarc1" in value and "p=none" in {part.strip() for part in value.split(";")}
            for value in dmarc_values
        ):
            findings.append(
                Finding(
                    "MAIL-003",
                    "DMARC policy is monitoring only",
                    "MX records were observed and the domain's DMARC TXT record declares p=none.",
                    "A monitoring-only policy does not request receivers to quarantine or reject mail that fails DMARC alignment; this does not prove spoofing or delivery behavior.",
                    "low",
                    "high",
                    ["DNS-MX-01", "DNS-DMARC-01"],
                    "Ask the domain owner whether p=none is intentional and review aggregate reports before considering enforcement.",
                    "Receiver handling varies and this check does not test actual mail delivery or DKIM alignment.",
                )
            )

        spf_present = any("v=spf1" in value.lower() for value in _values(txt))
        if _values(mx) and txt and txt.status != "collector_error" and not spf_present:
            findings.append(
                Finding(
                    "MAIL-002",
                    "No SPF policy observed at the root domain",
                    "MX records were observed, but none of the retrieved root TXT values contained an SPF policy.",
                    "The sending-domain authorization policy may be absent or hosted under a different design that requires manual review.",
                    "low",
                    "medium",
                    ["DNS-MX-01", "DNS-TXT-01"],
                    "Verify authoritative TXT records and confirm the legitimate outbound-mail architecture.",
                    "SPF absence alone is not a vulnerability and does not show that spoofing succeeded.",
                )
            )

        if ns and ns.status == "observed" and len(_values(ns)) == 1:
            findings.append(
                Finding(
                    "DNS-001",
                    "Only one authoritative nameserver observed",
                    "The DNS response contained one NS record.",
                    "A single authoritative nameserver may represent a resilience concern if no hidden redundancy exists.",
                    "low",
                    "medium",
                    ["DNS-NS-01"],
                    "Confirm the authoritative zone and provider redundancy from a second network location.",
                    "The lookup does not reveal unlisted backend redundancy or anycast deployment.",
                )
            )

        subfinder = index.get("SUBFINDER-01")
        hostnames = sorted(set(_values(ct) + _values(subfinder)))
        interesting = [
            name
            for name in hostnames
            if any(label in name.split(".") for label in ("dev", "test", "staging", "admin", "vpn"))
        ][:20]
        if interesting:
            findings.append(
                Finding(
                    "ASSET-001",
                    "Environment-related hostnames reported by passive sources",
                    f"Passive public sources reported: {', '.join(interesting)}.",
                    "These names may help an authorized owner review asset inventory; their names alone do not prove that systems are live or vulnerable.",
                    "informational",
                    "high",
                    [evidence_id for evidence_id, item in (("CT-01", ct), ("SUBFINDER-01", subfinder))
                     if set(interesting) & set(_values(item))],
                    "Validate ownership and current DNS resolution before any deeper, authorized assessment.",
                    "Passive-source names may be historical, third-party, or no longer in use.",
                )
            )

        rdap = index.get("RDAP-01")
        if rdap and isinstance(rdap.value, dict):
            expiration = rdap.value.get("events", {}).get("expiration")
            if expiration:
                try:
                    expiry = datetime.fromisoformat(str(expiration).replace("Z", "+00:00"))
                    days = (expiry - datetime.now(timezone.utc)).days
                    if 0 <= days <= 30:
                        findings.append(
                            Finding(
                                "REG-001",
                                "Domain registration expiration is approaching",
                                f"RDAP reported an expiration date approximately {days} days away.",
                                "An unintended registration lapse could affect availability or control of the domain.",
                                "medium",
                                "medium",
                                ["RDAP-01"],
                                "Confirm auto-renewal and the authoritative registrar record.",
                                "RDAP dates can be registry-specific and may not reflect renewal grace periods.",
                            )
                        )
                except (TypeError, ValueError):
                    pass

    if not findings:
        evidence_ids = [item.evidence_id for item in evidence if item.status == "observed" and item.value][:3]
        if not evidence_ids:
            return []
        findings.append(
            Finding(
                "INFO-001",
                "No specific configuration issue flagged",
                "The available evidence did not trigger the prototype's limited configuration checks; review the recon snapshot for observed records.",
                "This finding describes the rule coverage only and does not establish that the target is secure.",
                "informational",
                "high",
                evidence_ids,
                "Review the evidence and perform additional testing only with authorization.",
                "The prototype does not scan ports, test vulnerabilities, or establish ownership of related assets.",
            )
        )
    return findings

