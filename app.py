"""Compliance Guardian Copilot — Flask web application.

AI-powered contract & compliance risk intelligence. Self-contained pure-Python
app: upload a contract/policy, get risk scoring, policy gap analysis, and an
executive summary.

Run:
    python app.py
Then open http://localhost:5000
"""
from __future__ import annotations

import os
from dataclasses import asdict

from dotenv import load_dotenv
from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    url_for,
    Response,
)

from compliance import parser, store
from compliance.analyzer import analyze
from compliance.policy import compare_to_policy, gap_summary, DEFAULT_POLICY
from compliance.summary import build_summary

load_dotenv()

MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB upload cap

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-change-me")
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

# Expose whether AI mode is active to all templates.
AI_ENABLED = bool(os.getenv("ANTHROPIC_API_KEY", "").strip())


@app.context_processor
def inject_globals():
    return {"ai_enabled": AI_ENABLED, "app_name": "Compliance Guardian Copilot"}


@app.template_filter("filesize")
def filesize(num: int) -> str:
    n = float(num or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} GB"


# ── Routes ────────────────────────────────────────────────────────────────

@app.route("/")
def dashboard():
    stats = store.dashboard_stats()
    recent = store.list_documents()[:5]
    return render_template("dashboard.html", stats=stats, recent=recent, active="dashboard")


@app.route("/documents")
def documents():
    docs = store.list_documents()
    return render_template("documents.html", documents=docs, active="documents")


@app.route("/upload", methods=["GET", "POST"])
def upload():
    if request.method == "GET":
        return render_template("upload.html", active="upload", policy=DEFAULT_POLICY)

    file = request.files.get("document")
    business_owner = (request.form.get("business_owner") or "").strip() or "Unassigned"
    doc_type = (request.form.get("doc_type") or "Contract").strip()

    if not file or not file.filename:
        flash("Please choose a file to upload.", "error")
        return redirect(url_for("upload"))

    if not parser.is_allowed(file.filename):
        flash("Unsupported file type. Upload a PDF, DOCX, TXT, or MD file.", "error")
        return redirect(url_for("upload"))

    data = file.read()
    try:
        text = parser.extract_text(file.filename, data)
    except Exception as exc:  # noqa: BLE001 - surface parsing errors to the user
        flash(f"Could not read the document: {exc}", "error")
        return redirect(url_for("upload"))

    if not text.strip():
        flash("No readable text was found in the document.", "error")
        return redirect(url_for("upload"))

    # Run the analysis pipeline.
    result = analyze(text)
    gaps = compare_to_policy(text)
    gs = gap_summary(gaps)
    summary_text, actions = build_summary(file.filename, business_owner, result, gaps)

    findings_payload = [asdict(f) for f in result.findings]
    # Enum -> str for JSON storage.
    for f in findings_payload:
        f["level"] = f["level"].value if hasattr(f["level"], "value") else str(f["level"])
    gaps_payload = [
        {
            "title": g.requirement.title,
            "key": g.requirement.key,
            "present": g.present,
            "severity": g.requirement.severity_if_missing.value,
            "guidance": g.requirement.guidance,
        }
        for g in gaps
    ]

    doc_id = store.save_document(
        file_name=file.filename,
        business_owner=business_owner,
        doc_type=doc_type,
        size_bytes=len(data),
        word_count=result.word_count,
        overall_level=result.overall_level.value,
        risk_score=result.score,
        compliance_pct=gs["compliance_pct"],
        summary=summary_text,
        findings=findings_payload,
        gaps=gaps_payload,
        actions=actions,
    )

    flash("Document analyzed successfully.", "success")
    return redirect(url_for("document_detail", doc_id=doc_id))


@app.route("/documents/<doc_id>")
def document_detail(doc_id: str):
    doc = store.get_document(doc_id)
    if not doc:
        flash("Document not found.", "error")
        return redirect(url_for("documents"))
    gs = {
        "met": sum(1 for g in doc.gaps if g["present"]),
        "total": len(doc.gaps),
        "missing": sum(1 for g in doc.gaps if not g["present"]),
        "compliance_pct": doc.compliance_pct,
    }
    return render_template("detail.html", doc=doc, gap_stats=gs, active="documents")


@app.route("/documents/<doc_id>/delete", methods=["POST"])
def delete(doc_id: str):
    store.delete_document(doc_id)
    flash("Document deleted.", "success")
    return redirect(url_for("documents"))


@app.route("/documents/<doc_id>/report")
def report(doc_id: str):
    """Plain-text executive report download."""
    doc = store.get_document(doc_id)
    if not doc:
        flash("Document not found.", "error")
        return redirect(url_for("documents"))

    lines = [
        "COMPLIANCE GUARDIAN COPILOT — EXECUTIVE REPORT",
        "=" * 50,
        f"Document:       {doc.file_name}",
        f"Business owner: {doc.business_owner}",
        f"Type:           {doc.doc_type}",
        f"Analyzed:       {doc.created_at:%Y-%m-%d %H:%M UTC}",
        f"Overall risk:   {doc.overall_level.upper()} (score {doc.risk_score}/100)",
        f"Policy:         {doc.compliance_pct}% compliant",
        "",
        "EXECUTIVE SUMMARY",
        "-" * 50,
        doc.summary,
        "",
        "TOP ACTIONS",
        "-" * 50,
    ]
    lines += [f"{i}. {a}" for i, a in enumerate(doc.actions, 1)] or ["None."]
    lines += ["", "RISK FINDINGS", "-" * 50]
    if doc.findings:
        for f in doc.findings:
            lines.append(f"[{f['level'].upper()}] {f['category']} — {f['description']}")
            lines.append(f"    Clause: \"{f['keyword']}\"")
            lines.append(f"    Recommendation: {f['recommendation']}")
    else:
        lines.append("No risky clauses detected.")
    lines += ["", "POLICY GAP ANALYSIS", "-" * 50]
    for g in doc.gaps:
        status = "MET" if g["present"] else "MISSING"
        lines.append(f"[{status}] {g['title']}")
        if not g["present"]:
            lines.append(f"    {g['guidance']}")

    body = "\n".join(lines)
    filename = f"report-{doc.file_name.rsplit('.', 1)[0]}.txt"
    return Response(
        body,
        mimetype="text/plain",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@app.errorhandler(413)
def too_large(_e):
    flash("File too large (max 16 MB).", "error")
    return redirect(url_for("upload"))


if __name__ == "__main__":
    store.init_db()
    port = int(os.getenv("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=True)
