"""Rule-based compliance risk analysis engine.

Detects risky clauses in contract/policy text, classifies each finding by
severity, and produces an overall 0-100 risk score. This engine is fully
self-contained (no external services) and is also used as a fallback when no
Claude API key is configured.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum


class RiskLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


# Numeric weight used for scoring + ordering.
_LEVEL_WEIGHT = {
    RiskLevel.low: 1,
    RiskLevel.medium: 3,
    RiskLevel.high: 6,
    RiskLevel.critical: 10,
}

_LEVEL_ORDER = {
    RiskLevel.low: 0,
    RiskLevel.medium: 1,
    RiskLevel.high: 2,
    RiskLevel.critical: 3,
}


@dataclass
class Finding:
    keyword: str
    category: str
    level: RiskLevel
    description: str
    recommendation: str
    snippet: str = ""


@dataclass
class AnalysisResult:
    findings: list[Finding] = field(default_factory=list)
    overall_level: RiskLevel = RiskLevel.low
    score: int = 0  # 0 (safe) .. 100 (critical exposure)
    word_count: int = 0

    @property
    def counts(self) -> dict[str, int]:
        out = {lvl.value: 0 for lvl in RiskLevel}
        for f in self.findings:
            out[f.level.value] += 1
        return out


# keyword -> (level, category, description, recommendation)
_RISK_RULES: dict[str, tuple[RiskLevel, str, str, str]] = {
    "unlimited liability": (
        RiskLevel.critical, "Liability",
        "Uncapped financial exposure for the organization.",
        "Negotiate a liability cap tied to contract value (e.g. 12 months of fees).",
    ),
    "uncapped liability": (
        RiskLevel.critical, "Liability",
        "No ceiling on damages the organization may owe.",
        "Insist on an aggregate liability cap and carve-outs review.",
    ),
    "indemnify and hold harmless": (
        RiskLevel.high, "Indemnification",
        "Broad indemnification obligation may expose the organization to third-party claims.",
        "Make indemnity mutual and limit to direct, proven losses.",
    ),
    "perpetual license": (
        RiskLevel.high, "IP / Licensing",
        "Perpetual rights granted without revenue share or termination right.",
        "Add term limits, audit rights, or a revenue-share clause.",
    ),
    "assignment of intellectual property": (
        RiskLevel.high, "IP / Licensing",
        "IP ownership may transfer to the counterparty.",
        "Confirm whether work product/IP assignment is intended and acceptable.",
    ),
    "automatic renewal": (
        RiskLevel.medium, "Contract Term",
        "Contract renews automatically; renewal may be missed by procurement.",
        "Add a calendar reminder and require written opt-in for renewals.",
    ),
    "auto-renew": (
        RiskLevel.medium, "Contract Term",
        "Auto-renewal language present.",
        "Track the non-renewal notice window; prefer opt-in renewal.",
    ),
    "exclusive": (
        RiskLevel.medium, "Competition",
        "Exclusivity clause may restrict other vendor relationships.",
        "Scope exclusivity narrowly (territory/product) and time-box it.",
    ),
    "liquidated damages": (
        RiskLevel.high, "Financial",
        "Pre-agreed damages clause may result in significant penalties.",
        "Verify the amount is a reasonable estimate, not a penalty.",
    ),
    "termination for convenience": (
        RiskLevel.low, "Termination",
        "Either party may terminate without cause — worth tracking.",
        "Confirm notice period and any wind-down fees.",
    ),
    "non-compete": (
        RiskLevel.medium, "Employment",
        "Non-compete may restrict future hiring or partnerships.",
        "Check enforceability in the governing jurisdiction.",
    ),
    "force majeure": (
        RiskLevel.low, "Risk Allocation",
        "Force majeure clause present — verify scope and exclusions.",
        "Ensure pandemics/cyber events are addressed explicitly.",
    ),
    "governing law": (
        RiskLevel.low, "Jurisdiction",
        "Jurisdiction specified — ensure alignment with legal strategy.",
        "Confirm the venue is acceptable and enforceable.",
    ),
    "arbitration": (
        RiskLevel.medium, "Dispute Resolution",
        "Arbitration clause removes court recourse — review carefully.",
        "Decide whether binding arbitration is acceptable for this deal.",
    ),
    "confidentiality": (
        RiskLevel.low, "Privacy",
        "Confidentiality obligations present — verify duration and scope.",
        "Confirm survival period and definition of confidential information.",
    ),
    "data processing": (
        RiskLevel.high, "Privacy / GDPR",
        "Data processing terms detected — GDPR/CCPA compliance review required.",
        "Attach a Data Processing Addendum (DPA) and confirm sub-processors.",
    ),
    "personal data": (
        RiskLevel.high, "Privacy / GDPR",
        "Personal data handling present — DPA may be required.",
        "Map data flows and confirm lawful basis + retention limits.",
    ),
    "warranty disclaimer": (
        RiskLevel.medium, "Warranty",
        "Vendor disclaims implied warranties — verify fitness-for-purpose coverage.",
        "Negotiate express warranties for critical functionality.",
    ),
    "limitation of liability": (
        RiskLevel.medium, "Liability",
        "Liability cap present — ensure it is sufficient relative to contract value.",
        "Check the cap covers your realistic worst-case loss.",
    ),
    "as is": (
        RiskLevel.medium, "Warranty",
        '"As is" delivery shifts quality risk to the buyer.',
        "Request acceptance testing and remediation commitments.",
    ),
    "subcontract": (
        RiskLevel.low, "Vendor Management",
        "Subcontracting allowed — flow-down obligations should be confirmed.",
        "Require prior approval and flow-down of key terms to subcontractors.",
    ),
    "audit rights": (
        RiskLevel.low, "Compliance",
        "Audit rights referenced — confirm they are adequate.",
        "Ensure you retain the right to audit compliance and security.",
    ),
}


def _max_level(levels: list[RiskLevel]) -> RiskLevel:
    if not levels:
        return RiskLevel.low
    return max(levels, key=lambda lv: _LEVEL_ORDER[lv])


def _find_snippet(text: str, keyword: str, width: int = 90) -> str:
    """Return a short context snippet around the first match of keyword."""
    idx = text.lower().find(keyword.lower())
    if idx == -1:
        return ""
    start = max(0, idx - width)
    end = min(len(text), idx + len(keyword) + width)
    snippet = text[start:end].replace("\n", " ").strip()
    snippet = re.sub(r"\s+", " ", snippet)
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(text) else ""
    return f"{prefix}{snippet}{suffix}"


def analyze(text: str) -> AnalysisResult:
    """Analyze contract text and return findings, level, and 0-100 score."""
    lower = text.lower()
    findings: list[Finding] = []

    for keyword, (level, category, description, recommendation) in _RISK_RULES.items():
        if keyword in lower:
            findings.append(
                Finding(
                    keyword=keyword,
                    category=category,
                    level=level,
                    description=description,
                    recommendation=recommendation,
                    snippet=_find_snippet(text, keyword),
                )
            )

    # Sort most severe first.
    findings.sort(key=lambda f: _LEVEL_ORDER[f.level], reverse=True)

    overall = _max_level([f.level for f in findings])
    score = _compute_score(findings)

    return AnalysisResult(
        findings=findings,
        overall_level=overall,
        score=score,
        word_count=len(text.split()),
    )


def _compute_score(findings: list[Finding]) -> int:
    """Map weighted findings to a 0-100 risk score.

    A single critical finding alone should already read as high risk, so we use
    a saturating curve rather than a raw sum.
    """
    if not findings:
        return 5  # baseline — a clean document still carries minor residual risk

    weight = sum(_LEVEL_WEIGHT[f.level] for f in findings)
    # Saturating: 1 critical (10) -> ~71, more findings approach 100.
    score = 100 * (1 - 1 / (1 + weight / 4))
    return int(round(min(100, max(5, score))))
