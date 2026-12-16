import pytest

from career_agent.profile import Profile


@pytest.fixture
def profile() -> Profile:
    return Profile(
        name="Test Candidate",
        headline="AI engineer",
        summary="Builds LLM apps.",
        skills=["Python", "FastAPI", "React"],
        target_roles=["AI Engineer"],
        locations_ranked=["Finland", "Remote (Europe)"],
    )
