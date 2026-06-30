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
import secrets
from dataclasses import asdict
from functools import wraps

from dotenv import load_dotenv
from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
    Response,
)
from werkzeug.security import check_password_hash, generate_password_hash

from compliance import parser, store
from compliance.analyzer import analyze
from compliance.copilot import answer as copilot_answer
from compliance.policy import (
    compare_to_policy,
    gap_summary,
    DEFAULT_POLICY,
    POLICY_LIBRARY,
    library_stats,
)
from compliance.summary import build_summary

load_dotenv()

MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB upload cap
APP_VERSION = "1.3.1"

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-change-me")
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

# Expose whether AI mode is active to all templates.
AI_ENABLED = bool(os.getenv("ANTHROPIC_API_KEY", "").strip())
# When true, every feature route requires a signed-in user. Defaults to off so
# the app stays usable as a demo while the auth system remains fully functional.
REQUIRE_AUTH = os.getenv("REQUIRE_AUTH", "false").lower() == "true"


def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    with store.Session(store._engine) as s:
        return s.get(store.User, uid)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if REQUIRE_AUTH and not session.get("user_id"):
            flash("Please sign in to continue.", "error")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


@app.context_processor
def inject_globals():
    return {
        "ai_enabled": AI_ENABLED,
        "app_name": "Compliance Guardian Copilot",
        "app_version": APP_VERSION,
        "current_user": current_user(),
        "require_auth": REQUIRE_AUTH,
    }


# Endpoints reachable without a session when REQUIRE_AUTH is on.
_PUBLIC_ENDPOINTS = {
    "login", "register", "logout", "forgot_password", "reset_password", "static",
}


@app.before_request
def _enforce_auth():
    if not REQUIRE_AUTH:
        return None
    if request.endpoint in _PUBLIC_ENDPOINTS or request.endpoint is None:
        return None
    if not session.get("user_id"):
        flash("Please sign in to continue.", "error")
        return redirect(url_for("login", next=request.path))
    return None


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


# ── Copilot (AI chat) ──────────────────────────────────────────────────────

@app.route("/copilot")
def copilot():
    docs = store.list_documents()
    return render_template("copilot.html", documents=docs, active="copilot")


@app.route("/copilot/ask", methods=["POST"])
def copilot_ask():
    payload = request.get_json(silent=True) or {}
    question = (payload.get("question") or "").strip()
    doc_id = (payload.get("doc_id") or "").strip()
    if not question:
        return jsonify({"error": "Empty question."}), 400

    context = ""
    if doc_id:
        doc = store.get_document(doc_id)
        if doc:
            context = (
                f"Document: {doc.file_name}\nOwner: {doc.business_owner}\n"
                f"Overall risk: {doc.overall_level} (score {doc.risk_score}/100)\n"
                f"Policy compliance: {doc.compliance_pct}%\nSummary: {doc.summary}"
            )
    answer = copilot_answer(question, context)
    return jsonify({"answer": answer, "ai": AI_ENABLED})


# ── Findings ───────────────────────────────────────────────────────────────

@app.route("/findings")
def findings():
    level = request.args.get("level", "").lower()
    items = store.all_findings()
    if level in ("low", "medium", "high", "critical"):
        items = [f for f in items if str(f.get("level", "")).lower() == level]
    breakdown = store.findings_breakdown()
    return render_template(
        "findings.html", findings=items, breakdown=breakdown,
        active_level=level, active="findings",
    )


# ── Analytics ──────────────────────────────────────────────────────────────

@app.route("/analytics")
def analytics():
    data = store.analytics()
    # Severity-weighted risk-exposure index (0–100): each finding contributes
    # weighted by severity, normalized against a worst-case all-critical baseline.
    weights = {"critical": 10, "high": 6, "medium": 3, "low": 1}
    by_level = data["findings_by_level"]
    weighted = sum(weights[k] * by_level.get(k, 0) for k in weights)
    total_findings = data["total_findings"]
    exposure_index = int(round(100 * weighted / (10 * total_findings))) if total_findings else 0
    data["exposure_index"] = exposure_index
    data["exposure_band"] = (
        "Critical" if exposure_index >= 70 else
        "Elevated" if exposure_index >= 45 else
        "Moderate" if exposure_index >= 20 else "Low"
    )
    data["weighted_score"] = weighted
    return render_template("analytics.html", a=data, active="analytics")


