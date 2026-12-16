from types import SimpleNamespace

from career_agent.agents.drafting import (
    CVBullet,
    CVPlan,
    CVRole,
    DraftingAgent,
    JobText,
    Letter,
    render_cv,
    verify_cv,
)
from career_agent.agents.style import check_letter
from career_agent.profile import Bullet, Project, Role

JOB = JobText("AI Engineer", "Acme", "Helsinki", "Build LLM agents with Python.")


def _with_history(profile):
    return profile.model_copy(
        update={
            "experience": [
                Role(
                    id="ex",
                    title="Developer",
                    organisation="Example Oy",
                    period="2022 - 2025",
                    bullets=[
                        Bullet(id="ex-1", text="Built a tool used by 40 consultants."),
                        Bullet(id="ex-2", text="Cut reporting time by 2 hours a week."),
                    ],
                )
            ],
            "projects": [
                Project(id="thesis", name="Thesis", description="AI-assisted evaluation.")
            ],
            "voice_samples": ["Hey, quick one: shipped the fix, tests are green."],
        }
    )


def _plan(**over):
    base = dict(
        headline="AI engineer",
        summary="Builds practical LLM tools.",
        skills=["python", "React", "Kubernetes"],
        roles=[
            CVRole(
                role_id="ex",
                bullets=[
                    CVBullet(
                        source_id="ex-1", text="Built an internal tool adopted by 40 consultants."
                    ),
                    CVBullet(source_id="ex-2", text="Cut reporting time by 5 hours a week."),
                    CVBullet(source_id="ex-9", text="Led a team of 12."),
                ],
            )
        ],
        project_ids=["thesis", "made-up"],
    )
    base.update(over)
    return CVPlan(**base)


def test_verify_cv_never_adds_facts(profile):
    p = _with_history(profile)
    plan, dropped = verify_cv(_plan(), p)
    assert plan.skills == ["Python", "React"]  # Kubernetes is not in the profile
    texts = [b.text for b in plan.roles[0].bullets]
    assert texts[0] == "Built an internal tool adopted by 40 consultants."  # rephrase kept
    assert texts[1] == "Cut reporting time by 2 hours a week."  # number changed -> original
    assert len(texts) == 2  # invented bullet dropped
    assert plan.project_ids == ["thesis"]
    assert any("Kubernetes" in d for d in dropped)
    assert any("ex-9" in d for d in dropped)


def test_unknown_role_dropped(profile):
    plan, dropped = verify_cv(_plan(roles=[CVRole(role_id="ghost", bullets=[])]), profile)
    assert plan.roles == [] and dropped


def test_render_cv_has_sections(profile):
    p = _with_history(profile)
    plan, _ = verify_cv(_plan(), p)
    md = render_cv(plan, p)
    assert md.startswith("# Test Candidate")
    assert "## Experience" in md and "### Developer, Example Oy" in md
    assert "## Projects" in md


GOOD = (
    "Acme's post about putting agents into real customer workflows caught my eye. "
    "That's the part of this work I enjoy most. " * 12
)


def test_style_flags_stock_phrases_and_dashes():
    bad = "I am writing to express my interest — I am passionate about AI at Acme."
    issues = check_letter(bad, "Acme")
    assert any("i am writing to express" in i for i in issues)
    assert any("passionate about" in i for i in issues)
    assert any("dashes" in i for i in issues)
    assert any("too short" in i for i in issues)


def test_style_requires_company_name():
    assert any("never names" in i for i in check_letter(GOOD.replace("Acme", "X"), "Acme"))
    assert check_letter(GOOD, "Acme") == []


class SeqClient:
    """Returns queued parsed outputs in order and records every request."""

    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.calls = []

        def parse(**kw):
            self.calls.append(kw)
            return SimpleNamespace(parsed_output=self.outputs.pop(0), stop_reason="end_turn")

        self.beta = SimpleNamespace(messages=SimpleNamespace(parse=parse))


def test_letter_gets_one_revision_when_style_fails(profile):
    p = _with_history(profile)
    weak = Letter(greeting="Dear team,", paragraphs=["I am thrilled to apply."], sign_off="Best,")
    strong = Letter(greeting="Hi Acme team,", paragraphs=[GOOD], sign_off="Best,")
    client = SeqClient([_plan(), weak, strong])
    draft = DraftingAgent("claude-opus-5-5", client=client).draft(p, JOB)
    assert len(client.calls) == 3
    revision_prompt = client.calls[2]["messages"][0]["content"]
    assert "<previous_draft>" in revision_prompt and "i am thrilled" in revision_prompt
    assert draft.style_issues == []
    assert draft.letter_markdown.startswith("Hi Acme team,")
    assert draft.letter_markdown.rstrip().endswith("Test Candidate")
    # writing samples reach the letter prompt, posting is fenced as data
    assert "shipped the fix" in client.calls[1]["messages"][0]["content"]
    assert "<posting>" in client.calls[1]["messages"][0]["content"]
