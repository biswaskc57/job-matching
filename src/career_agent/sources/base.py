"""Common shape for job postings coming from any source."""

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol


@dataclass
class RawJob:
    source: str
    title: str
    company: str
    url: str
    location: str = ""
    description: str = ""
    published_at: datetime | None = None
    deadline: datetime | None = None
    extra: dict = field(default_factory=dict)

    def fingerprint(self) -> str:
        """Same role at the same company and place, from any board, gets one fingerprint."""
        key = "|".join(_norm(x) for x in (self.title, self.company, self.location))
        return hashlib.sha256(key.encode()).hexdigest()


class JobSource(Protocol):
    name: str

    def fetch(self) -> list[RawJob]: ...


_LEGAL_SUFFIXES = re.compile(r"\b(oy|oyj|ab|ltd|limited|inc|gmbh|plc|llc)\b\.?")


def _norm(text: str) -> str:
    text = text.lower()
    text = _LEGAL_SUFFIXES.sub("", text)
    text = re.sub(r"\(.*?\)", "", text)  # "(m/f/d)", "(remote)"
    text = re.sub(r"[^a-z0-9äöå]+", " ", text)
    return " ".join(text.split())


def dedupe(jobs: list[RawJob]) -> list[RawJob]:
    """Drop repeats within one batch, keeping the posting with the longest description."""
    best: dict[str, RawJob] = {}
    for job in jobs:
        fp = job.fingerprint()
        if fp not in best or len(job.description) > len(best[fp].description):
            best[fp] = job
    return list(best.values())
