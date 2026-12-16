import pytest
from fastapi.testclient import TestClient

from career_agent.api import main
from career_agent.db import Assessment, Job, make_session_factory


@pytest.fixture
def client(tmp_path):
    factory = make_session_factory(f"sqlite:///{tmp_path}/t.db")
    with factory() as s:
        high = Job(fingerprint="a", source="x", title="AI Engineer", company="Acme", url="u")
        high.assessment = Assessment(total=88, decision="alert", ratings={}, model="m")
        low = Job(fingerprint="b", source="x", title="Java Dev", company="Beta", url="u")
        low.assessment = Assessment(total=50, decision="archive", ratings={}, model="m")
        s.add_all([high, low])
        s.commit()

    def override():
        with factory() as s:
            yield s

    main.app.dependency_overrides[main.get_session] = override
    yield TestClient(main.app)
    main.app.dependency_overrides.clear()


def test_jobs_ranked_by_score(client):
    jobs = client.get("/jobs").json()
    assert [j["title"] for j in jobs] == ["AI Engineer", "Java Dev"]


def test_min_score_filter(client):
    assert len(client.get("/jobs", params={"min_score": 75}).json()) == 1


def test_approve_records_feedback(client):
    r = client.post("/jobs/1/approve", json={"reason": "great fit"})
    assert r.status_code == 200 and r.json()["status"] == "approved"


def test_unknown_job_404(client):
    assert client.post("/jobs/99/reject", json={}).status_code == 404


def test_draft_edit_marks_edited(client):
    from career_agent.db import ApplicationDraft

    # attach a draft directly through the overridden session
    gen = main.app.dependency_overrides[main.get_session]()
    s = next(gen)
    s.add(ApplicationDraft(job_id=1, cv_markdown="cv", letter_markdown="letter", model="m"))
    s.commit()
    assert client.get("/jobs/1/draft").json()["edited"] is False
    r = client.put("/jobs/1/draft", json={"letter_markdown": "my words"})
    assert r.status_code == 200
    assert r.json()["edited"] is True and r.json()["letter_markdown"] == "my words"
    assert client.get("/jobs/2/draft").status_code == 404
