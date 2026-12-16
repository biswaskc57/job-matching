"""Candidate profile: CV facts and preferences the agents match against."""

from pathlib import Path

import yaml
from pydantic import BaseModel, Field


class Profile(BaseModel):
    name: str
    headline: str
    summary: str
    skills: list[str]
    experience: list[str] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    target_roles: list[str]
    locations_ranked: list[str]
    salary_target: str | None = None
    hard_constraints: list[str] = Field(default_factory=list)

    def as_prompt_text(self) -> str:
        return yaml.safe_dump(self.model_dump(), sort_keys=False, allow_unicode=True)


def load_profile(path: str | Path) -> Profile:
    with open(path, encoding="utf-8") as f:
        return Profile.model_validate(yaml.safe_load(f))
