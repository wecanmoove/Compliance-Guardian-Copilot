"""SQLite persistence via SQLAlchemy for analyzed documents."""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Integer,
    String,
    Text,
    DateTime,
    create_engine,
    func,
    select,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session

# Severity / status weighting reused by resilience scoring.
_SEVERITY_WEIGHT = {"low": 1, "medium": 3, "high": 6, "critical": 10}

_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "compliance_guardian.db")
_engine = create_engine(f"sqlite:///{_DB_PATH}", echo=False, future=True)


class Base(DeclarativeBase):
    pass


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    file_name: Mapped[str] = mapped_column(String(255))
    business_owner: Mapped[str] = mapped_column(String(255))
    doc_type: Mapped[str] = mapped_column(String(64), default="Contract")
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    word_count: Mapped[int] = mapped_column(Integer, default=0)

    overall_level: Mapped[str] = mapped_column(String(16), default="low")
    risk_score: Mapped[int] = mapped_column(Integer, default=0)
    compliance_pct: Mapped[int] = mapped_column(Integer, default=100)

    summary: Mapped[str] = mapped_column(Text, default="")
    findings_json: Mapped[str] = mapped_column(Text, default="[]")
    gaps_json: Mapped[str] = mapped_column(Text, default="[]")
    actions_json: Mapped[str] = mapped_column(Text, default="[]")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(tz=timezone.utc)
    )

    # ---- convenience accessors -------------------------------------------
    @property
    def findings(self) -> list[dict]:
        return json.loads(self.findings_json or "[]")

    @property
    def gaps(self) -> list[dict]:
        return json.loads(self.gaps_json or "[]")

    @property
    def actions(self) -> list[str]:
        return json.loads(self.actions_json or "[]")


class Incident(Base):
    """A logged compliance / operational incident."""

    __tablename__ = "incidents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    category: Mapped[str] = mapped_column(String(64), default="Operational")
    severity: Mapped[str] = mapped_column(String(16), default="medium")  # low/medium/high/critical
    status: Mapped[str] = mapped_column(String(20), default="open")  # open/investigating/mitigated/resolved
    reported_by: Mapped[str] = mapped_column(String(255), default="Unassigned")
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(tz=timezone.utc)
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ContinuityPlan(Base):
    """A business continuity / disaster recovery plan."""

    __tablename__ = "continuity_plans"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    owner: Mapped[str] = mapped_column(String(255), default="Unassigned")
    criticality: Mapped[str] = mapped_column(String(16), default="medium")  # low/medium/high/critical
    status: Mapped[str] = mapped_column(String(20), default="draft")  # draft/active/under_review
    rto_hours: Mapped[int] = mapped_column(Integer, default=24)  # Recovery Time Objective
    rpo_hours: Mapped[int] = mapped_column(Integer, default=4)   # Recovery Point Objective
    description: Mapped[str] = mapped_column(Text, default="")
    last_tested: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(tz=timezone.utc)
    )


class BusinessProcess(Base):
    """A business process captured in the Business Impact Analysis (BIA).

    Follows ISO 22301 concepts: each critical process has recovery objectives
    (RTO/RPO) and a Maximum Tolerable Period of Disruption (MTPD).
    """

    __tablename__ = "business_processes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    department: Mapped[str] = mapped_column(String(128), default="Unassigned")
    criticality: Mapped[str] = mapped_column(String(16), default="medium")  # low/medium/high/critical
    rto_hours: Mapped[int] = mapped_column(Integer, default=24)   # Recovery Time Objective
    rpo_hours: Mapped[int] = mapped_column(Integer, default=4)    # Recovery Point Objective
    mtpd_hours: Mapped[int] = mapped_column(Integer, default=72)  # Max Tolerable Period of Disruption
    financial_impact_per_day: Mapped[int] = mapped_column(Integer, default=0)  # $/day of downtime
    dependencies: Mapped[str] = mapped_column(Text, default="")  # IT systems, vendors, people
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(tz=timezone.utc)
    )


