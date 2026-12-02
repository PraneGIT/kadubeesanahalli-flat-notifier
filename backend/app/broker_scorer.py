"""Negation-aware No-Broker scoring engine (0-100) with frequency and blacklist checks."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.models import BrokerVerdict


@dataclass
class BrokerScoreResult:
    noBrokerScore: int
    brokerVerdict: BrokerVerdict
    verdictReasons: list[str] = field(default_factory=list)


_NEGATED_BROKER_PATTERNS = [
    re.compile(r"\bno\s+brokerage\b", re.IGNORECASE),
    re.compile(r"\bzero\s+brokerage\b", re.IGNORECASE),
    re.compile(r"\b0\s*%?\s*brokerage\b", re.IGNORECASE),
    re.compile(r"\bwithout\s+(?:any\s+)?brokerage\b", re.IGNORECASE),
    re.compile(r"\bbrokerage[\s-]+free\b", re.IGNORECASE),
    re.compile(r"\bno\s+brokers?\b", re.IGNORECASE),
    re.compile(r"\bbrokers?\s+(?:please\s+)?excuse\b", re.IGNORECASE),
    re.compile(r"\bno\s+commission\b", re.IGNORECASE),
    re.compile(r"\bzero\s+commission\b", re.IGNORECASE),
    re.compile(r"\bno\s+agents?\b", re.IGNORECASE),
]

_POSITIVE_SIGNALS: list[tuple[re.Pattern[str], int, str]] = [
    (
        re.compile(r"\b(?:direct\s+owner|owner\s+post|posted\s+by\s+owner|i\s+am\s+the\s+owner|from\s+owner)\b", re.IGNORECASE),
        18,
        "Direct owner mention (+18)",
    ),
    (
        re.compile(r"\b(?:exiting\s+tenant|moving\s+out|vacating|leaving\s+bangalore|relocating|replacement)\b", re.IGNORECASE),
        15,
        "Exiting tenant / replacement signal (+15)",
    ),
    (
        re.compile(r"\b(?:flatmate|roommate|living\s+here)\b", re.IGNORECASE),
        12,
        "Flatmate / resident signal (+12)",
    ),
]

_NEGATIVE_SIGNALS: list[tuple[re.Pattern[str], int, str]] = [
    (
        re.compile(r"\b(?:\d+\s*(?:month|months|days?)\s*(?:rent\s*(?:as\s*)?)?brokerage|brokerage\s+applicable|brokerage\s+extra|brokerage\s*[:\-]?\s*\d+)\b", re.IGNORECASE),
        -40,
        "Explicit brokerage fee mentioned (-40)",
    ),
    (
        re.compile(r"\bbrokerage\b", re.IGNORECASE),
        -30,
        "Mentions brokerage (-30)",
    ),
    (
        re.compile(r"\b(?:commission|service\s+charge|visiting\s+charge|visit\s+fee)\b", re.IGNORECASE),
        -30,
        "Mentions commission or visit/service charge (-30)",
    ),
    (
        re.compile(r"\b(?:multiple\s+(?:options|flats|properties|units|bhks?)|many\s+options|inventory\s+available|call\s+for\s+more\s+options)\b", re.IGNORECASE),
        -25,
        "Multiple inventory/options pitch (-25)",
    ),
    (
        re.compile(r"\b(?:real\s*estate|realtor|property\s+dealer|property\s+consultant|housing\s+agency|realty)\b", re.IGNORECASE),
        -35,
        "Agency / realtor terminology (-35)",
    ),
    (
        re.compile(r"\b(?:dm\s+for\s+more\s+options|whatsapp\s+for\s+more\s+flats|all\s+budget\s+flats)\b", re.IGNORECASE),
        -20,
        "Generic aggregator pitch (-20)",
    ),
]


def _overlaps_any(span: tuple[int, int], excluded: list[tuple[int, int]]) -> bool:
    s1, e1 = span
    for s2, e2 in excluded:
        if s1 < e2 and s2 < e1:
            return True
    return False


def verdict_from_score(score: int) -> BrokerVerdict:
    if score >= 75:
        return "direct_owner"
    if score >= 50:
        return "uncertain"
    return "likely_broker"


def score_listing(
    raw_text: str,
    author: str = "",
    contact_hints: list[str] | None = None,
    phone_listing_count: int = 0,
    author_listing_count: int = 0,
    is_flagged: bool = False,
) -> BrokerScoreResult:
    """Compute negation-aware noBrokerScore (0-100), verdict, and explainable reasons."""
    score = 55
    reasons: list[str] = ["Baseline score (55)"]
    text = raw_text or ""

    # 1. Find negated brokerage spans first
    negated_spans: list[tuple[int, int]] = []
    for pat in _NEGATED_BROKER_PATTERNS:
        for m in pat.finditer(text):
            negated_spans.append(m.span())

    if negated_spans:
        score += 25
        reasons.append("Explicit no-brokerage / no-broker statement (+25)")

    # 2. Positive owner/tenant signals
    for pat, delta, reason in _POSITIVE_SIGNALS:
        if pat.search(text):
            score += delta
            reasons.append(reason)

    # 3. Negative broker signals (skipping any match overlapping negated spans)
    for pat, delta, reason in _NEGATIVE_SIGNALS:
        matched_non_negated = False
        for m in pat.finditer(text):
            if not _overlaps_any(m.span(), negated_spans):
                matched_non_negated = True
                break
        if matched_non_negated:
            score += delta
            reasons.append(reason)

    # 4. Multi-post phone frequency penalty
    if phone_listing_count >= 3:
        score -= 40
        reasons.append(f"Phone number appears across {phone_listing_count} listings (-40)")

    # 5. Multi-post author frequency penalty
    if author_listing_count >= 3:
        score -= 30
        reasons.append(f"Author '{author}' appears across {author_listing_count} listings (-30)")

    # 6. Flagged contacts blacklist penalty
    if is_flagged:
        score -= 50
        score = min(score, 25)
        reasons.append("Contact/author flagged as broker (-50, capped at 25)")

    clamped = max(0, min(100, score))
    verdict = verdict_from_score(clamped)
    return BrokerScoreResult(
        noBrokerScore=clamped,
        brokerVerdict=verdict,
        verdictReasons=reasons,
    )
