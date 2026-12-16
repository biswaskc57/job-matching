"""Checks that keep drafts sounding like a person wrote them.

These run in code after generation. Anything they flag goes back to the model
for one revision, and is shown to you in the review queue if it survives.
"""

import re

# Phrases that recruiters now read as machine-written or as filler.
STOCK_PHRASES = [
    "i am writing to express",
    "i am excited to apply",
    "i am thrilled",
    "i was thrilled",
    "passionate about",
    "deeply passionate",
    "delve",
    "tapestry",
    "testament to",
    "in today's fast-paced",
    "ever-evolving",
    "ever-changing landscape",
    "cutting-edge",
    "leverage my",
    "synergy",
    "unwavering",
    "embark",
    "navigate the complexities",
    "i believe i would be a great fit",
    "perfect fit",
    "dynamic team",
    "proven track record",
    "results-driven",
    "go-getter",
    "think outside the box",
    "hit the ground running",
    "look no further",
    "thank you for considering my application",
    "i look forward to the opportunity to discuss",
    "furthermore",
    "moreover",
    "in conclusion",
]

LETTER_MIN_WORDS = 220
LETTER_MAX_WORDS = 420


def word_count(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text))


def check_letter(text: str, company: str) -> list[str]:
    issues = []
    low = text.lower()
    for p in STOCK_PHRASES:
        if p in low:
            issues.append(f'uses the stock phrase "{p}"')
    if "—" in text or "–" in text:
        issues.append("uses long dashes; use commas, full stops or brackets")
    n = word_count(text)
    if n < LETTER_MIN_WORDS:
        issues.append(f"too short ({n} words, aim for {LETTER_MIN_WORDS}-{LETTER_MAX_WORDS})")
    if n > LETTER_MAX_WORDS:
        issues.append(f"too long ({n} words, aim for {LETTER_MIN_WORDS}-{LETTER_MAX_WORDS})")
    if company and company.lower() not in low:
        issues.append(f"never names {company}")
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    starts_with_i = sum(1 for s in sentences if re.match(r"^I\b", s))
    if sentences and starts_with_i / len(sentences) > 0.4:
        issues.append("too many sentences start with 'I'")
    return issues


def numbers_in(text: str) -> set[str]:
    return set(re.findall(r"\d+(?:[.,]\d+)?", text))
