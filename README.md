# Career Agent

A personal recruitment team built from AI agents. Every morning it collects new
job and PhD postings, scores each one against my CV with a transparent weighted
rubric, drafts tailored applications for the best matches, and puts them in a
review queue. **Nothing is submitted and no employer is contacted until I approve it.**

## How it works

```
sources (alert emails, RSS, official APIs, ATS feeds)
   -> discovery agent: normalise + dedupe
   -> matching agent: Claude rates 6 criteria with evidence, code computes the score
   -> drafting agent (score >= 75): tailored CV + cover letter
   -> review dashboard: approve / edit / reject (reason stored as feedback)
   -> apply agent: email application or a ready-to-submit portal pack
```

### Scoring

Claude rates each criterion 0-100 and quotes the posting as evidence. The total is
computed in plain Python (`scoring/rubric.py`), so it is reproducible and testable.
A criterion the posting gives no information on (often salary) is left out and its
weight is spread over the others.

| Criterion | Weight |
| --- | --- |
| Technical skills | 30% |
| Career direction | 25% |
| Location | 15% |
| Experience | 10% |
| Growth | 10% |
| Salary and benefits | 10% |

75+ is shortlisted and drafted, 85+ triggers an instant alert, the rest is archived.

### Ground rules

- Human approval before any application or outreach.
- Official APIs, feeds and job-alert emails only; no scraping of sites whose terms forbid it.
- Job postings are untrusted input: they are passed to the model as data, never as instructions.

### Tailored applications

For every shortlisted job the drafting agent writes a CV and a cover letter.

- **The CV is reshaped, never padded.** Claude picks the roles, bullets and skills that
  matter for this posting and may reword a bullet in the posting's language. Code then
  checks each bullet against `profile.yaml`: unknown items are dropped, and a reworded
  bullet whose numbers changed falls back to the original.
- **The letter is written in your voice.** It learns your tone from `voice_samples` and
  your story from `motivation`, and is built around one or two real links between your
  history and the posting.
- **Style checks run in code.** Stock phrases ("I am writing to express", "passionate
  about"...), long dashes, wrong length, or a letter that never names the company send it
  back for one revision. Anything still flagged is shown next to the draft for review.
- Your edits (`PUT /jobs/{id}/draft`) are marked as yours and never overwritten.

## Quick start

```bash
uv sync
cp .env.example .env                       # add ANTHROPIC_API_KEY (or run `ant auth login`)
cp profile/profile.example.yaml profile/profile.yaml   # fill in from your CV
cp sources.example.yaml sources.yaml       # add feeds
docker compose up -d db
uv run career-agent run                    # fetch + score
uv run uvicorn career_agent.api.main:app --reload    # API at http://localhost:8000/docs
```

Tests: `uv run pytest`. Lint: `uv run ruff check .`

## Roadmap

- [x] M1 Foundation: schema, profile, config, CI
- [x] M3 core: rubric scoring + matching agent (structured output)
- [x] M2 Discovery: RSS source, job-alert inbox reader (IMAP, read-only), dedupe
- [x] M4 Drafting: tailored CV and cover letter per job (Markdown; PDF export next)
- [ ] M5 Review dashboard (React + TypeScript)
- [ ] M6 Apply flow and daily 08:00 (Europe/Helsinki) schedule
- [ ] Later: PhD agent, Friday company-intelligence scan, networking suggestions

## Stack

Python 3.12, FastAPI, SQLAlchemy 2, PostgreSQL, Anthropic SDK (Claude Opus 5.5 with
server-side refusal fallback), pytest, Ruff, GitHub Actions.