# ── Policies ───────────────────────────────────────────────────────────────

@app.route("/policies")
def policies():
    # Coverage: for each requirement, how many documents satisfy it.
    docs = store.list_documents()
    coverage = []
    for req in DEFAULT_POLICY:
        met = 0
        for d in docs:
            for g in d.gaps:
                if g.get("key") == req.key and g.get("present"):
                    met += 1
        coverage.append({
            "key": req.key,
            "title": req.title,
            "severity": req.severity_if_missing.value,
            "guidance": req.guidance,
            "phrases": req.expected_phrases,
            "met": met,
            "total": len(docs),
            "pct": int(round(100 * met / len(docs))) if docs else 0,
        })
    return render_template("policies.html", coverage=coverage,
                           doc_count=len(docs), active="policies")


# ── Policy Library (regulatory framework catalogue) ────────────────────────

@app.route("/policy-library")
def policy_library():
    category = request.args.get("category", "").strip()
    library = POLICY_LIBRARY
    if category:
        library = [fw for fw in library if fw.category.lower() == category.lower()]
    # Map each requirement key to its human title for the "reinforced by" labels.
    req_titles = {r.key: r.title for r in DEFAULT_POLICY}
    return render_template(
        "policy_library.html",
        library=library,
        stats=library_stats(),
        req_titles=req_titles,
        active_category=category,
        active="policy_library",
    )


# ── Resilience scoring ─────────────────────────────────────────────────────

@app.route("/resilience")
def resilience():
    data = store.resilience()
    return render_template("resilience.html", r=data, active="resilience")


# ── Incident tracking ──────────────────────────────────────────────────────

@app.route("/incidents")
def incidents():
    items = store.list_incidents()
    stats = store.incident_stats()
    return render_template("incidents.html", incidents=items, stats=stats, active="incidents")


@app.route("/incidents/add", methods=["POST"])
def add_incident():
    title = (request.form.get("title") or "").strip()
    if not title:
        flash("Incident title is required.", "error")
        return redirect(url_for("incidents"))
    store.add_incident(
        title=title,
        category=(request.form.get("category") or "Operational").strip(),
        severity=(request.form.get("severity") or "medium").strip(),
        status=(request.form.get("status") or "open").strip(),
        reported_by=(request.form.get("reported_by") or "Unassigned").strip(),
        description=(request.form.get("description") or "").strip(),
    )
    flash("Incident logged.", "success")
    return redirect(url_for("incidents"))


@app.route("/incidents/<inc_id>/delete", methods=["POST"])
def delete_incident(inc_id: str):
    store.delete_incident(inc_id)
    flash("Incident deleted.", "success")
    return redirect(url_for("incidents"))


# ── Business continuity ────────────────────────────────────────────────────

@app.route("/continuity")
def continuity():
    plans = store.list_continuity_plans()
    stats = store.continuity_stats()
    return render_template("continuity.html", plans=plans, stats=stats, active="continuity")


@app.route("/continuity/add", methods=["POST"])
def add_plan():
    name = (request.form.get("name") or "").strip()
    if not name:
        flash("Plan name is required.", "error")
        return redirect(url_for("continuity"))
    try:
        rto = int(request.form.get("rto_hours") or 24)
        rpo = int(request.form.get("rpo_hours") or 4)
    except ValueError:
        rto, rpo = 24, 4
    store.add_continuity_plan(
        name=name,
        owner=(request.form.get("owner") or "Unassigned").strip(),
        criticality=(request.form.get("criticality") or "medium").strip(),
        status=(request.form.get("status") or "draft").strip(),
        rto_hours=rto,
        rpo_hours=rpo,
        description=(request.form.get("description") or "").strip(),
    )
    flash("Continuity plan created.", "success")
    return redirect(url_for("continuity"))


@app.route("/continuity/<plan_id>/test", methods=["POST"])
def test_plan(plan_id: str):
    store.mark_plan_tested(plan_id)
    flash("Plan marked as tested.", "success")
    return redirect(url_for("continuity"))


