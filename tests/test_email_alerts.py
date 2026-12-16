from email.message import EmailMessage
from types import SimpleNamespace

from career_agent.sources.email_alerts import (
    AlertExtractor,
    ExtractedJob,
    ExtractedJobs,
    parse_bytes,
    source_for_sender,
)

HTML = """<html><body>
<p>New jobs for "AI Engineer" in Finland</p>
<a href="https://board.example/jobs/123">AI Engineer</a> Acme Oy, Helsinki
<a href="https://board.example/jobs/456">ML Engineer</a> Beta, Remote
<a href="https://board.example/unsubscribe">Unsubscribe</a>
</body></html>"""


def _raw() -> bytes:
    m = EmailMessage()
    m["From"] = "Job Alerts <alerts@mail.duunitori.fi>"
    m["Subject"] = "2 new jobs"
    m.set_content("plain fallback")
    m.add_alternative(HTML, subtype="html")
    return m.as_bytes()


def test_parse_collects_links_and_inline_text():
    a = parse_bytes(_raw())
    assert "https://board.example/jobs/123" in a.links
    assert "[https://board.example/jobs/456]" in a.text
    assert a.subject == "2 new jobs"


def test_sender_mapping_matches_subdomains_only():
    senders = {"duunitori.fi": "duunitori"}
    assert source_for_sender("x <a@mail.duunitori.fi>", senders) == "duunitori"
    assert source_for_sender("a@duunitori.fi", senders) == "duunitori"
    assert source_for_sender("a@notduunitori.fi", senders) is None


class FakeClient:
    def __init__(self, parsed, stop_reason="end_turn"):
        resp = SimpleNamespace(parsed_output=parsed, stop_reason=stop_reason)
        self.calls = []

        def parse(**kw):
            self.calls.append(kw)
            return resp

        self.beta = SimpleNamespace(messages=SimpleNamespace(parse=parse))


def _job(url, title="AI Engineer"):
    return ExtractedJob(title=title, company="Acme Oy", location="Helsinki", url=url, snippet="")


def test_extractor_drops_urls_not_in_email():
    parsed = ExtractedJobs(
        jobs=[
            _job("https://board.example/jobs/123"),
            _job("https://evil.example/invented"),
        ]
    )
    client = FakeClient(parsed)
    jobs = AlertExtractor("claude-opus-5-5", client=client).extract(
        parse_bytes(_raw()), "duunitori"
    )
    assert [j.url for j in jobs] == ["https://board.example/jobs/123"]
    assert jobs[0].source == "duunitori"
    assert "<email>" in client.calls[0]["messages"][0]["content"]


def test_extractor_returns_nothing_on_refusal():
    client = FakeClient(None, stop_reason="refusal")
    assert AlertExtractor("m", client=client).extract(parse_bytes(_raw()), "x") == []
