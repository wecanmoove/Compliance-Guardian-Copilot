"""Policy comparison: check a document against an organizational policy template.

The default policy encodes common enterprise requirements. Each requirement is
matched against the document text; anything missing becomes a compliance gap.
"""
from __future__ import annotations

from dataclasses import dataclass

from .analyzer import RiskLevel


@dataclass
class PolicyRequirement:
    key: str
    title: str
    # Any one of these phrases satisfies the requirement.
    expected_phrases: list[str]
    severity_if_missing: RiskLevel
    guidance: str


@dataclass
class PolicyGap:
    requirement: PolicyRequirement
    present: bool


# Default organizational policy template. In a real deployment this would be
# loaded per-organization from SharePoint / a config store.
DEFAULT_POLICY: list[PolicyRequirement] = [
    PolicyRequirement(
        "liability_cap", "Limitation of Liability",
        ["limitation of liability", "liability cap", "aggregate liability", "liability shall not exceed"],
        RiskLevel.high,
        "Contracts must cap the organization's liability.",
    ),
    PolicyRequirement(
        "confidentiality", "Confidentiality / NDA",
        ["confidential", "confidentiality", "non-disclosure", "proprietary information"],
        RiskLevel.high,
        "A confidentiality obligation is required to protect company information.",
    ),
    PolicyRequirement(
        "data_protection", "Data Protection / GDPR",
        ["data processing", "data protection", "gdpr", "personal data", "data processing addendum", "dpa"],
        RiskLevel.high,
        "Agreements handling personal data must reference data-protection terms.",
    ),
    PolicyRequirement(
        "termination", "Termination Rights",
        ["termination", "terminate", "right to terminate"],
        RiskLevel.medium,
        "The organization must retain a clear right to terminate.",
    ),
    PolicyRequirement(
        "governing_law", "Governing Law",
        ["governing law", "jurisdiction", "shall be governed by"],
        RiskLevel.medium,
        "Governing law and jurisdiction must be specified.",
    ),
    PolicyRequirement(
        "indemnification", "Indemnification",
        ["indemnif", "hold harmless"],
        RiskLevel.medium,
        "Mutual indemnification protects against third-party claims.",
    ),
    PolicyRequirement(
        "insurance", "Insurance Requirements",
        ["insurance", "insured", "coverage of at least"],
        RiskLevel.medium,
        "Vendors should carry adequate insurance coverage.",
    ),
    PolicyRequirement(
        "audit_rights", "Audit & Compliance Rights",
        ["audit right", "right to audit", "audit", "compliance review"],
        RiskLevel.low,
        "Retain the right to audit the counterparty's compliance.",
    ),
    PolicyRequirement(
        "ip_ownership", "Intellectual Property Ownership",
        ["intellectual property", "ownership of", "work product", "ip rights"],
        RiskLevel.medium,
        "IP ownership of deliverables must be clearly defined.",
    ),
    PolicyRequirement(
        "sla", "Service Levels / SLA",
        ["service level", "sla", "uptime", "availability"],
        RiskLevel.low,
        "Service agreements should define measurable service levels.",
    ),
]


def compare_to_policy(text: str, policy: list[PolicyRequirement] | None = None) -> list[PolicyGap]:
    """Return one PolicyGap per requirement, marking present/absent."""
    policy = policy or DEFAULT_POLICY
    lower = text.lower()
    results: list[PolicyGap] = []
    for req in policy:
        present = any(phrase in lower for phrase in req.expected_phrases)
        results.append(PolicyGap(requirement=req, present=present))
    return results


def gap_summary(gaps: list[PolicyGap]) -> dict[str, int]:
    """Quick counts of met vs missing requirements."""
    missing = [g for g in gaps if not g.present]
    return {
        "total": len(gaps),
        "met": len(gaps) - len(missing),
        "missing": len(missing),
        "compliance_pct": int(round(100 * (len(gaps) - len(missing)) / len(gaps))) if gaps else 100,
    }
