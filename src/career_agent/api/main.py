"""REST API for the review dashboard. Nothing here sends an application:
approving only marks a job approved; the apply step (milestone 6) acts on that."""

from collections.abc import Iterator
from datetime import datetime
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from ..config import get_settings
from ..db import ApplicationDraft, Assessment, Feedback, Job, JobStatus, make_session_factory

app = FastAPI(title="Career Agent", version="0.1.0")
_factory: sessionmaker | None = None


def get_session() -> Iterator[Session]:
    global _factory
    if _factory is None:
        _factory = make_session_factory(get_settings().database_url)
    with _factory() as s:
        yield s


SessionDep = Annotated[Session, Depends(get_session)]


class JobOut(BaseModel):
    id: int
    title: str
    company: str
    location: str
    url: str
    source: str
    status: str
    published_at: datetime | None
    score: float | None
    decision: str | None


class JobDetail(JobOut):
    description: str
    ratings: dict | None
    reasons_to_apply: list[str]
    skill_gaps: list[str]
    strategy: str


class ReviewIn(BaseModel):
    reason: str = ""


def _out(job: Job) -> dict:
    a = job.assessment
    return dict(
        id=job.id,
        title=job.title,
        company=job.company,
        location=job.location,
        url=job.url,
        source=job.source,
        status=job.status,
        published_at=job.published_at,
        score=a.total if a else None,
        decision=a.decision if a else None,
    )


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.get("/jobs", response_model=list[JobOut])
def list_jobs(session: SessionDep, min_score: float = 0, status: str | None = None):
    q = select(Job).options(selectinload(Job.assessment)).outerjoin(Assessment)
    if status:
        q = q.where(Job.status == status)
    if min_score > 0:
        q = q.where(Assessment.total >= min_score)
    q = q.order_by(Assessment.total.desc().nulls_last(), Job.created_at.desc())
    return [_out(j) for j in session.scalars(q).all()]


@app.get("/jobs/{job_id}", response_model=JobDetail)
def get_job(job_id: int, session: SessionDep):
    job = session.get(Job, job_id)
    if not job:
        raise HTTPException(404, "job not found")
    a = job.assessment
    return JobDetail(
        **_out(job),
        description=job.description,
        ratings=a.ratings if a else None,
        reasons_to_apply=a.reasons_to_apply if a else [],
        skill_gaps=a.skill_gaps if a else [],
        strategy=a.strategy if a else "",
    )


def _review(job_id: int, action: JobStatus, body: ReviewIn | None, session: Session) -> JobOut:
    body = body or ReviewIn()
    job = session.get(Job, job_id)
    if not job:
        raise HTTPException(404, "job not found")
    if job.status == JobStatus.APPLIED:
        raise HTTPException(409, "already applied")
    job.status = action
    session.add(Feedback(job_id=job.id, action=action, reason=body.reason))
    session.commit()
    return JobOut(**_out(job))


@app.post("/jobs/{job_id}/approve", response_model=JobOut)
def approve(job_id: int, session: SessionDep, body: ReviewIn | None = None):
    return _review(job_id, JobStatus.APPROVED, body, session)


@app.post("/jobs/{job_id}/reject", response_model=JobOut)
def reject(job_id: int, session: SessionDep, body: ReviewIn | None = None):
    return _review(job_id, JobStatus.REJECTED, body, session)


class DraftOut(BaseModel):
    job_id: int
    cv_markdown: str
    letter_markdown: str
    style_issues: list[str]
    dropped: list[str]
    edited: bool
    model: str
    updated_at: datetime


class DraftEdit(BaseModel):
    cv_markdown: str | None = None
    letter_markdown: str | None = None


def _draft_out(d: ApplicationDraft) -> DraftOut:
    return DraftOut(
        job_id=d.job_id,
        cv_markdown=d.cv_markdown,
        letter_markdown=d.letter_markdown,
        style_issues=d.style_issues,
        dropped=d.dropped,
        edited=d.edited,
        model=d.model,
        updated_at=d.updated_at,
    )


@app.get("/jobs/{job_id}/draft", response_model=DraftOut)
def get_draft(job_id: int, session: SessionDep):
    job = session.get(Job, job_id)
    if not job or not job.application:
        raise HTTPException(404, "no draft for this job")
    return _draft_out(job.application)


@app.put("/jobs/{job_id}/draft", response_model=DraftOut)
def edit_draft(job_id: int, body: DraftEdit, session: SessionDep):
    """Save your own edits. Edited drafts are never overwritten by the agent."""
    job = session.get(Job, job_id)
    if not job or not job.application:
        raise HTTPException(404, "no draft for this job")
    d = job.application
    if body.cv_markdown is not None:
        d.cv_markdown = body.cv_markdown
    if body.letter_markdown is not None:
        d.letter_markdown = body.letter_markdown
    d.edited = True
    session.commit()
    return _draft_out(d)
