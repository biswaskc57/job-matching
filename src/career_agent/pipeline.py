"""Daily pipeline: fetch from sources, dedupe, store, score new jobs."""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from .agents.drafting import DraftingAgent, JobText
from .agents.matching import MatchingAgent
from .db import ApplicationDraft, Assessment, Job, JobStatus
from .profile import Profile
from .sources.base import JobSource, dedupe

log = logging.getLogger(__name__)


def ingest(session: Session, sources: list[JobSource]) -> list[Job]:
    """Fetch every source and store jobs not seen before. Returns the new jobs."""
    raw = []
    for src in sources:
        try:
            raw.extend(src.fetch())
        except Exception:  # one broken source must not stop the morning run
            log.exception("source %s failed", src.name)
    fresh = []
    for rj in dedupe(raw):
        fp = rj.fingerprint()
        if session.scalar(select(Job.id).where(Job.fingerprint == fp)):
            continue
        job = Job(
            fingerprint=fp,
            source=rj.source,
            title=rj.title,
            company=rj.company,
            location=rj.location,
            url=rj.url,
            description=rj.description,
            published_at=rj.published_at,
            deadline=rj.deadline,
        )
        session.add(job)
        fresh.append(job)
    session.commit()
    return fresh


def score_new(session: Session, agent: MatchingAgent, profile: Profile) -> int:
    jobs = session.scalars(select(Job).where(Job.status == JobStatus.NEW)).all()
    done = 0
    for job in jobs:
        try:
            out = agent.assess(profile, job.title, job.company, job.location, job.description)
        except Exception:
            log.exception("scoring failed for job %s", job.id)
            continue
        a = out.assessment
        job.assessment = Assessment(
            total=out.result.total,
            decision=out.result.decision,
            ratings={r.criterion: {"rating": r.rating, "evidence": r.evidence} for r in a.ratings},
            reasons_to_apply=a.reasons_to_apply,
            skill_gaps=a.skill_gaps,
            strategy=a.application_strategy,
            model=out.model,
        )
        job.status = JobStatus.SCORED
        session.commit()
        done += 1
    return done


def draft_for_job(session: Session, agent: DraftingAgent, profile: Profile, job: Job) -> None:
    d = agent.draft(profile, JobText(job.title, job.company, job.location, job.description))
    if job.application is None:
        job.application = ApplicationDraft(cv_markdown="", letter_markdown="", model=agent.model)
    a = job.application
    a.cv_markdown, a.letter_markdown = d.cv_markdown, d.letter_markdown
    a.style_issues, a.dropped, a.edited, a.model = d.style_issues, d.dropped, False, agent.model
    session.commit()


def draft_shortlisted(session: Session, agent: DraftingAgent, profile: Profile) -> int:
    """Draft an application for every scored job at or above the shortlist line."""
    jobs = session.scalars(
        select(Job)
        .join(Assessment)
        .where(Job.status == JobStatus.SCORED, Assessment.decision.in_(["shortlist", "alert"]))
    ).all()
    done = 0
    for job in jobs:
        if job.application is not None:
            continue
        try:
            draft_for_job(session, agent, profile, job)
            done += 1
        except Exception:
            log.exception("drafting failed for job %s", job.id)
    return done