@app.route("/continuity/<plan_id>/delete", methods=["POST"])
def delete_plan(plan_id: str):
    store.delete_continuity_plan(plan_id)
    flash("Continuity plan deleted.", "success")
    return redirect(url_for("continuity"))


# ── Business Impact Analysis (BIA) ─────────────────────────────────────────

@app.route("/bia")
@login_required
def bia():
    procs = store.list_business_processes()
    stats = store.bia_stats()
    return render_template("bia.html", processes=procs, stats=stats, active="bia")


@app.route("/bia/add", methods=["POST"])
@login_required
def add_process():
    name = (request.form.get("name") or "").strip()
    if not name:
        flash("Process name is required.", "error")
        return redirect(url_for("bia"))

    def _int(field, default):
        try:
            return int(request.form.get(field) or default)
        except ValueError:
            return default

    store.add_business_process(
        name=name,
        department=(request.form.get("department") or "Unassigned").strip(),
        criticality=(request.form.get("criticality") or "medium").strip(),
        rto_hours=_int("rto_hours", 24),
        rpo_hours=_int("rpo_hours", 4),
        mtpd_hours=_int("mtpd_hours", 72),
        financial_impact_per_day=_int("financial_impact_per_day", 0),
        dependencies=(request.form.get("dependencies") or "").strip(),
        description=(request.form.get("description") or "").strip(),
    )
    flash("Business process added to the BIA.", "success")
    return redirect(url_for("bia"))


@app.route("/bia/<proc_id>/delete", methods=["POST"])
@login_required
def delete_process(proc_id: str):
    store.delete_business_process(proc_id)
    flash("Business process removed.", "success")
    return redirect(url_for("bia"))


# ── Disaster Recovery (DRP) ────────────────────────────────────────────────

@app.route("/dr")
@login_required
def dr():
    plans = store.list_dr_plans()
    stats = store.dr_stats()
    gaps = store.rto_rpo_gaps()
    return render_template(
        "dr.html", plans=plans, stats=stats, gaps=gaps,
        strategies=store.DR_STRATEGIES, active="dr",
    )


@app.route("/dr/add", methods=["POST"])
@login_required
def add_dr():
    system_name = (request.form.get("system_name") or "").strip()
    if not system_name:
        flash("System name is required.", "error")
        return redirect(url_for("dr"))

    def _int(field, default):
        try:
            return int(request.form.get(field) or default)
        except ValueError:
            return default

    store.add_dr_plan(
        system_name=system_name,
        owner=(request.form.get("owner") or "Unassigned").strip(),
        tier=(request.form.get("tier") or "medium").strip(),
        strategy=(request.form.get("strategy") or "backup_restore").strip(),
        target_rto_hours=_int("target_rto_hours", 8),
        target_rpo_hours=_int("target_rpo_hours", 1),
        actual_rto_hours=_int("actual_rto_hours", 8),
        actual_rpo_hours=_int("actual_rpo_hours", 1),
        description=(request.form.get("description") or "").strip(),
    )
    flash("DR plan created.", "success")
    return redirect(url_for("dr"))


@app.route("/dr/<plan_id>/test", methods=["POST"])
@login_required
def test_dr(plan_id: str):
    result = (request.form.get("result") or "partial").strip()
    store.record_dr_test(plan_id, result)
    flash(f"DR test recorded ({result}).", "success")
    return redirect(url_for("dr"))


@app.route("/dr/<plan_id>/delete", methods=["POST"])
@login_required
def delete_dr(plan_id: str):
    store.delete_dr_plan(plan_id)
    flash("DR plan deleted.", "success")
    return redirect(url_for("dr"))


