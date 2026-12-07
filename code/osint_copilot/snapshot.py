"""Turn raw passive evidence into a compact, cited recon overview."""

from __future__ import annotations

from .models import Evidence, Target


def _values(item: Evidence | None) -> list[str]:
    if not item or item.status != "observed" or not isinstance(item.value, list):
        return []
    return [str(value).strip().strip('"') for value in item.value if str(value).strip()]


def build_recon_snapshot(target: Target, evidence: list[Evidence]) -> list[dict]:
    index = {item.evidence_id: item for item in evidence}
    observations: list[dict] = []

    def add(title: str, detail: str, ids: list[str]) -> None:
        observations.append({"title": title, "detail": detail, "evidence_ids": ids})

    if target.target_type == "domain":
        addresses = [(kind, _values(index.get(f"DNS-{kind}-01"))) for kind in ("A", "AAAA")]
        address_parts = [f"{kind}: {', '.join(values[:4])}" for kind, values in addresses if values]
        if address_parts:
            add("DNS addresses", "; ".join(address_parts),
                [f"DNS-{kind}-01" for kind, values in addresses if values])
        ns = _values(index.get("DNS-NS-01"))
        if ns:
            add("Nameservers", ", ".join(ns[:6]), ["DNS-NS-01"])

        mx = _values(index.get("DNS-MX-01"))
        spf = [value for value in _values(index.get("DNS-TXT-01")) if "v=spf1" in value.lower()]
        dmarc = [value for value in _values(index.get("DNS-DMARC-01")) if "v=dmarc1" in value.lower()]
        mail = []
        ids = []
        if mx:
            mail.append(f"MX: {', '.join(mx[:3])}")
            ids.append("DNS-MX-01")
        if spf:
            mail.append(f"SPF: {spf[0][:140]}")
            ids.append("DNS-TXT-01")
        if dmarc:
            mail.append(f"DMARC: {dmarc[0][:140]}")
            ids.append("DNS-DMARC-01")
        if mail:
            add("Mail records", "; ".join(mail), ids)

        for evidence_id, title in (("CT-01", "Certificate history"),
                                   ("SUBFINDER-01", "Passive subdomains")):
            values = _values(index.get(evidence_id))
            if values:
                add(title, f"{len(values)} name(s): {', '.join(values[:12])}"
                    + (" …" if len(values) > 12 else ""), [evidence_id])
    else:
        ptr = _values(index.get("DNS-PTR-01"))
        if ptr:
            add("Reverse DNS", ", ".join(ptr[:6]), ["DNS-PTR-01"])

    rdap = index.get("RDAP-01")
    if rdap and rdap.status == "observed" and isinstance(rdap.value, dict):
        details = []
        for key, label in (("name", "Name"), ("country", "Country"), ("handle", "Handle")):
            if rdap.value.get(key):
                details.append(f"{label}: {rdap.value[key]}")
        expiration = rdap.value.get("events", {}).get("expiration")
        if expiration:
            details.append(f"Expiry: {expiration}")
        if details:
            add("RDAP registration", "; ".join(details), ["RDAP-01"])

    whois = index.get("WHOIS-01")
    if whois and whois.status == "observed" and isinstance(whois.value, dict):
        details = []
        for key in ("registrar", "org", "organization", "netname", "country", "expiration date", "registry expiry date"):
            values = whois.value.get(key, [])
            if values:
                details.append(f"{key.title()}: {str(values[0])[:120]}")
        if details:
            add("WHOIS registration", "; ".join(details[:4]), ["WHOIS-01"])

    return observations
