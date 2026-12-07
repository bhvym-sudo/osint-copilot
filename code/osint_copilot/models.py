from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal


TargetType = Literal["domain", "ip"]
Severity = Literal["informational", "low", "medium", "high", "critical"]
Confidence = Literal["low", "medium", "high"]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass(frozen=True)
class Target:
    original: str
    canonical: str
    target_type: TargetType


@dataclass
class Evidence:
    evidence_id: str
    category: str
    label: str
    value: Any
    source: str
    collected_at: str = field(default_factory=utc_now)
    status: str = "observed"
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CollectionIssue:
    collector: str
    message: str
    recoverable: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Finding:
    finding_id: str
    title: str
    observation: str
    interpretation: str
    severity: Severity
    confidence: Confidence
    evidence_ids: list[str]
    recommended_verification: str
    limitations: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AnalysisResult:
    target: Target
    evidence: list[Evidence]
    collection_issues: list[CollectionIssue]
    findings: list[Finding]
    executive_summary: str
    overall_posture: str
    recommendations: list[str]
    limitations: list[str]
    recon_snapshot: list[dict] = field(default_factory=list)
    generated_at: str = field(default_factory=utc_now)
    analysis_mode: str = "deterministic"
    model: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "target": asdict(self.target),
            "evidence": [item.to_dict() for item in self.evidence],
            "collection_issues": [item.to_dict() for item in self.collection_issues],
            "findings": [item.to_dict() for item in self.findings],
            "executive_summary": self.executive_summary,
            "overall_posture": self.overall_posture,
            "recommendations": self.recommendations,
            "limitations": self.limitations,
            "recon_snapshot": self.recon_snapshot,
            "generated_at": self.generated_at,
            "analysis_mode": self.analysis_mode,
            "model": self.model,
        }

