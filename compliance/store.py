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


def init_db() -> None:
    Base.metadata.create_all(_engine)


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
