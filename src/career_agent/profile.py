"""Candidate profile: the master CV and preferences the agents work from.

The profile is the single source of truth. Tailored CVs may select, reorder and
rephrase what is here, but never add facts that are not here.
"""

from pathlib import Path

import yaml
from pydantic import BaseModel, Field


class Bullet(BaseModel):
    id: str
    text: str


class Role(BaseModel):
    id: str
    title: str
    organisation: str
    period: str
    location: str = ""
    bullets: list[Bullet] = Field(default_factory=list)


class Project(BaseModel):
    id: str
    name: str
    description: str
    link: str = ""


class Contact(BaseModel):
    email: str = ""
    phone: str = ""
    location: str = ""
    links: list[str] = Field(default_factory=list)


class Profile(BaseModel):
    name: str
    headline: str
    summary: str
    skills: list[str]
    contact: Contact = Field(default_factory=Contact)
    experience: list[Role] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    target_roles: list[str]
    locations_ranked: list[str]
    salary_target: str | None = None
    hard_constraints: list[str] = Field(default_factory=list)
    # Things you have actually written (emails, a LinkedIn post, an old cover
    # letter). The drafting agent copies the voice, not the content.
    voice_samples: list[str] = Field(default_factory=list)
    # Why you care about this field, in your own words. Gives letters a real story.
    motivation: str = ""

    def as_prompt_text(self) -> str:
        return yaml.safe_dump(
            self.model_dump(exclude={"voice_samples"}), sort_keys=False, allow_unicode=True
        )

    def bullet_ids(self) -> set[str]:
        return {b.id for r in self.experience for b in r.bullets}

    def role(self, role_id: str) -> Role | None:
        return next((r for r in self.experience if r.id == role_id), None)


def load_profile(path: str | Path) -> Profile:
    with open(path, encoding="utf-8") as f:
        return Profile.model_validate(yaml.safe_load(f))
