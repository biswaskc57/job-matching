import pytest

from career_agent.scoring.rubric import DEFAULT_WEIGHTS, Criterion, Decision, score

ALL = {
    Criterion.TECHNICAL: 85,
    Criterion.CAREER: 90,
    Criterion.LOCATION: 100,
    Criterion.EXPERIENCE: 65,
    Criterion.GROWTH: 90,
    Criterion.SALARY: 70,
}


def test_default_weights_sum_to_one():
    assert sum(DEFAULT_WEIGHTS.values()) == pytest.approx(1.0)


def test_reference_example_scores_85_5():
    r = score(ALL)
    assert r.total == 85.5
    assert r.decision == Decision.ALERT


def test_missing_criterion_is_reweighted_not_zeroed():
    ratings = {c: 80.0 for c in Criterion if c != Criterion.SALARY}
    assert score(ratings).total == 80.0


@pytest.mark.parametrize(
    "value,decision",
    [(85, Decision.ALERT), (75, Decision.SHORTLIST), (74.9, Decision.ARCHIVE)],
)
def test_thresholds(value, decision):
    assert score({c: value for c in Criterion}).decision == decision


def test_rejects_out_of_range_rating():
    with pytest.raises(ValueError):
        score({Criterion.TECHNICAL: 120})


def test_rejects_bad_weights():
    bad = dict(DEFAULT_WEIGHTS)
    bad[Criterion.TECHNICAL] = 0.5
    with pytest.raises(ValueError):
        score(ALL, weights=bad)
