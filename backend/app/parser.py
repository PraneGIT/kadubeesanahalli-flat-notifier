"""NLP/regex parser for Bangalore flat-hunting social media posts."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher

from app.models import BHKType, FurnishingType

# Canonical ORR / East Bangalore localities and known aliases/typos
LOCALITY_ALIASES: dict[str, list[str]] = {
    "Kadubeesanahalli": [
        "kadubeesanahalli",
        "kadubesanhalli",
        "kadubisanahalli",
        "kadu beesanahalli",
        "kadu besanahalli",
        "kadubessanhalli",
        "kadabeesanahalli",
        "kadubeesanhalli",
        "kbh",
    ],
    "Bellandur": [
        "bellandur",
        "belandur",
        "bellanduru",
        "bellandur gate",
        "rmz ecospace",
        "ecospace",
    ],
    "Panathur": [
        "panathur",
        "panathur road",
        "panattur",
        "panthur",
    ],
    "Marathahalli": [
        "marathahalli",
        "marathalli",
        "marthahalli",
        "marathahali",
        "marthalli",
    ],
    "Munnekollal": [
        "munnekollal",
        "munekollal",
        "munnekolala",
        "munikollal",
    ],
    "Brookefield": [
        "brookefield",
        "brookfield",
        "aecs layout",
        "kundalahalli",
    ],
    "Doddanekkundi": [
        "doddanekkundi",
        "doddanekundi",
        "doddakannelli",
    ],
    "Varthur": [
        "varthur",
        "varthur kodi",
        "gunjur",
    ],
    "HSR Layout": [
        "hsr layout",
        "hsr",
        "hsr sector",
    ],
    "Sarjapur Road": [
        "sarjapur road",
        "sarjapur",
        "sarjapura",
        "ibblur",
    ],
    "Whitefield": [
        "whitefield",
        "itpl",
        "hoodi",
        "hope farm",
    ],
}

# Preposition weights when multiple localities appear in the same post
_STRONG_PREPOSITIONS = ("in", "at", "located in", "location", "area")
_WEAK_PREPOSITIONS = ("near", "close to", "beside", "opposite", "opp", "behind", "towards")

_PHONE_PATTERN = re.compile(r"(?<!\d)(?:\+?91[\s.-]?)?([6-9]\d{4}[\s.-]?\d{5}|[6-9]\d{9})(?!\d)")
_EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
_TELEGRAM_PATTERN = re.compile(r"(?:telegram|tg|t\.me/)[\s:/]*@?([a-zA-Z0-9_]{4,})", re.IGNORECASE)

# Currency amount pattern: ₹32,000 | Rs. 32000 | 32k | 1.5L | 1.5 lakh | 1,50,000
_AMOUNT_PATTERN = re.compile(
    r"(?:(?P<prefix>₹|rs\.?|inr)\s*)?"
    r"(?P<num>\d+(?:,\d+)*(?:\.\d+)?)"
    r"(?:\s*(?P<unit>lakhs?|lacs?|l|k))?\b",
    re.IGNORECASE,
)

_EXCLUSION_CONTEXT_PATTERN = re.compile(
    r"\b(?:sqft|sq\.?\s*ft|sft|sq\.?\s*mtr|maint(?:enance)?|brokerage|commission|floor|bhk|rk|yr|yrs|year|years|km|kms|min|mins|minutes)\b",
    re.IGNORECASE,
)


@dataclass
class ParsedListing:
    title: str
    locality: str
    bhk: BHKType
    monthlyRentINR: int | None = None
    depositINR: int | None = None
    furnishing: FurnishingType = "unknown"
    bachelorFriendly: bool = True
    availableFrom: str | None = None
    contactHints: list[str] = field(default_factory=list)


def extract_locality(text: str) -> str:
    """Match Bangalore locality with alias lookup, preposition weighting, and fuzzy fallback."""
    if not text:
        return "Unknown"

    lowered = text.lower()
    scores: dict[str, float] = {}

    for canonical, aliases in LOCALITY_ALIASES.items():
        for alias in aliases:
            pattern = re.compile(rf"\b{re.escape(alias)}\b")
            for match in pattern.finditer(lowered):
                start = match.start()
                prefix_window = lowered[max(0, start - 20) : start].strip()
                weight = 10.0
                if any(re.search(rf"\b{re.escape(p)}\s*$", prefix_window) for p in _STRONG_PREPOSITIONS):
                    weight += 6.0
                elif any(re.search(rf"\b{re.escape(p)}\s*$", prefix_window) for p in _WEAK_PREPOSITIONS):
                    weight -= 3.0
                # Prefer longer/more specific aliases
                weight += min(len(alias) * 0.1, 2.0)
                scores[canonical] = max(scores.get(canonical, 0.0), weight)

    if scores:
        return max(scores.items(), key=lambda kv: kv[1])[0]

    # Fuzzy fallback with SequenceMatcher >= 0.78 on words and bigrams
    tokens = re.findall(r"[a-z]+", lowered)
    candidates = list(tokens)
    for i in range(len(tokens) - 1):
        candidates.append(f"{tokens[i]} {tokens[i + 1]}")

    best_locality = "Unknown"
    best_ratio = 0.0
    for token in candidates:
        if len(token) < 5:
            continue
        for canonical, aliases in LOCALITY_ALIASES.items():
            targets = [canonical.lower()] + [a for a in aliases if len(a) >= 5]
            for target in targets:
                ratio = SequenceMatcher(None, token, target).ratio()
                if ratio >= 0.78 and ratio > best_ratio:
                    best_ratio = ratio
                    best_locality = canonical

    return best_locality


def extract_bhk(text: str) -> BHKType:
    """Extract BHK type, checking Shared/flatmate signals BEFORE 1BHK/2BHK/3BHK."""
    if not text:
        return "Unknown"

    lowered = text.lower()

    shared_patterns = [
        r"\bflatmate\b",
        r"\broommate\b",
        r"\breplacement\b",
        r"\bsingle\s+occupancy\b",
        r"\bshared\s+(?:room|flat|apartment|2bhk|3bhk|accommodation)\b",
        r"\b(?:1|one)\s+room\s+(?:in|available\s+in)\s+(?:a\s+)?(?:\d\s*bhk|flat|apartment)\b",
        r"\bsharing\s+basis\b",
        r"\bneed\s+(?:a\s+)?(?:male|female)?\s*flatmate\b",
        r"\blooking\s+for\s+(?:a\s+)?(?:male|female)?\s*(?:flatmate|roommate)\b",
    ]
    for pat in shared_patterns:
        if re.search(pat, lowered):
            return "Shared"

    if re.search(r"\b(?:3\s*[-]?\s*bhk|three\s+bhk)\b", lowered):
        return "3BHK"
    if re.search(r"\b(?:2\s*[-]?\s*bhk|two\s+bhk)\b", lowered):
        return "2BHK"
    if re.search(r"\b(?:1\s*[-]?\s*bhk|one\s+bhk|1\s*[-]?\s*rk|studio)\b", lowered):
        return "1BHK"

    return "Unknown"


def _parse_amount_value(num_str: str, unit: str | None, has_currency_prefix: bool) -> int | None:
    cleaned = num_str.replace(",", "")
    try:
        val = float(cleaned)
    except ValueError:
        return None

    unit_lower = (unit or "").lower()
    if unit_lower in ("l", "lakh", "lakhs", "lac", "lacs"):
        return int(round(val * 100_000))
    if unit_lower == "k":
        return int(round(val * 1_000))

    # Plain number without k/L
    if val >= 1000:
        return int(round(val))
    # Small bare integers like "2" or "12" without unit are unlikely to be INR rent/deposit
    if has_currency_prefix and val >= 100:
        return int(round(val))
    return None


def extract_rent_and_deposit(text: str) -> tuple[int | None, int | None]:
    """Disambiguate monthly rent and security deposit in INR."""
    if not text:
        return None, None

    # Mask phone numbers so 10-digit numbers are never parsed as amounts
    masked = _PHONE_PATTERN.sub(" __PHONE__ ", text)

    rent: int | None = None
    deposit: int | None = None
    unlabeled_candidates: list[tuple[int, bool]] = []  # (amount, is_lakh_unit)

    rent_label_re = re.compile(
        r"(?:\b(?:rent|monthly|per\s+month|p\.?\s*m\.?|asking)\b|/\s*mo(?:nth)?\b)",
        re.IGNORECASE,
    )
    deposit_label_re = re.compile(
        r"\b(?:deposit|security\s+deposit|sec\.?\s+deposit|advance)\b",
        re.IGNORECASE,
    )

    for match in _AMOUNT_PATTERN.finditer(masked):
        prefix = match.group("prefix") or ""
        num_str = match.group("num")
        unit = match.group("unit")
        start, end = match.span()

        # Skip phone-like 10-digit numbers if any slipped through
        digits_only = num_str.replace(",", "").replace(".", "")
        if len(digits_only) >= 8 and not unit:
            continue

        value = _parse_amount_value(num_str, unit, bool(prefix))
        if value is None or value < 2000 or value > 2_000_000:
            continue

        # Check immediate surrounding context for exclusions (sqft, maintenance, brokerage, etc.)
        before_tight = masked[max(0, start - 18) : start]
        after_tight = masked[end : min(len(masked), end + 18)]
        # Stop after_tight at item/clause separators or another number so e.g.
        # "Rent 28k + 3k maintenance" does not exclude 28k.
        after_tight_clause = re.split(r"[+,;\n]|\d", after_tight, maxsplit=1)[0]

        has_tight_primary_label = bool(
            re.search(r"\b(?:rent|deposit|advance)\s*[:\-]?\s*$", before_tight, re.IGNORECASE)
        )
        if (
            not has_tight_primary_label and _EXCLUSION_CONTEXT_PATTERN.search(after_tight_clause)
        ) or re.search(
            r"\b(?:maint(?:enance)?|brokerage|commission)\s*[:\-]?\s*$", before_tight, re.IGNORECASE
        ):
            continue

        # Bidirectional context (stop at sentence/comma boundaries when possible)
        before_window = masked[max(0, start - 28) : start]
        after_window = masked[end : min(len(masked), end + 28)]
        before_ctx = re.split(r"[,;\n]", before_window)[-1]
        after_ctx = re.split(r"[,;\n]", after_window)[0]

        # Compute closest distance to rent vs deposit label
        rent_dist: int | None = None
        dep_dist: int | None = None

        for m_lbl in rent_label_re.finditer(before_ctx):
            d = len(before_ctx) - m_lbl.end()
            if rent_dist is None or d < rent_dist:
                rent_dist = d
        for m_lbl in rent_label_re.finditer(after_ctx):
            d = m_lbl.start()
            if rent_dist is None or d < rent_dist:
                rent_dist = d

        for m_lbl in deposit_label_re.finditer(before_ctx):
            d = len(before_ctx) - m_lbl.end()
            if dep_dist is None or d < dep_dist:
                dep_dist = d
        for m_lbl in deposit_label_re.finditer(after_ctx):
            d = m_lbl.start()
            if dep_dist is None or d < dep_dist:
                dep_dist = d

        if rent_dist is not None and (dep_dist is None or rent_dist <= dep_dist):
            if rent is None:
                rent = value
        elif dep_dist is not None and (rent_dist is None or dep_dist < rent_dist):
            if deposit is None:
                deposit = value
        else:
            is_lakh = (unit or "").lower() in ("l", "lakh", "lakhs", "lac", "lacs")
            unlabeled_candidates.append((value, is_lakh))

    # Handle "N months deposit" if deposit wasn't explicitly given in INR
    if deposit is None and rent is not None:
        months_dep = re.search(r"\b(\d{1,2})\s*months?\s*(?:security\s*)?deposit\b", masked, re.IGNORECASE)
        if months_dep:
            n_months = int(months_dep.group(1))
            if 1 <= n_months <= 12:
                deposit = rent * n_months

    # Unlabeled fallback
    if rent is None and unlabeled_candidates:
        # Typical Bangalore rent is 5,000 - 120,000
        rent_cands = [amt for amt, is_lakh in unlabeled_candidates if not is_lakh and 5000 <= amt <= 120_000]
        if rent_cands:
            rent = rent_cands[0]

    if deposit is None and unlabeled_candidates:
        for amt, is_lakh in unlabeled_candidates:
            if amt == rent:
                continue
            if is_lakh or (rent is not None and amt >= rent * 2) or amt >= 60_000:
                deposit = amt
                break

    return rent, deposit


def extract_furnishing(text: str) -> FurnishingType:
    """Extract furnishing status, checking semi-furnished/unfurnished before furnished."""
    if not text:
        return "unknown"

    lowered = text.lower()
    if re.search(r"\bsemi[\s-]*furnished\b", lowered):
        return "semi_furnished"
    if re.search(r"\bun[\s-]*furnished\b", lowered):
        return "unfurnished"
    if re.search(r"\b(?:fully[\s-]*furnished|furnished)\b", lowered):
        return "fully_furnished"
    return "unknown"


def extract_bachelor_friendly(text: str, bhk: BHKType = "Unknown") -> bool:
    """Determine if listing is bachelor/friends friendly."""
    if not text:
        return True

    lowered = text.lower()
    negative_patterns = [
        r"\bfamil(?:y|ies)\s+only\b",
        r"\bonly\s+(?:for\s+)?famil(?:y|ies)\b",
        r"\bno\s+bachelors?\b",
        r"\bbachelors?\s+not\s+allowed\b",
        r"\bnot\s+for\s+bachelors?\b",
        r"\bmarried\s+couples?\s+only\b",
    ]
    for pat in negative_patterns:
        if re.search(pat, lowered):
            return False

    positive_patterns = [
        r"\bbachelors?\b",
        r"\bfriends\b",
        r"\bworking\s+professionals?\b",
        r"\bflatmate\b",
        r"\broommate\b",
    ]
    if bhk == "Shared":
        return True
    for pat in positive_patterns:
        if re.search(pat, lowered):
            return True

    return True


def extract_available_from(text: str) -> str | None:
    """Extract availability date or immediacy."""
    if not text:
        return None

    if re.search(r"\b(?:immediate(?:ly)?|ready\s+to\s+move|available\s+now)\b", text, re.IGNORECASE):
        return "Immediate"

    date_patterns = [
        re.compile(
            r"(?:available\s+from|moving\s+in|from|possession)\s*[:\-]?\s*"
            r"((?:\d{1,2}(?:st|nd|rd|th)?\s+)?(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*(?:\s+\d{1,2}(?:st|nd|rd|th)?)?)",
            re.IGNORECASE,
        ),
        re.compile(
            r"\b((?:\d{1,2}(?:st|nd|rd|th)?\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*)|"
            r"(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+\d{1,2}(?:st|nd|rd|th)?))\b",
            re.IGNORECASE,
        ),
        re.compile(r"\b(?:next\s+month|1st\s+of\s+next\s+month)\b", re.IGNORECASE),
    ]
    for pat in date_patterns:
        m = pat.search(text)
        if m:
            val = m.group(1) if m.lastindex else m.group(0)
            return val.strip().title()

    return None


def extract_contact_hints(text: str) -> list[str]:
    """Extract normalized 10-digit Indian mobiles, emails, and messaging hints."""
    if not text:
        return []

    hints: list[str] = []
    seen: set[str] = set()

    def _add(item: str) -> None:
        if item and item not in seen:
            seen.add(item)
            hints.append(item)

    for m in _PHONE_PATTERN.finditer(text):
        digits = re.sub(r"\D", "", m.group(1))
        if len(digits) == 10 and digits[0] in "6789":
            _add(digits)

    for m in _EMAIL_PATTERN.finditer(text):
        _add(m.group(0).lower())

    for m in _TELEGRAM_PATTERN.finditer(text):
        _add(f"Telegram @{m.group(1)}")

    if re.search(r"\bwhatsapp\b|\bwa\.me/\b", text, re.IGNORECASE):
        _add("WhatsApp")
    if re.search(r"\bdm\b|\bdirect\s+message\b|\bpm\s+me\b", text, re.IGNORECASE):
        _add("DM")

    return hints


def generate_title(
    raw_text: str,
    locality: str,
    bhk: BHKType,
    monthly_rent: int | None,
    explicit_title: str | None = None,
) -> str:
    """Generate a clean human-readable title if not explicitly provided."""
    if explicit_title and explicit_title.strip():
        return explicit_title.strip()

    parts: list[str] = []
    if bhk != "Unknown":
        parts.append("Shared Room" if bhk == "Shared" else bhk)
    else:
        parts.append("Flat")

    if locality != "Unknown":
        parts.append(f"in {locality}")

    if monthly_rent is not None:
        parts.append(f"— ₹{monthly_rent:,}/mo")

    if len(parts) >= 2:
        return " ".join(parts)

    first_line = next((line.strip() for line in raw_text.splitlines() if line.strip()), "Bangalore Flat Listing")
    if len(first_line) > 72:
        return first_line[:69].rstrip() + "..."
    return first_line


def parse_post(raw_text: str, title: str | None = None) -> ParsedListing:
    """Parse a raw social post into structured flat-hunting fields."""
    locality = extract_locality(raw_text)
    bhk = extract_bhk(raw_text)
    rent, deposit = extract_rent_and_deposit(raw_text)
    furnishing = extract_furnishing(raw_text)
    bachelor_friendly = extract_bachelor_friendly(raw_text, bhk=bhk)
    available_from = extract_available_from(raw_text)
    contact_hints = extract_contact_hints(raw_text)
    resolved_title = generate_title(raw_text, locality, bhk, rent, explicit_title=title)

    return ParsedListing(
        title=resolved_title,
        locality=locality,
        bhk=bhk,
        monthlyRentINR=rent,
        depositINR=deposit,
        furnishing=furnishing,
        bachelorFriendly=bachelor_friendly,
        availableFrom=available_from,
        contactHints=contact_hints,
    )
