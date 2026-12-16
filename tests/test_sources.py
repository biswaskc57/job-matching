import feedparser

from career_agent.sources.base import RawJob, dedupe
from career_agent.sources.rss import parse_feed

RSS = """<?xml version="1.0"?><rss version="2.0"><channel><title>t</title>
<item><title>AI Engineer</title><link>https://ex.com/1</link><author>Acme Oy</author>
<description>Build agents.</description><pubDate>Wed, 09 Dec 2026 08:00:00 GMT</pubDate></item>
<item><title></title><link>https://ex.com/2</link></item>
</channel></rss>"""


def test_parse_feed_skips_incomplete_entries():
    jobs = parse_feed(feedparser.parse(RSS), "test")
    assert len(jobs) == 1
    assert jobs[0].title == "AI Engineer"
    assert jobs[0].published_at.year == 2026


def test_same_role_on_two_boards_is_one_job():
    a = RawJob("duunitori", "AI Engineer (m/f/d)", "Acme Oy", "https://a", "Helsinki", "short")
    b = RawJob("linkedin", "AI engineer", "ACME", "https://b", "Helsinki", "a longer description")
    out = dedupe([a, b])
    assert len(out) == 1
    assert out[0].source == "linkedin"


def test_different_location_is_different_job():
    a = RawJob("x", "AI Engineer", "Acme", "u", "Helsinki")
    b = RawJob("x", "AI Engineer", "Acme", "u", "Tampere")
    assert len(dedupe([a, b])) == 2
