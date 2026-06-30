"""Compliance Copilot — answers questions about contracts & compliance.

Uses the Claude API when ANTHROPIC_API_KEY is set; otherwise falls back to a
deterministic rule-based responder so the feature works fully offline.
"""
from __future__ import annotations

import os

_SYSTEM_PROMPT = (
    "You are Compliance Guardian Copilot, an enterprise legal & compliance "
    "assistant. Answer concisely and practically about contract risk, policy "
    "gaps, data protection (GDPR/CCPA), liability, indemnification, termination, "
    "incidents, and business continuity. When given document context, ground your "
    "answer in it. Always be clear this is informational, not legal advice."
)

_FALLBACK_TIPS = {
    "liability": "Cap liability at a defined amount (e.g. 12 months of fees) and review carve-outs for IP, confidentiality, and data breaches.",
    "gdpr": "Personal-data processing needs a Data Processing Addendum (DPA), a lawful basis, defined retention, and a sub-processor list.",
    "data": "For data handling, confirm a DPA, lawful basis, retention limits, and breach-notification timelines.",
    "termination": "Ensure you keep a clear right to terminate (for cause and for convenience) with a defined notice period.",
    "indemnif": "Make indemnification mutual and limit it to direct, proven third-party losses.",
    "renewal": "Track auto-renewal notice windows; prefer opt-in renewal and set a 90-day reminder.",
    "incident": "Log the incident with a severity, owner, and status; for critical privacy events check breach-notification deadlines.",
    "continuity": "A continuity plan should define RTO/RPO, an owner, and a recent test date; review criticality at least annually.",
    "resilience": "Resilience improves by raising policy compliance, resolving open incidents, and testing continuity plans regularly.",
}


def _fallback_answer(question: str, context: str) -> str:
    q = question.lower()
    hits = [tip for key, tip in _FALLBACK_TIPS.items() if key in q]
    body = " ".join(dict.fromkeys(hits)) if hits else (
        "I can help assess contract risk, policy gaps, incidents, and continuity "
        "readiness. Ask about a specific clause (liability, GDPR, termination, "
        "indemnification) or a document for tailored guidance."
    )
    prefix = ""
    if context:
        prefix = "Based on the selected document:\n\n"
    return (
        f"{prefix}{body}\n\n"
        "_Rule-based mode — set ANTHROPIC_API_KEY to enable full AI answers. "
        "This is informational, not legal advice._"
    )


def answer(question: str, context: str = "") -> str:
    """Return a copilot answer, using Claude if configured, else the fallback."""
    api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        return _fallback_answer(question, context)

    try:
        from anthropic import Anthropic

        client = Anthropic(api_key=api_key)
        model = os.getenv("ANTHROPIC_MODEL", "claude-opus-4-8")
        user_content = question
        if context:
            user_content = f"Document context:\n{context}\n\nQuestion: {question}"

        resp = client.messages.create(
            model=model,
            max_tokens=1024,
            system=_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_content}],
        )
        return resp.content[0].text
    except Exception as exc:  # noqa: BLE001 - degrade gracefully to rule-based
        return (
            f"{_fallback_answer(question, context)}\n\n"
            f"_(AI call failed: {exc})_"
        )
