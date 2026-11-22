from __future__ import annotations

import concurrent.futures
import json
from dataclasses import dataclass, field
from typing import Callable

import dns.exception
import dns.reversename
import dns.resolver
import requests

from .models import CollectionIssue, Evidence, Target


USER_AGENT = "OSINT-Copilot/0.1 (educational passive research prototype)"


@dataclass
class CollectorOutput:
    evidence: list[Evidence] = field(default_factory=list)
    issues: list[CollectionIssue] = field(default_factory=list)


def _safe_text(value: object, limit: int = 1000) -> str:
    text = str(value).replace("\x00", "").strip()
    return text[:limit]


def collect_dns(target: Target) -> CollectorOutput:
    output = CollectorOutput()
    resolver = dns.resolver.Resolver(configure=True)
    resolver.timeout = 2.5
    resolver.lifetime = 4.0

    if target.target_type == "ip":
        try:
            reverse_name = dns.reversename.from_address(target.canonical)
            answers = resolver.resolve(reverse_name, "PTR")
            values = sorted({_safe_text(answer).rstrip(".") for answer in answers})
            output.evidence.append(
                Evidence("DNS-PTR-01", "dns", "PTR records", values, "Public DNS resolver")
            )
        except (dns.exception.DNSException, ValueError) as exc:
            output.evidence.append(
                Evidence(
                    "DNS-PTR-01",
                    "dns",
                    "PTR records",
                    [],
                    "Public DNS resolver",
                    status="no_answer",
                    notes=_safe_text(exc, 200),
                )
            )
        return output

    queries = [
        ("A", target.canonical, "DNS-A-01"),
        ("AAAA", target.canonical, "DNS-AAAA-01"),
        ("MX", target.canonical, "DNS-MX-01"),
        ("NS", target.canonical, "DNS-NS-01"),
        ("CNAME", target.canonical, "DNS-CNAME-01"),
        ("CAA", target.canonical, "DNS-CAA-01"),
        ("TXT", target.canonical, "DNS-TXT-01"),
        ("TXT", f"_dmarc.{target.canonical}", "DNS-DMARC-01"),
    ]
    for record_type, name, evidence_id in queries:
        values: list[str] = []
        status = "observed"
        notes = ""
        try:
            answers = resolver.resolve(name, record_type, search=False)
            values = sorted({_safe_text(answer) for answer in answers})[:100]
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
            status = "no_answer"
        except dns.resolver.NoNameservers as exc:
            status = "collector_error"
            notes = _safe_text(exc, 200)
        except dns.exception.Timeout:
            status = "collector_error"
            notes = "DNS lookup timed out"
        except dns.exception.DNSException as exc:
            status = "collector_error"
            notes = _safe_text(exc, 200)

        output.evidence.append(
            Evidence(
                evidence_id,
                "dns",
                f"{record_type} records for {name}",
                values,
                "Public DNS resolver",
                status=status,
                notes=notes,
            )
        )
    return output


def _rdap_summary(payload: dict) -> dict:
    events = {
        item.get("eventAction", "unknown"): item.get("eventDate")
        for item in payload.get("events", [])
        if isinstance(item, dict) and item.get("eventDate")
    }
    nameservers = [
        item.get("ldhName")
        for item in payload.get("nameservers", [])
        if isinstance(item, dict) and item.get("ldhName")
    ]
    entities = []
    for entity in payload.get("entities", []):
        if not isinstance(entity, dict):
            continue
        entities.append(
            {
                "handle": entity.get("handle"),
                "roles": entity.get("roles", []),
            }
        )
    return {
        "handle": payload.get("handle"),
        "name": payload.get("name") or payload.get("ldhName"),
        "objectClassName": payload.get("objectClassName"),
        "status": payload.get("status", []),
        "events": events,
        "nameservers": nameservers[:20],
        "entities": entities[:20],
        "startAddress": payload.get("startAddress"),
        "endAddress": payload.get("endAddress"),
        "country": payload.get("country"),
        "port43": payload.get("port43"),
    }


def collect_rdap(target: Target) -> CollectorOutput:
    output = CollectorOutput()
    kind = "domain" if target.target_type == "domain" else "ip"
    url = f"https://rdap.org/{kind}/{target.canonical}"
    try:
        response = requests.get(
            url,
            headers={"Accept": "application/rdap+json, application/json", "User-Agent": USER_AGENT},
            timeout=(3.0, 8.0),
            allow_redirects=True,
        )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError("RDAP response was not an object")
        output.evidence.append(
            Evidence(
                "RDAP-01",
                "registration",
                "RDAP registration summary",
                _rdap_summary(payload),
                response.url,
            )
        )
    except (requests.RequestException, json.JSONDecodeError, ValueError) as exc:
        output.issues.append(CollectionIssue("RDAP", _safe_text(exc, 300)))
    return output


def collect_certificate_transparency(target: Target) -> CollectorOutput:
    output = CollectorOutput()
    if target.target_type != "domain":
        return output
    url = "https://crt.sh/"
    try:
        response = requests.get(
            url,
            params={"q": f"%.{target.canonical}", "output": "json"},
            headers={"Accept": "application/json", "User-Agent": USER_AGENT},
            timeout=(3.0, 10.0),
        )
        response.raise_for_status()
        rows = response.json()
        names: set[str] = set()
        if isinstance(rows, list):
            for row in rows[:1000]:
                if not isinstance(row, dict):
                    continue
                for name in str(row.get("name_value", "")).splitlines():
                    clean = name.strip().lower().lstrip("*.")
                    if clean == target.canonical or clean.endswith(f".{target.canonical}"):
                        names.add(clean)
        output.evidence.append(
            Evidence(
                "CT-01",
                "certificate_transparency",
                "Hostnames observed in Certificate Transparency",
                sorted(names)[:200],
                "https://crt.sh/",
                notes="Historical certificate observations; current ownership or exposure is not proven.",
            )
        )
    except (requests.RequestException, json.JSONDecodeError, ValueError) as exc:
        output.issues.append(CollectionIssue("Certificate Transparency", _safe_text(exc, 300)))
    return output


def collect_all(target: Target) -> CollectorOutput:
    combined = CollectorOutput()
    collectors: list[Callable[[Target], CollectorOutput]] = [collect_dns, collect_rdap]
    if target.target_type == "domain":
        collectors.append(collect_certificate_transparency)

    with concurrent.futures.ThreadPoolExecutor(max_workers=len(collectors)) as executor:
        futures = [executor.submit(collector, target) for collector in collectors]
        for future in concurrent.futures.as_completed(futures):
            try:
                result = future.result()
                combined.evidence.extend(result.evidence)
                combined.issues.extend(result.issues)
            except Exception as exc:  # collector isolation is deliberate
                combined.issues.append(CollectionIssue("Unknown collector", _safe_text(exc, 300)))

    combined.evidence.sort(key=lambda item: item.evidence_id)
    return combined

