"""
Data normalizers for the import pipeline.
Reference: AI_CONTEXT.md Section 10.3 (Normalize step)

Strip whitespace, normalize amounts, parse dates, match user names.
"""
import re
from datetime import datetime, date
from decimal import Decimal, InvalidOperation


# ── Amount normalization ─────────────────────────────────────────────────────

def normalize_amount(raw):
    """
    Section 10.4, ANOMALY-10: Strip commas, currency symbols, spaces.
    Returns (Decimal, was_modified: bool, original_str).
    Returns (None, False, raw) if unparseable.
    """
    if raw is None:
        return None, False, str(raw)

    original = str(raw).strip()
    cleaned = original

    # Strip common currency symbols
    cleaned = re.sub(r'[₹$€£¥]', '', cleaned)
    # Strip commas (e.g. "1,200" → "1200")
    cleaned = cleaned.replace(',', '')
    # Strip whitespace
    cleaned = cleaned.strip()

    try:
        value = Decimal(cleaned)
        # Round to 2 decimal places
        rounded = value.quantize(Decimal('0.01'))
        was_modified = (cleaned != original) or (rounded != value)
        return rounded, was_modified, original
    except (InvalidOperation, ValueError):
        return None, False, original


# ── Date normalization ───────────────────────────────────────────────────────

DATE_FORMATS = [
    ('%Y-%m-%d',   False),  # 2026-03-14 — unambiguous
    ('%d/%m/%Y',   True),   # 14/03/2026 — could be ambiguous
    ('%m/%d/%Y',   True),   # 03/14/2026 — could be ambiguous
    ('%d-%b-%Y',   False),  # 14-Mar-2026
    ('%d %b %Y',   False),  # 14 Mar 2026
    ('%b %d',      False),  # Mar 14 (no year — needs special handling)
    ('%d-%m-%Y',   True),   # 14-03-2026
]


def normalize_date(raw, default_year=2026):
    """
    Attempt to parse a date string. Returns one of:
      - (date, 'ok', None)                         — unambiguous parse
      - (None, 'ambiguous', [date1, date2])         — two valid interpretations
      - (None, 'unparseable', None)                 — cannot parse

    Reference: ANOMALY-04 (ambiguous), ANOMALY-05 (unparseable)
    """
    if raw is None:
        return None, 'unparseable', None

    cleaned = str(raw).strip()
    if not cleaned:
        return None, 'unparseable', None

    # Try unambiguous formats first: YYYY-MM-DD
    for fmt, _ in [('%Y-%m-%d', False), ('%d-%b-%Y', False), ('%d %b %Y', False)]:
        try:
            parsed = datetime.strptime(cleaned, fmt).date()
            return parsed, 'ok', None
        except ValueError:
            continue

    # Try "Mon DD" format (no year) — e.g. "Mar 14"
    try:
        parsed = datetime.strptime(cleaned, '%b %d').date()
        parsed = parsed.replace(year=default_year)
        return parsed, 'ok', None
    except ValueError:
        pass

    # Try DD/MM/YYYY and MM/DD/YYYY — check for ambiguity
    slash_match = re.match(r'^(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})$', cleaned)
    if slash_match:
        a, b, year = int(slash_match.group(1)), int(slash_match.group(2)), int(slash_match.group(3))

        # Try DD/MM/YYYY
        dd_mm = None
        if 1 <= a <= 31 and 1 <= b <= 12:
            try:
                dd_mm = date(year, b, a)
            except ValueError:
                pass

        # Try MM/DD/YYYY
        mm_dd = None
        if 1 <= a <= 12 and 1 <= b <= 31:
            try:
                mm_dd = date(year, a, b)
            except ValueError:
                pass

        if dd_mm and mm_dd and dd_mm != mm_dd:
            # Both are valid and different → ambiguous (ANOMALY-04)
            return None, 'ambiguous', [dd_mm, mm_dd]
        elif dd_mm:
            return dd_mm, 'ok', None
        elif mm_dd:
            return mm_dd, 'ok', None

    return None, 'unparseable', None


# ── Name normalization ───────────────────────────────────────────────────────

def normalize_name(raw):
    """
    Strip whitespace, normalize for matching (case-insensitive).
    Returns (cleaned_display, normalized_for_matching).
    """
    if raw is None:
        return '', ''
    cleaned = str(raw).strip()
    normalized = cleaned.lower().strip()
    return cleaned, normalized


def fuzzy_match_user(name, known_users):
    """
    Match a name against known users (case-insensitive, trimmed).
    Returns (matched_user, confidence) or (None, 0).

    Reference: ANOMALY-07 — show closest match.
    """
    _, normalized = normalize_name(name)

    # Exact match (case-insensitive)
    for user in known_users:
        if user.name.lower() == normalized:
            return user, 1.0

    # Partial match: name starts with or contains
    for user in known_users:
        user_lower = user.name.lower()
        if normalized.startswith(user_lower) or user_lower.startswith(normalized):
            return user, 0.8

    # Substring match
    for user in known_users:
        if user.name.lower() in normalized or normalized in user.name.lower():
            return user, 0.5

    return None, 0
