"""Database models and session handling (SQLAlchemy 2.0)."""

from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import JSON, Float, ForeignKey, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker


def _now() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class JobStatus(StrEnum):
    NEW = "new"
    SCORED = "scored"
    APPROVED = "approved"
    REJECTED = "rejected"
    APPLIED = "applied"


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    fingerprint: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    source: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(300))
    company: Mapped[str] = mapped_column(String(200))
    location: Mapped[str] = mapped_column(String(200), default="")
    url: Mapped[str] = mapped_column(String(1000))
    description: Mapped[str] = mapped_column(Text, default="")
    published_at: Mapped[datetime | None]
    deadline: Mapped[datetime | None]
    status: Mapped[JobStatus] = mapped_column(String(16), default=JobStatus.NEW)
    created_at: Mapped[datetime] = mapped_column(default=_now)

    assessment: Mapped["Assessment | None"] = relationship(
        back_populates="job", cascade="all, delete-orphan", uselist=False
    )
    feedback: Mapped[list["Feedback"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )
    application: Mapped["ApplicationDraft | None"] = relationship(
        back_populates="job", cascade="all, delete-orphan", uselist=False
    )


class Assessment(Base):
    """One scoring run: the model's per-criterion ratings plus the computed total."""

    __tablename__ = "assessments"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), unique=True)
    total: Mapped[float] = mapped_column(Float)
    decision: Mapped[str] = mapped_column(String(16))
    ratings: Mapped[dict] = mapped_column(JSON)  # criterion -> {rating, evidence}
    reasons_to_apply: Mapped[list] = mapped_column(JSON, default=list)
    skill_gaps: Mapped[list] = mapped_column(JSON, default=list)
    strategy: Mapped[str] = mapped_column(Text, default="")
    model: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(default=_now)

    job: Mapped[Job] = relationship(back_populates="assessment")


class Feedback(Base):
    """Every approve or reject, with a reason. Feeds weight tuning later."""

    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"))
    action: Mapped[str] = mapped_column(String(16))
    reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(default=_now)

    job: Mapped[Job] = relationship(back_populates="feedback")


class ApplicationDraft(Base):
    """Tailored CV and cover letter for one job. Edited by you before approval."""

    __tablename__ = "application_drafts"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), unique=True)
    cv_markdown: Mapped[str] = mapped_column(Text)
    letter_markdown: Mapped[str] = mapped_column(Text)
    style_issues: Mapped[list] = mapped_column(JSON, default=list)
    dropped: Mapped[list] = mapped_column(JSON, default=list)
    edited: Mapped[bool] = mapped_column(default=False)
    model: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(default=_now)
    updated_at: Mapped[datetime] = mapped_column(default=_now, onupdate=_now)

    job: Mapped[Job] = relationship(back_populates="application")


def make_session_factory(database_url: str) -> sessionmaker:
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    engine = create_engine(database_url, connect_args=connect_args)
    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)
