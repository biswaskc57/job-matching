"""Command line entry point: `career-agent run` does one discovery + scoring pass."""

import argparse
import logging

import yaml

from .agents.drafting import DraftingAgent
from .agents.matching import MatchingAgent
from .config import Settings, get_settings
from .db import make_session_factory
from .pipeline import draft_shortlisted, ingest, score_new
from .profile import load_profile
from .sources.email_alerts import AlertExtractor, EmailAlertSource
from .sources.rss import RSSSource


def load_sources(path: str, settings: Settings) -> list:
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    sources: list = [
        RSSSource(s["name"], s["url"], s.get("company", "")) for s in cfg.get("rss", [])
    ]
    senders = (cfg.get("email_alerts") or {}).get("senders") or {}
    if settings.imap_host and senders:
        sources.append(
            EmailAlertSource(
                host=settings.imap_host,
                user=settings.imap_user,
                password=settings.imap_password,
                senders=senders,
                extractor=AlertExtractor(settings.prefilter_model, settings.prefilter_effort),
                folder=settings.imap_folder,
                days=settings.imap_days,
            )
        )
    return sources


def main() -> None:
    parser = argparse.ArgumentParser(prog="career-agent")
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="fetch new jobs and score them")
    run.add_argument("--sources", default="sources.yaml")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    settings = get_settings()
    factory = make_session_factory(settings.database_url)
    profile = load_profile(settings.profile_path)
    with factory() as session:
        new = ingest(session, load_sources(args.sources, settings))
        scored = score_new(session, MatchingAgent(settings), profile)
        drafter = DraftingAgent(settings.drafting_model, settings.drafting_effort)
        drafted = draft_shortlisted(session, drafter, profile)
    print(f"{len(new)} new jobs, {scored} scored, {drafted} applications drafted")


if __name__ == "__main__":
    main()