# ── Authentication ─────────────────────────────────────────────────────────

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("auth/register.html", active="register")

    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""
    name = (request.form.get("name") or "").strip()
    organization = (request.form.get("organization") or "").strip()

    if not email or not password:
        flash("Email and password are required.", "error")
        return redirect(url_for("register"))
    if len(password) < 8:
        flash("Password must be at least 8 characters.", "error")
        return redirect(url_for("register"))

    user_id = store.create_user(
        email=email, name=name, organization=organization,
        password_hash=generate_password_hash(password),
    )
    if user_id is None:
        flash("An account with that email already exists.", "error")
        return redirect(url_for("register"))

    session["user_id"] = user_id
    flash("Account created — welcome aboard.", "success")
    return redirect(url_for("dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("auth/login.html", active="login")

    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""
    user = store.get_user_by_email(email)
    if not user or not check_password_hash(user.password_hash, password):
        flash("Invalid email or password.", "error")
        return redirect(url_for("login"))

    session["user_id"] = user.id
    flash(f"Welcome back, {user.name or user.email}.", "success")
    nxt = request.args.get("next")
    return redirect(nxt or url_for("dashboard"))


@app.route("/logout")
def logout():
    session.pop("user_id", None)
    flash("You have been signed out.", "success")
    return redirect(url_for("login"))


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "GET":
        return render_template("auth/forgot_password.html", active="forgot")

    email = (request.form.get("email") or "").strip().lower()
    token = None
    if store.get_user_by_email(email):
        token = secrets.token_urlsafe(24)
        store.set_reset_token(email, token)

    # No email server in this app: surface the reset link directly. In
    # production this link would be emailed and never shown in the UI.
    reset_link = url_for("reset_password", token=token, _external=False) if token else None
    return render_template(
        "auth/forgot_password.html", active="forgot",
        submitted=True, reset_link=reset_link,
    )


@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    token = request.values.get("token", "")
    user = store.get_user_by_reset_token(token)

    if request.method == "GET":
        return render_template("auth/reset_password.html", active="reset",
                               token=token, valid=bool(user))

    if not user:
        flash("This reset link is invalid or has expired.", "error")
        return redirect(url_for("forgot_password"))

    password = request.form.get("password") or ""
    if len(password) < 8:
        flash("Password must be at least 8 characters.", "error")
        return redirect(url_for("reset_password", token=token))

    store.update_password(user.id, generate_password_hash(password))
    flash("Password updated — please sign in.", "success")
    return redirect(url_for("login"))


# ── Multi-Dashboards ───────────────────────────────────────────────────────

@app.route("/dashboard/risk")
def dashboard_risk():
    stats = store.dashboard_stats()
    fb = store.findings_breakdown()
    inc = store.incident_stats()
    top_findings = store.all_findings()[:10]
    return render_template(
        "dashboard_risk.html", stats=stats, fb=fb,
        inc=inc, top_findings=top_findings, active="dashboard_risk",
    )


@app.route("/dashboard/compliance")
def dashboard_compliance():
    stats = store.dashboard_stats()
    docs = store.list_documents()
    from compliance.policy import DEFAULT_POLICY
    coverage = []
    for req in DEFAULT_POLICY:
        met = sum(1 for d in docs for g in d.gaps if g.get("key") == req.key and g.get("present"))
        coverage.append({
            "title": req.title, "key": req.key,
            "severity": req.severity_if_missing.value,
            "met": met, "total": len(docs),
            "pct": int(round(100 * met / len(docs))) if docs else 0,
        })
    gaps_data = store.findings_breakdown()
    return render_template(
        "dashboard_compliance.html", stats=stats, coverage=coverage,
        gaps_data=gaps_data, doc_count=len(docs), active="dashboard_compliance",
    )


@app.route("/dashboard/resilience")
def dashboard_resilience():
    r = store.resilience()
    bia_stats = store.bia_stats()
    dr_stats = store.dr_stats()
    cont_stats = store.continuity_stats()
    inc_stats = store.incident_stats()
    gaps = store.rto_rpo_gaps()
    procs = store.list_business_processes()
    return render_template(
        "dashboard_resilience.html", r=r,
        bia=bia_stats, dr=dr_stats, cont=cont_stats,
        inc=inc_stats, gaps=gaps, processes=procs,
        active="dashboard_resilience",
    )


@app.errorhandler(413)
def too_large(_e):
    flash("File too large (max 16 MB).", "error")
    return redirect(url_for("upload"))


if __name__ == "__main__":
    store.init_db()
    port = int(os.getenv("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=True)
