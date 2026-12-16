"""RSS/Atom feed source, for boards that publish official job feeds."""

from datetime import UTC, datetime
from time import struct_time

import feedparser

from .base import RawJob


class RSSSource:
    def __init__(self, name: str, url: str, default_company: str = ""):
        self.name = name
        self.url = url
        self.default_company = default_company

    def fetch(self) -> list[RawJob]:
        return parse_feed(feedparser.parse(self.url), self.name, self.default_company)


def parse_feed(feed, source: str, default_company: str = "") -> list[RawJob]:
    jobs = []
    for e in feed.entries:
        title = e.get("title", "").strip()
        link = e.get("link", "")
        if not title or not link:
            continue
        jobs.append(
            RawJob(
                source=source,
                title=title,
                company=e.get("author", "") or default_company,
                url=link,
                location=e.get("location", ""),
                description=e.get("summary", ""),
                published_at=_dt(e.get("published_parsed")),
            )
        )
    return jobs


def _dt(t: struct_time | None) -> datetime | None:
    return datetime(*t[:6], tzinfo=UTC) if t else None