class DRPlan(Base):
    """A Disaster Recovery Plan (DRP) for an IT system (NIST SP 800-34).

    Tracks the recovery strategy and both the *target* and the currently
    *achievable* RTO/RPO so the RTO/RPO gap can be surfaced.
    """

    __tablename__ = "dr_plans"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    system_name: Mapped[str] = mapped_column(String(255))
    owner: Mapped[str] = mapped_column(String(255), default="Unassigned")
    tier: Mapped[str] = mapped_column(String(16), default="medium")  # low/medium/high/critical
    # backup_restore / pilot_light / warm_standby / hot_standby / active_active
    strategy: Mapped[str] = mapped_column(String(32), default="backup_restore")
    target_rto_hours: Mapped[int] = mapped_column(Integer, default=8)
    target_rpo_hours: Mapped[int] = mapped_column(Integer, default=1)
    actual_rto_hours: Mapped[int] = mapped_column(Integer, default=8)
    actual_rpo_hours: Mapped[int] = mapped_column(Integer, default=1)
    description: Mapped[str] = mapped_column(Text, default="")
    last_tested: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_test_result: Mapped[str] = mapped_column(String(16), default="untested")  # passed/failed/partial/untested
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(tz=timezone.utc)
    )


class User(Base):
    """An application user (for the auth flow)."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    name: Mapped[str] = mapped_column(String(255), default="")
    organization: Mapped[str] = mapped_column(String(255), default="")
    password_hash: Mapped[str] = mapped_column(String(255), default="")
    reset_token: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(tz=timezone.utc)
    )


# Human-readable labels for DR strategies, ordered weakest → strongest.
DR_STRATEGIES: list[tuple[str, str]] = [
    ("backup_restore", "Backup & Restore"),
    ("pilot_light", "Pilot Light"),
    ("warm_standby", "Warm Standby"),
    ("hot_standby", "Hot Standby"),
    ("active_active", "Active / Active"),
]
_STRATEGY_STRENGTH = {key: i for i, (key, _) in enumerate(DR_STRATEGIES)}


def init_db() -> None:
    Base.metadata.create_all(_engine)
    _seed_if_empty()


def save_document(
    *,
    file_name: str,
    business_owner: str,
    doc_type: str,
    size_bytes: int,
    word_count: int,
    overall_level: str,
    risk_score: int,
    compliance_pct: int,
    summary: str,
    findings: list[dict],
    gaps: list[dict],
    actions: list[str],
) -> str:
    doc_id = str(uuid.uuid4())
    with Session(_engine) as session:
        doc = Document(
            id=doc_id,
            file_name=file_name,
            business_owner=business_owner,
            doc_type=doc_type,
            size_bytes=size_bytes,
            word_count=word_count,
            overall_level=overall_level,
            risk_score=risk_score,
            compliance_pct=compliance_pct,
            summary=summary,
            findings_json=json.dumps(findings),
            gaps_json=json.dumps(gaps),
            actions_json=json.dumps(actions),
        )
        session.add(doc)
        session.commit()
    return doc_id


def list_documents() -> list[Document]:
    with Session(_engine) as session:
        stmt = select(Document).order_by(Document.created_at.desc())
        return list(session.scalars(stmt).all())


def get_document(doc_id: str) -> Document | None:
    with Session(_engine) as session:
        return session.get(Document, doc_id)


def delete_document(doc_id: str) -> bool:
    with Session(_engine) as session:
        doc = session.get(Document, doc_id)
        if not doc:
            return False
        session.delete(doc)
        session.commit()
        return True


def dashboard_stats() -> dict:
    """Aggregate stats for the dashboard."""
    with Session(_engine) as session:
        total = session.scalar(select(func.count()).select_from(Document)) or 0
        if total == 0:
            return {
                "total": 0,
                "avg_risk": 0,
                "critical": 0,
                "high": 0,
                "avg_compliance": 100,
            }
        avg_risk = session.scalar(select(func.avg(Document.risk_score))) or 0
        avg_comp = session.scalar(select(func.avg(Document.compliance_pct))) or 0
        critical = session.scalar(
            select(func.count()).where(Document.overall_level == "critical")
        ) or 0
        high = session.scalar(
            select(func.count()).where(Document.overall_level == "high")
        ) or 0
        return {
            "total": total,
            "avg_risk": int(round(avg_risk)),
            "critical": critical,
            "high": high,
            "avg_compliance": int(round(avg_comp)),
        }


# ── Findings aggregation ───────────────────────────────────────────────────

def all_findings() -> list[dict]:
    """Flatten every finding across every document, tagged with its document."""
    out: list[dict] = []
    for doc in list_documents():
        for f in doc.findings:
            out.append({
                **f,
                "doc_id": doc.id,
                "doc_name": doc.file_name,
                "owner": doc.business_owner,
                "created_at": doc.created_at,
            })
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    out.sort(key=lambda f: order.get(str(f.get("level", "low")).lower(), 4))
    return out


def findings_breakdown() -> dict:
    """Counts of findings by severity and by category."""
    findings = all_findings()
    by_level = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    by_category: dict[str, int] = {}
    for f in findings:
        lvl = str(f.get("level", "low")).lower()
        if lvl in by_level:
            by_level[lvl] += 1
        cat = f.get("category", "Other")
        by_category[cat] = by_category.get(cat, 0) + 1
    return {
        "total": len(findings),
        "by_level": by_level,
        "by_category": dict(sorted(by_category.items(), key=lambda kv: kv[1], reverse=True)),
    }


# ── Analytics ──────────────────────────────────────────────────────────────

def analytics() -> dict:
    """Aggregate trends and distributions for the analytics dashboard."""
    docs = list_documents()
    risk_dist = {"low": 0, "medium": 0, "high": 0, "critical": 0}
    type_dist: dict[str, int] = {}
    owner_dist: dict[str, int] = {}
    monthly: dict[str, dict] = {}

    for d in docs:
        if d.overall_level in risk_dist:
            risk_dist[d.overall_level] += 1
        type_dist[d.doc_type] = type_dist.get(d.doc_type, 0) + 1
        owner_dist[d.business_owner] = owner_dist.get(d.business_owner, 0) + 1
        month = d.created_at.strftime("%Y-%m")
        bucket = monthly.setdefault(month, {"count": 0, "risk_sum": 0})
        bucket["count"] += 1
        bucket["risk_sum"] += d.risk_score

    timeline = [
        {"month": m, "count": v["count"], "avg_risk": int(round(v["risk_sum"] / v["count"]))}
        for m, v in sorted(monthly.items())
    ]
    fb = findings_breakdown()
    return {
        "risk_distribution": risk_dist,
        "type_distribution": dict(sorted(type_dist.items(), key=lambda kv: kv[1], reverse=True)),
        "owner_distribution": dict(sorted(owner_dist.items(), key=lambda kv: kv[1], reverse=True)),
        "timeline": timeline,
        "findings_by_category": fb["by_category"],
        "findings_by_level": fb["by_level"],
        "total_documents": len(docs),
        "total_findings": fb["total"],
    }


# ── Resilience scoring ─────────────────────────────────────────────────────

def _band(score: int) -> str:
    if score >= 80:
        return "Strong"
    if score >= 60:
        return "Moderate"
    if score >= 40:
        return "Developing"
    return "At Risk"


def resilience() -> dict:
    """Composite resilience score across six domains (0-100, higher = better).

    Combines compliance posture, incident response, and the BCM/DRP pillars
    (Business Impact Analysis coverage, Disaster Recovery readiness, and
    continuity maturity).
    """
    stats = dashboard_stats()

    # Regulatory compliance: directly from average policy compliance.
    regulatory = int(stats["avg_compliance"])

    # Risk exposure: inverse of average document risk score.
    risk_exposure = int(100 - stats["avg_risk"])

    # Incident response: resolution rate, penalised for open critical incidents.
    inc = incident_stats()
    if inc["total"] == 0:
        incident_response = 85
    else:
        resolved_rate = inc["resolved"] / inc["total"]
        incident_response = int(round(100 * resolved_rate)) - inc["open_critical"] * 10
        incident_response = max(0, min(100, incident_response))

    # Operational continuity: share of plans that are active and recently tested.
    cont = continuity_stats()
    if cont["total"] == 0:
        continuity_maturity = 50
    else:
        ready = (cont["active"] + cont["tested"]) / (cont["total"] * 2)
        continuity_maturity = max(0, min(100, int(round(100 * ready))))

    # BIA coverage: share of business processes with recovery objectives defined
    # and within their MTPD (RTO must be below the tolerable disruption window).
    bia = bia_stats()
    if bia["total"] == 0:
        bia_coverage = 40
    else:
        bia_coverage = max(0, min(100, int(round(100 * bia["within_mtpd"] / bia["total"]))))

    # DR readiness: RTO/RPO attainment + recent successful tests.
    dr = dr_stats()
    if dr["total"] == 0:
        dr_readiness = 40
    else:
        attain = dr["meeting_targets"] / dr["total"]
        tested_ok = dr["tested_passed"] / dr["total"]
        dr_readiness = max(0, min(100, int(round(100 * (0.6 * attain + 0.4 * tested_ok)))))

    domains = [
        {"key": "regulatory", "name": "Regulatory Compliance", "score": regulatory,
         "detail": "Average policy compliance across analyzed documents."},
        {"key": "risk", "name": "Risk Exposure", "score": risk_exposure,
         "detail": "Inverse of the average contract risk score."},
        {"key": "incident", "name": "Incident Response", "score": incident_response,
         "detail": "Incident resolution rate, penalised for open critical incidents."},
        {"key": "bia", "name": "BIA Coverage", "score": bia_coverage,
         "detail": "Share of business processes whose RTO sits within their MTPD."},
        {"key": "dr", "name": "DR Readiness", "score": dr_readiness,
         "detail": "RTO/RPO target attainment plus recent successful DR tests."},
        {"key": "continuity", "name": "Continuity Maturity", "score": continuity_maturity,
         "detail": "Share of continuity plans that are active and recently tested."},
    ]
    for d in domains:
        d["band"] = _band(d["score"])

    overall = int(round(sum(d["score"] for d in domains) / len(domains)))
    return {
        "overall": overall,
        "band": _band(overall),
        "domains": domains,
    }


# ── Business Impact Analysis (BIA) CRUD ────────────────────────────────────

def add_business_process(*, name: str, department: str, criticality: str,
                         rto_hours: int, rpo_hours: int, mtpd_hours: int,
                         financial_impact_per_day: int, dependencies: str,
                         description: str) -> str:
    proc_id = str(uuid.uuid4())
    with Session(_engine) as session:
        session.add(BusinessProcess(
            id=proc_id, name=name, department=department, criticality=criticality,
            rto_hours=rto_hours, rpo_hours=rpo_hours, mtpd_hours=mtpd_hours,
            financial_impact_per_day=financial_impact_per_day,
            dependencies=dependencies, description=description,
        ))
        session.commit()
    return proc_id


def list_business_processes() -> list[BusinessProcess]:
    with Session(_engine) as session:
        stmt = select(BusinessProcess).order_by(BusinessProcess.created_at.desc())
        return list(session.scalars(stmt).all())


def delete_business_process(proc_id: str) -> bool:
    with Session(_engine) as session:
        proc = session.get(BusinessProcess, proc_id)
        if not proc:
            return False
        session.delete(proc)
        session.commit()
        return True


def bia_stats() -> dict:
    procs = list_business_processes()
    total = len(procs)
    within_mtpd = sum(1 for p in procs if p.rto_hours <= p.mtpd_hours)
    critical = sum(1 for p in procs if p.criticality == "critical")
    exposure = sum(p.financial_impact_per_day for p in procs)
    return {
        "total": total,
        "within_mtpd": within_mtpd,
        "breaching_mtpd": total - within_mtpd,
        "critical": critical,
        "daily_exposure": exposure,
    }


# ── Disaster Recovery (DRP) CRUD ───────────────────────────────────────────

def add_dr_plan(*, system_name: str, owner: str, tier: str, strategy: str,
                target_rto_hours: int, target_rpo_hours: int,
                actual_rto_hours: int, actual_rpo_hours: int,
                description: str) -> str:
    plan_id = str(uuid.uuid4())
    with Session(_engine) as session:
        session.add(DRPlan(
            id=plan_id, system_name=system_name, owner=owner, tier=tier,
            strategy=strategy, target_rto_hours=target_rto_hours,
            target_rpo_hours=target_rpo_hours, actual_rto_hours=actual_rto_hours,
            actual_rpo_hours=actual_rpo_hours, description=description,
        ))
        session.commit()
    return plan_id


def list_dr_plans() -> list[DRPlan]:
    with Session(_engine) as session:
        stmt = select(DRPlan).order_by(DRPlan.created_at.desc())
        return list(session.scalars(stmt).all())


def delete_dr_plan(plan_id: str) -> bool:
    with Session(_engine) as session:
        plan = session.get(DRPlan, plan_id)
        if not plan:
            return False
        session.delete(plan)
        session.commit()
        return True


def record_dr_test(plan_id: str, result: str) -> bool:
    with Session(_engine) as session:
        plan = session.get(DRPlan, plan_id)
        if not plan:
            return False
        plan.last_tested = datetime.now(tz=timezone.utc)
        plan.last_test_result = result if result in ("passed", "failed", "partial") else "partial"
        session.commit()
        return True


def dr_meets_target(plan: DRPlan) -> bool:
    return plan.actual_rto_hours <= plan.target_rto_hours and plan.actual_rpo_hours <= plan.target_rpo_hours


def dr_stats() -> dict:
    plans = list_dr_plans()
    total = len(plans)
    meeting = sum(1 for p in plans if dr_meets_target(p))
    tested_passed = sum(1 for p in plans if p.last_test_result == "passed")
    untested = sum(1 for p in plans if p.last_tested is None)
    return {
        "total": total,
        "meeting_targets": meeting,
        "at_risk": total - meeting,
        "tested_passed": tested_passed,
        "untested": untested,
    }


def rto_rpo_gaps() -> list[dict]:
    """RTO/RPO gap analysis across DR plans (target vs achievable)."""
    out: list[dict] = []
    for p in list_dr_plans():
        rto_gap = p.actual_rto_hours - p.target_rto_hours
        rpo_gap = p.actual_rpo_hours - p.target_rpo_hours
        out.append({
            "system_name": p.system_name,
            "tier": p.tier,
            "target_rto": p.target_rto_hours,
            "actual_rto": p.actual_rto_hours,
            "rto_gap": rto_gap,
            "target_rpo": p.target_rpo_hours,
            "actual_rpo": p.actual_rpo_hours,
            "rpo_gap": rpo_gap,
            "meets": rto_gap <= 0 and rpo_gap <= 0,
        })
    out.sort(key=lambda g: (g["meets"], -(g["rto_gap"] + g["rpo_gap"])))
    return out


# ── User / auth helpers ────────────────────────────────────────────────────

def create_user(*, email: str, name: str, organization: str, password_hash: str) -> str | None:
    """Create a user; returns the id, or None if the email already exists."""
    email = email.strip().lower()
    with Session(_engine) as session:
        existing = session.scalar(select(User).where(User.email == email))
        if existing:
            return None
        user_id = str(uuid.uuid4())
        session.add(User(
            id=user_id, email=email, name=name,
            organization=organization, password_hash=password_hash,
        ))
        session.commit()
        return user_id


def get_user_by_email(email: str) -> User | None:
    with Session(_engine) as session:
        return session.scalar(select(User).where(User.email == email.strip().lower()))


def set_reset_token(email: str, token: str | None) -> bool:
    with Session(_engine) as session:
        user = session.scalar(select(User).where(User.email == email.strip().lower()))
        if not user:
            return False
        user.reset_token = token
        session.commit()
        return True


def get_user_by_reset_token(token: str) -> User | None:
    if not token:
        return None
    with Session(_engine) as session:
        return session.scalar(select(User).where(User.reset_token == token))


def update_password(user_id: str, password_hash: str) -> bool:
    with Session(_engine) as session:
        user = session.get(User, user_id)
        if not user:
            return False
        user.password_hash = password_hash
        user.reset_token = None
        session.commit()
        return True


# ── Incident CRUD ──────────────────────────────────────────────────────────

def add_incident(*, title: str, category: str, severity: str, status: str,
                 reported_by: str, description: str) -> str:
    inc_id = str(uuid.uuid4())
    resolved = datetime.now(tz=timezone.utc) if status == "resolved" else None
    with Session(_engine) as session:
        session.add(Incident(
            id=inc_id, title=title, category=category, severity=severity,
            status=status, reported_by=reported_by, description=description,
            resolved_at=resolved,
        ))
        session.commit()
    return inc_id


def list_incidents() -> list[Incident]:
    with Session(_engine) as session:
        stmt = select(Incident).order_by(Incident.created_at.desc())
        return list(session.scalars(stmt).all())


def delete_incident(inc_id: str) -> bool:
    with Session(_engine) as session:
        inc = session.get(Incident, inc_id)
        if not inc:
            return False
        session.delete(inc)
        session.commit()
        return True


def incident_stats() -> dict:
    incs = list_incidents()
    total = len(incs)
    resolved = sum(1 for i in incs if i.status == "resolved")
    open_count = sum(1 for i in incs if i.status in ("open", "investigating"))
    open_critical = sum(1 for i in incs if i.status != "resolved" and i.severity == "critical")
    return {
        "total": total,
        "resolved": resolved,
        "open": open_count,
        "open_critical": open_critical,
    }


# ── Continuity-plan CRUD ───────────────────────────────────────────────────

def add_continuity_plan(*, name: str, owner: str, criticality: str, status: str,
                        rto_hours: int, rpo_hours: int, description: str) -> str:
    plan_id = str(uuid.uuid4())
    with Session(_engine) as session:
        session.add(ContinuityPlan(
            id=plan_id, name=name, owner=owner, criticality=criticality,
            status=status, rto_hours=rto_hours, rpo_hours=rpo_hours,
            description=description,
        ))
        session.commit()
    return plan_id


def list_continuity_plans() -> list[ContinuityPlan]:
    with Session(_engine) as session:
        stmt = select(ContinuityPlan).order_by(ContinuityPlan.created_at.desc())
        return list(session.scalars(stmt).all())


def delete_continuity_plan(plan_id: str) -> bool:
    with Session(_engine) as session:
        plan = session.get(ContinuityPlan, plan_id)
        if not plan:
            return False
        session.delete(plan)
        session.commit()
        return True


def mark_plan_tested(plan_id: str) -> bool:
    with Session(_engine) as session:
        plan = session.get(ContinuityPlan, plan_id)
        if not plan:
            return False
        plan.last_tested = datetime.now(tz=timezone.utc)
        if plan.status == "draft":
            plan.status = "active"
        session.commit()
        return True


def continuity_stats() -> dict:
    plans = list_continuity_plans()
    total = len(plans)
    active = sum(1 for p in plans if p.status == "active")
    tested = sum(1 for p in plans if p.last_tested is not None)
    return {"total": total, "active": active, "tested": tested}


# ── Seed data ──────────────────────────────────────────────────────────────

def _seed_if_empty() -> None:
    """Populate a few sample records on first run."""
    with Session(_engine) as session:
        has_incidents = session.scalar(select(func.count()).select_from(Incident)) or 0
        has_plans = session.scalar(select(func.count()).select_from(ContinuityPlan)) or 0
        has_procs = session.scalar(select(func.count()).select_from(BusinessProcess)) or 0
        has_dr = session.scalar(select(func.count()).select_from(DRPlan)) or 0

    if not has_procs:
        add_business_process(name="Online Payments", department="Finance", criticality="critical",
                             rto_hours=2, rpo_hours=0, mtpd_hours=4, financial_impact_per_day=250000,
                             dependencies="Payment gateway, core banking API, fraud service",
                             description="Customer-facing payment capture and settlement.")
        add_business_process(name="Customer Support Desk", department="Operations", criticality="high",
                             rto_hours=8, rpo_hours=4, mtpd_hours=24, financial_impact_per_day=40000,
                             dependencies="CRM, telephony, knowledge base",
                             description="Inbound support across phone, chat, and email.")
        add_business_process(name="Monthly Payroll Run", department="HR", criticality="high",
                             rto_hours=24, rpo_hours=24, mtpd_hours=72, financial_impact_per_day=15000,
                             dependencies="HRIS vendor, banking file transfer",
                             description="Salary calculation and disbursement.")
        # Deliberately breaches MTPD (RTO 96h > MTPD 48h) to demonstrate the gap.
        add_business_process(name="Regulatory Reporting", department="Compliance", criticality="medium",
                             rto_hours=96, rpo_hours=24, mtpd_hours=48, financial_impact_per_day=8000,
                             dependencies="Data warehouse, regulator portal",
                             description="Periodic filings to regulators.")

    if not has_dr:
        add_dr_plan(system_name="Core Banking Platform", owner="Infrastructure", tier="critical",
                    strategy="active_active", target_rto_hours=1, target_rpo_hours=0,
                    actual_rto_hours=1, actual_rpo_hours=0,
                    description="Multi-region active/active with synchronous replication.")
        add_dr_plan(system_name="CRM (Salesforce sync)", owner="IT Services", tier="high",
                    strategy="warm_standby", target_rto_hours=4, target_rpo_hours=1,
                    actual_rto_hours=6, actual_rpo_hours=2,
                    description="Warm standby in secondary region; replication lag under review.")
        add_dr_plan(system_name="Data Warehouse", owner="Data Platform", tier="medium",
                    strategy="backup_restore", target_rto_hours=12, target_rpo_hours=6,
                    actual_rto_hours=18, actual_rpo_hours=6,
                    description="Nightly backups; restore tested quarterly.")

    if not has_incidents:
        add_incident(title="Vendor data breach notification", category="Data Privacy",
                     severity="high", status="investigating", reported_by="Security Ops",
                     description="Third-party processor reported a potential exposure of customer records; DPA breach clause triggered.")
        add_incident(title="Auto-renewal missed on SaaS contract", category="Contractual",
                     severity="medium", status="resolved", reported_by="Procurement",
                     description="Non-renewal notice window lapsed; renegotiated with vendor at prior pricing.")
        add_incident(title="Audit log retention below policy", category="Operational",
                     severity="low", status="open", reported_by="IT Compliance",
                     description="Log retention configured to 30 days vs. 90-day policy requirement.")

    if not has_plans:
        add_continuity_plan(name="Core Platform Disaster Recovery", owner="Infrastructure",
                            criticality="critical", status="active", rto_hours=4, rpo_hours=1,
                            description="Failover to secondary region for the primary customer-facing platform.")
        add_continuity_plan(name="Payroll Continuity Plan", owner="Finance",
                            criticality="high", status="under_review", rto_hours=24, rpo_hours=8,
                            description="Manual payroll fallback procedure if the HRIS vendor is unavailable.")
        add_continuity_plan(name="Customer Support Continuity", owner="Operations",
                            criticality="medium", status="draft", rto_hours=8, rpo_hours=4,
                            description="Redirect support to backup contact centre during outages.")
