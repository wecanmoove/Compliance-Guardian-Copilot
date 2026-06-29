"""Executive summary generation.

Uses Claude when ANTHROPIC_API_KEY is configured for a business-focused
narrative summary; otherwise falls back to a deterministic template built from
the rule-based analysis.
"""
from __future__ import annotations

import os

from .analyzer import AnalysisResult, RiskLevel
from .policy import PolicyGap, gap_summary


def _top_actions(result: AnalysisResult, gaps: list[PolicyGap], limit: int = 5) -> list[str]:
    """Top items to address — most severe findings first, then policy gaps."""
    actions: list[str] = []
    for f in result.findings:
        actions.append(f"[{f.level.value.upper()}] {f.category}: {f.recommendation}")
        if len(actions) >= limit:
            return actions
    for g in gaps:
        if not g.present:
            actions.append(
                f"[GAP] Missing {g.requirement.title}: {g.requirement.guidance}"
            )
            if len(actions) >= limit:
                break
    return actions[:limit]


def build_summary(
    file_name: str,
    business_owner: str,
    result: AnalysisResult,
    gaps: list[PolicyGap],
) -> tuple[str, list[str]]:
    """Return (executive_summary_text, top_actions)."""
    top = _top_actions(result, gaps)

    ai_summary = _try_claude_summary(file_name, business_owner, result, gaps)
    if ai_summary:
        return ai_summary, top

    return _template_summary(file_name, business_owner, result, gaps), top


def _template_summary(
    file_name: str,
    business_owner: str,
    result: AnalysisResult,
    gaps: list[PolicyGap],
) -> str:
    counts = result.counts
    gs = gap_summary(gaps)
    lines = [
        f"Document '{file_name}' was analyzed for {business_owner}.",
        f"Overall risk level: {result.overall_level.value.upper()} "
        f"(risk score {result.score}/100).",
        f"Findings: {counts['critical']} critical, {counts['high']} high, "
        f"{counts['medium']} medium, {counts['low']} low.",
        f"Policy alignment: {gs['met']}/{gs['total']} requirements met "
        f"({gs['compliance_pct']}% compliant).",
    ]
    if counts["critical"]:
        lines.append("Recommendation: Escalate to Legal immediately before signing.")
    elif counts["high"]:
        lines.append("Recommendation: Schedule a legal review before approval.")
    elif gs["missing"]:
        lines.append("Recommendation: Close the identified policy gaps before approval.")
    else:
        lines.append("Recommendation: Standard review — no critical issues detected.")
    return " ".join(lines)


def _try_claude_summary(
    file_name: str,
    business_owner: str,
    result: AnalysisResult,
    gaps: list[PolicyGap],
) -> str | None:
    api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        return None

    try:
        import anthropic
    except ImportError:
        return None

    model = os.getenv("CLAUDE_MODEL", "claude-haiku-4-5-20251001")
    findings_text = "\n".join(
        f"- [{f.level.value.upper()}] {f.category}: {f.description}"
        for f in result.findings
    ) or "- No risky clauses detected."
    missing = [g.requirement.title for g in gaps if not g.present] or ["None"]

    prompt = (
        "You are a compliance analyst. Write a concise, business-focused "
        "executive summary (3-4 sentences) for a contract review. Be specific "
        "and actionable. Do not use markdown headings.\n\n"
        f"Document: {file_name}\n"
        f"Business owner: {business_owner}\n"
        f"Overall risk level: {result.overall_level.value.upper()} "
        f"(score {result.score}/100)\n"
        f"Detected findings:\n{findings_text}\n"
        f"Missing policy requirements: {', '.join(missing)}\n"
    )

    try:
        client = anthropic.Anthropic(api_key=api_key)
        message = client.messages.create(
            model=model,
            max_tokens=400,
            messages=[{"role": "user", "content": prompt}],
        )
        parts = [block.text for block in message.content if getattr(block, "type", "") == "text"]
        text = "".join(parts).strip()
        return text or None
    except Exception:
        # Any API/network error -> fall back to the template summary.
        return None
