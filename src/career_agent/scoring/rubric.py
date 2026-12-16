"""Deterministic weighted scoring.

The LLM rates each criterion from 0 to 100 and cites evidence. This module turns
those ratings into one score with fixed weights, so the result is reproducible,
explainable and testable without calling a model.
"""

from dataclasses import dataclass
from enum import StrEnum


class Criterion(StrEnum):
    TECHNICAL = "technical_skills"
    CAREER = "career_direction"
    LOCATION = "location"
    EXPERIENCE = "experience"
    GROWTH = "growth"
    SALARY = "salary_benefits"


DEFAULT_WEIGHTS: dict[Criterion, float] = {
    Criterion.TECHNICAL: 0.30,
    Criterion.CAREER: 0.25,
    Criterion.LOCATION: 0.15,
    Criterion.EXPERIENCE: 0.10,
    Criterion.GROWTH: 0.10,
    Criterion.SALARY: 0.10,
}


class Decision(StrEnum):
    ALERT = "alert"  # shortlist and notify right away
    SHORTLIST = "shortlist"  # draft an application, show in the review queue
    ARCHIVE = "archive"  # keep, searchable, no draft


@dataclass(frozen=True)
class ScoreResult:
    total: float
    decision: Decision
    breakdown: dict[Criterion, float]


def validate_weights(weights: dict[Criterion, float]) -> None:
    missing = set(Criterion) - set(weights)
    if missing:
        raise ValueError(f"missing weights for: {sorted(missing)}")
    if any(w < 0 for w in weights.values()):
        raise ValueError("weights must be non-negative")
    if abs(sum(weights.values()) - 1.0) > 1e-6:
        raise ValueError(f"weights must sum to 1.0, got {sum(weights.values()):.4f}")


def score(
    ratings: dict[Criterion, float],
    weights: dict[Criterion, float] | None = None,
    shortlist_threshold: float = 75.0,
    alert_threshold: float = 85.0,
) -> ScoreResult:
    """Combine per-criterion ratings (0-100) into a weighted total and a decision.

    A criterion the model could not judge (for example, no salary in the ad) can be
    left out: its weight is spread over the rated criteria, so missing data neither
    rewards nor punishes a job.
    """
    weights = weights or DEFAULT_WEIGHTS
    validate_weights(weights)
    for c, r in ratings.items():
        if not 0 <= r <= 100:
            raise ValueError(f"rating for {c} must be 0-100, got {r}")
    if not ratings:
        raise ValueError("at least one criterion must be rated")

    rated_weight = sum(weights[c] for c in ratings)
    if rated_weight == 0:
        raise ValueError("rated criteria carry no weight")
    total = round(sum(weights[c] * r for c, r in ratings.items()) / rated_weight, 1)

    if total >= alert_threshold:
        decision = Decision.ALERT
    elif total >= shortlist_threshold:
        decision = Decision.SHORTLIST
    else:
        decision = Decision.ARCHIVE
    return ScoreResult(total=total, decision=decision, breakdown=dict(ratings))
