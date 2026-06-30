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


# ── Policy Library ──────────────────────────────────────────────────────────
# A catalogue of major regulatory & control frameworks. Each framework lists its
# core control domains and maps to the internal policy requirements above, so the
# library doubles as a "which of our clauses satisfy which regulation" reference.

@dataclass
class Framework:
    key: str
    name: str            # short code, e.g. "GDPR"
    full_name: str       # human title
    category: str        # Privacy | Security | Resilience | Financial | Healthcare | Governance
    region: str          # EU | US | Global | ...
    authority: str       # issuing body / regulator
    mandatory: bool      # legally binding vs. voluntary standard
    summary: str
    controls: list[str]  # core control domains / article themes
    maps_to: list[str]   # PolicyRequirement.key values this framework reinforces


POLICY_LIBRARY: list[Framework] = [
    Framework(
        "gdpr", "GDPR", "General Data Protection Regulation",
        "Privacy", "EU", "European Commission", True,
        "EU regulation governing the processing of personal data and its free "
        "movement. Applies to any organization handling EU residents' data.",
        ["Lawful basis for processing", "Data subject rights (access, erasure)",
         "Data Processing Agreements", "Breach notification (72h)",
         "Privacy by design", "International transfer safeguards"],
        ["data_protection", "confidentiality", "audit_rights"],
    ),
    Framework(
        "ccpa", "CCPA/CPRA", "California Consumer Privacy Act",
        "Privacy", "US", "California Attorney General", True,
        "Grants California consumers rights over their personal information, "
        "including disclosure, deletion, and opt-out of sale.",
        ["Right to know & access", "Right to delete", "Opt-out of sale/sharing",
         "Non-discrimination", "Service-provider contracts"],
        ["data_protection", "confidentiality"],
    ),
    Framework(
        "hipaa", "HIPAA", "Health Insurance Portability and Accountability Act",
        "Healthcare", "US", "US Dept. of Health & Human Services", True,
        "US law protecting sensitive patient health information (PHI). Sets the "
        "Privacy, Security, and Breach Notification Rules.",
        ["Privacy Rule (PHI use)", "Security Rule (safeguards)",
         "Business Associate Agreements", "Breach notification",
         "Minimum necessary standard"],
        ["data_protection", "confidentiality", "insurance"],
    ),
    Framework(
        "soc2", "SOC 2", "SOC 2 Trust Services Criteria",
        "Security", "US", "AICPA", False,
        "Audit framework for service organizations covering five Trust Services "
        "Criteria. Widely required by enterprise customers of SaaS vendors.",
        ["Security", "Availability", "Processing integrity",
         "Confidentiality", "Privacy"],
        ["confidentiality", "audit_rights", "sla", "data_protection"],
    ),
    Framework(
        "iso27001", "ISO 27001", "ISO/IEC 27001 Information Security",
        "Security", "Global", "ISO/IEC", False,
        "International standard for establishing and maintaining an Information "
        "Security Management System (ISMS) with Annex A controls.",
        ["ISMS governance", "Risk assessment & treatment", "Access control",
         "Cryptography", "Supplier security", "Incident management"],
        ["confidentiality", "data_protection", "audit_rights", "ip_ownership"],
    ),
    Framework(
        "pcidss", "PCI DSS", "Payment Card Industry Data Security Standard",
        "Financial", "Global", "PCI Security Standards Council", True,
        "Mandatory for any entity that stores, processes, or transmits cardholder "
        "data. Twelve requirements across six control objectives.",
        ["Secure network", "Protect cardholder data", "Vulnerability management",
         "Strong access control", "Monitoring & testing", "Information security policy"],
        ["data_protection", "audit_rights", "confidentiality"],
    ),
    Framework(
        "nistcsf", "NIST CSF", "NIST Cybersecurity Framework 2.0",
        "Security", "US", "NIST", False,
        "Voluntary framework organizing cybersecurity activities into six "
        "functions. A common baseline for risk-based security programs.",
        ["Govern", "Identify", "Protect", "Detect", "Respond", "Recover"],
        ["audit_rights", "data_protection", "confidentiality"],
    ),
    Framework(
        "iso22301", "ISO 22301", "ISO 22301 Business Continuity",
        "Resilience", "Global", "ISO", False,
        "International standard for Business Continuity Management Systems (BCMS). "
        "Defines BIA, RTO/RPO, and recovery requirements.",
        ["Business Impact Analysis", "RTO / RPO targets", "Continuity strategies",
         "Exercising & testing", "Management review"],
        ["sla", "insurance", "termination"],
    ),
    Framework(
        "nist80034", "NIST SP 800-34", "Contingency Planning for IT Systems",
        "Resilience", "US", "NIST", False,
        "Guidance for IT contingency and disaster-recovery planning across the "
        "system lifecycle, including DR strategy selection and testing.",
        ["Contingency planning policy", "BIA", "Recovery strategies",
         "Plan testing & exercises", "Plan maintenance"],
        ["sla", "termination"],
    ),
    Framework(
        "sox", "SOX", "Sarbanes-Oxley Act",
        "Financial", "US", "SEC / PCAOB", True,
        "US federal law setting requirements for financial reporting and internal "
        "controls of public companies (notably Sections 302 and 404).",
        ["Internal control over financial reporting", "Management certification",
         "Audit committee independence", "Records retention", "Whistleblower protection"],
        ["audit_rights", "liability_cap", "governing_law"],
    ),
]


def library_stats(library: list[Framework] | None = None) -> dict:
    """Summary counts for the Policy Library dashboard."""
    library = library or POLICY_LIBRARY
    by_category: dict[str, int] = {}
    regions: set[str] = set()
    controls = 0
    for fw in library:
        by_category[fw.category] = by_category.get(fw.category, 0) + 1
        regions.add(fw.region)
        controls += len(fw.controls)
    return {
        "total": len(library),
        "mandatory": sum(1 for fw in library if fw.mandatory),
        "voluntary": sum(1 for fw in library if not fw.mandatory),
        "categories": dict(sorted(by_category.items(), key=lambda kv: kv[1], reverse=True)),
        "regions": len(regions),
        "controls": controls,
    }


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
