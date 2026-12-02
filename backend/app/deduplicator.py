"""Cross-platform listing deduplication and merging."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any


_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
_NON_ALNUM_RE = re.compile(r"[^a-z0-9\s]+")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?91[\s.-]?)?([6-9]\d{4}[\s.-]?\d{5}|[6-9]\d{9})(?!\d)")


def normalize_text_for_shingles(text: str) -> str:
    """Normalize text for character n-gram shingling."""
    cleaned = _URL_RE.sub(" ", (text or "").lower())
    cleaned = _NON_ALNUM_RE.sub(" ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def char_ngrams(text: str, n: int = 3) -> set[str]:
    """Generate character n-grams from normalized text."""
    norm = normalize_text_for_shingles(text)
    if not norm:
        return set()
    if len(norm) < n:
        return {norm}
    return {norm[i : i + n] for i in range(len(norm) - n + 1)}


def jaccard_similarity(a: set[str], b: set[str]) -> float:
    """Compute Jaccard similarity between two sets."""
    if not a and not b:
        return 0.0
    union = a | b
    if not union:
        return 0.0
    return len(a & b) / len(union)


def extract_normalized_phones(contact_hints: list[str] | None, raw_text: str = "") -> set[str]:
    """Extract normalized 10-digit Indian mobile numbers from contact hints and raw text."""
    phones: set[str] = set()
    for hint in contact_hints or []:
        digits = re.sub(r"\D", "", str(hint))
        if len(digits) == 12 and digits.startswith("91"):
            digits = digits[2:]
        if len(digits) == 10 and digits[0] in "6789":
            phones.add(digits)

    if raw_text:
        for m in _PHONE_RE.finditer(raw_text):
            digits = re.sub(r"\D", "", m.group(1))
            if len(digits) == 10 and digits[0] in "6789":
                phones.add(digits)

    return phones


def _parse_utc(dt_str: str | None) -> datetime | None:
    if not dt_str:
        return None
    s = dt_str.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _get(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def merge_also_posted_on(
    primary_source: str,
    primary_url: str,
    existing: list[dict[str, Any]] | None,
    additions: list[dict[str, Any]] | None,
) -> list[dict[str, str]]:
    """Merge alsoPostedOn entries without duplicating primary or existing entries."""
    result: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = {(primary_source, primary_url)}

    for entry in list(existing or []) + list(additions or []):
        if isinstance(entry, dict):
            src = str(entry.get("source", ""))
            url = str(entry.get("sourceUrl", ""))
        else:
            src = str(getattr(entry, "source", ""))
            url = str(getattr(entry, "sourceUrl", ""))
        if not src and not url:
            continue
        key = (src, url)
        if key not in seen:
            seen.add(key)
            result.append({"source": src, "sourceUrl": url})
    return result


def find_duplicate(candidate: Any, existing_listings: list[Any]) -> Any | None:
    """Find an existing duplicate listing for candidate, or None."""
    cand_source = _get(candidate, "source", "")
    cand_ext_id = _get(candidate, "externalId", "")

    # 0. Exact same (source, externalId) idempotency
    if cand_source and cand_ext_id:
        for existing in existing_listings:
            if _get(existing, "source") == cand_source and _get(existing, "externalId") == cand_ext_id:
                return existing

    # 0b. Exact same non-synthetic sourceUrl dedup
    cand_url = str(_get(candidate, "sourceUrl", "") or "").strip()
    if cand_url and not cand_url.startswith(("https://manual.local/", "https://webhook.local/")):
        for existing in existing_listings:
            ex_url = str(_get(existing, "sourceUrl", "") or "").strip()
            if ex_url and ex_url == cand_url:
                return existing

    cand_locality = _get(candidate, "locality", "Unknown")
    cand_bhk = _get(candidate, "bhk", "Unknown")
    if cand_locality == "Unknown" or cand_bhk == "Unknown":
        return None

    cand_dt = _parse_utc(_get(candidate, "postedAt"))
    cand_phones = extract_normalized_phones(_get(candidate, "contactHints", []), _get(candidate, "rawText", ""))
    cand_ngrams = char_ngrams(_get(candidate, "rawText", ""), n=3)

    for existing in existing_listings:
        if _get(existing, "locality") != cand_locality or _get(existing, "bhk") != cand_bhk:
            continue

        ex_dt = _parse_utc(_get(existing, "postedAt"))
        if cand_dt is not None and ex_dt is not None:
            days_apart = abs((cand_dt - ex_dt).total_seconds()) / 86400.0
        else:
            days_apart = 0.0

        # Rule 1: Phone + locality + BHK within 14 days
        if cand_phones and days_apart <= 14.0:
            ex_phones = extract_normalized_phones(_get(existing, "contactHints", []), _get(existing, "rawText", ""))
            if cand_phones & ex_phones:
                return existing

        # Rule 2: Text 3-gram Jaccard >= 0.75 + locality + BHK within 7 days
        if cand_ngrams and days_apart <= 7.0:
            ex_ngrams = char_ngrams(_get(existing, "rawText", ""), n=3)
            if jaccard_similarity(cand_ngrams, ex_ngrams) >= 0.75:
                return existing

    return None


def merge_listing_into_primary(primary: dict[str, Any], duplicate: Any) -> dict[str, Any]:
    """Merge duplicate metadata into primary listing dict without overwriting primary identity."""
    merged = dict(primary)

    dup_source = _get(duplicate, "source", "")
    dup_url = _get(duplicate, "sourceUrl", "")
    dup_also = list(_get(duplicate, "alsoPostedOn", []) or [])
    if dup_source or dup_url:
        dup_also.insert(0, {"source": dup_source, "sourceUrl": dup_url})

    merged["alsoPostedOn"] = merge_also_posted_on(
        primary_source=str(merged.get("source", "")),
        primary_url=str(merged.get("sourceUrl", "")),
        existing=merged.get("alsoPostedOn", []),
        additions=dup_also,
    )

    # Backfill missing optional fields
    if merged.get("monthlyRentINR") is None and _get(duplicate, "monthlyRentINR") is not None:
        merged["monthlyRentINR"] = _get(duplicate, "monthlyRentINR")
    if merged.get("depositINR") is None and _get(duplicate, "depositINR") is not None:
        merged["depositINR"] = _get(duplicate, "depositINR")
    if not merged.get("availableFrom") and _get(duplicate, "availableFrom"):
        merged["availableFrom"] = _get(duplicate, "availableFrom")
    if merged.get("furnishing", "unknown") == "unknown" and _get(duplicate, "furnishing", "unknown") != "unknown":
        merged["furnishing"] = _get(duplicate, "furnishing")

    # Union contactHints preserving order
    hints = list(merged.get("contactHints") or [])
    seen_hints = set(hints)
    for h in _get(duplicate, "contactHints", []) or []:
        if h not in seen_hints:
            seen_hints.add(h)
            hints.append(h)
    merged["contactHints"] = hints

    return merged
