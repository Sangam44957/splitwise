"""
Anomaly detectors — one function per anomaly type.
Reference: AI_CONTEXT.md Section 10.4 (ANOMALY-01 through ANOMALY-15)
         Section 14 (Anomaly Detector Pattern)

Each function returns an anomaly dict or None.
detect_duplicates and detect_conflicting_duplicates operate on the full row set.
"""
from decimal import Decimal
from .normalizers import normalize_amount, normalize_date, normalize_name, fuzzy_match_user


def _make_anomaly(row_number, severity, anomaly_type, raw_row,
                  suggested_action, details=None):
    """Helper to construct an anomaly dict."""
    return {
        'row_number': row_number,
        'severity': severity,
        'anomaly_type': anomaly_type,
        'raw_row': raw_row,
        'suggested_action': suggested_action,
        'details': details or {},
    }


# ── ANOMALY-01: Duplicate Entry ──────────────────────────────────────────────

_STOP_WORDS = {'a', 'an', 'the', 'at', 'in', 'on', 'to', 'for', 'of', 'and', 'or', '-'}


def _normalize_key(row):
    """Create a normalized dedup key: (description, date, paid_by)."""
    desc = (row.get('description') or '').strip().lower()
    # Remove punctuation for comparison
    desc = ''.join(c for c in desc if c.isalnum() or c == ' ')
    # Remove stop words and collapse whitespace
    tokens = [t for t in desc.split() if t not in _STOP_WORDS]
    desc = ' '.join(tokens)

    dt = (row.get('date') or '').strip()
    paid_by = (row.get('paid_by') or '').strip().lower()
    return (desc, dt, paid_by)


def detect_duplicates(rows):
    """
    ANOMALY-01: Same description (normalized), date, paid_by, and amount within ±5%.
    Severity: MEDIUM. Suggested: keep_first.
    """
    anomalies = []
    seen = {}  # key → (row_number, amount)

    for i, row in enumerate(rows):
        key = _normalize_key(row)
        amt, _, _ = normalize_amount(row.get('amount'))

        if key in seen:
            prev_row_num, prev_amt = seen[key]
            # Check amount similarity (within 5%)
            if amt is not None and prev_amt is not None:
                if prev_amt == 0:
                    is_dup = (amt == 0)
                else:
                    pct_diff = abs(amt - prev_amt) / prev_amt
                    is_dup = pct_diff <= Decimal('0.05')
            else:
                is_dup = True

            if is_dup:
                anomalies.append(_make_anomaly(
                    row_number=i + 1,
                    severity='MEDIUM',
                    anomaly_type='DUPLICATE_ENTRY',
                    raw_row=row,
                    suggested_action='keep_first',
                    details={'duplicate_of_row': prev_row_num},
                ))
        else:
            seen[key] = (i + 1, amt)

    return anomalies


# ── ANOMALY-14: Conflicting Duplicates ───────────────────────────────────────

def detect_conflicting_duplicates(rows):
    """
    ANOMALY-14: Same desc/date/paid_by but amounts differ by >5%.
    Severity: HIGH. Suggested: flag_review.
    """
    anomalies = []
    seen = {}

    for i, row in enumerate(rows):
        key = _normalize_key(row)
        amt, _, _ = normalize_amount(row.get('amount'))

        if key in seen:
            prev_row_num, prev_amt = seen[key]
            if amt is not None and prev_amt is not None and prev_amt != 0:
                pct_diff = abs(amt - prev_amt) / prev_amt
                if pct_diff > Decimal('0.05'):
                    anomalies.append(_make_anomaly(
                        row_number=i + 1,
                        severity='HIGH',
                        anomaly_type='CONFLICTING_DUPLICATE',
                        raw_row=row,
                        suggested_action='flag_review',
                        details={
                            'duplicate_of_row': prev_row_num,
                            'this_amount': str(amt),
                            'other_amount': str(prev_amt),
                        },
                    ))
        else:
            seen[key] = (i + 1, amt)

    return anomalies


# ── ANOMALY-02: Settlement Disguised as Expense ──────────────────────────────

SETTLEMENT_KEYWORDS = [
    'paid back', 'paid to', 'returned', 'reimburse',
    'refund of', 'clearing', 'settle',
]
import re as _re
_PAID_BACK_RE = _re.compile(r'\bpaid\b.{0,30}\bback\b')


def detect_settlement_disguised(row, idx):
    """
    ANOMALY-02: Description/notes contain settlement keywords.
    Severity: HIGH. Suggested: convert_to_settlement.
    """
    text = ((row.get('description') or '') + ' ' + (row.get('notes') or '')).lower()
    if any(kw in text for kw in SETTLEMENT_KEYWORDS) or _PAID_BACK_RE.search(text):
        participants = (row.get('split_with') or '').split(';')
        participants = [p.strip() for p in participants if p.strip()]
        # More likely a settlement if only 2 participants
        if len(participants) <= 2:
            return _make_anomaly(
                row_number=idx + 1,
                severity='HIGH',
                anomaly_type='SETTLEMENT_AS_EXPENSE',
                raw_row=row,
                suggested_action='convert_to_settlement',
                details={'matched_keywords': [kw for kw in SETTLEMENT_KEYWORDS if kw in text]},
            )
    return None


# ── ANOMALY-03: Negative Amount ──────────────────────────────────────────────

def detect_negative_amount(row, idx):
    """
    ANOMALY-03: Amount is negative.
    Severity: HIGH. Suggested: flag_review.
    """
    amt, _, _ = normalize_amount(row.get('amount'))
    if amt is not None and amt < 0:
        notes = (row.get('notes') or '').lower()
        desc = (row.get('description') or '').lower()
        is_refund = any(w in notes + desc for w in ['refund', 'cancel', 'return'])
        return _make_anomaly(
            row_number=idx + 1,
            severity='HIGH',
            anomaly_type='NEGATIVE_AMOUNT',
            raw_row=row,
            suggested_action='treat_as_refund' if is_refund else 'flag_review',
            details={'is_likely_refund': is_refund, 'amount': str(amt)},
        )
    return None


# ── ANOMALY-04/05: Date Issues ───────────────────────────────────────────────

def detect_ambiguous_date(row, idx):
    """ANOMALY-04: Date has two valid interpretations. Severity: HIGH."""
    parsed, status, alternatives = normalize_date(row.get('date'))
    if status == 'ambiguous':
        return _make_anomaly(
            row_number=idx + 1,
            severity='HIGH',
            anomaly_type='AMBIGUOUS_DATE',
            raw_row=row,
            suggested_action='flag_review',
            details={
                'interpretations': [str(d) for d in alternatives],
                'raw_date': row.get('date'),
            },
        )
    return None


def detect_unparseable_date(row, idx):
    """ANOMALY-05: Date cannot be parsed. Severity: HIGH."""
    parsed, status, _ = normalize_date(row.get('date'))
    if status == 'unparseable':
        return _make_anomaly(
            row_number=idx + 1,
            severity='HIGH',
            anomaly_type='UNPARSEABLE_DATE',
            raw_row=row,
            suggested_action='reject',
            details={'raw_date': row.get('date')},
        )
    return None


# ── ANOMALY-06: Missing Paid By ──────────────────────────────────────────────

MISSING_PAYER_VALUES = {'', 'unknown', "can't remember", '?', 'none', 'null', 'na', 'n/a'}


def detect_missing_paid_by(row, idx):
    """ANOMALY-06: paid_by is empty or unknown. Severity: HIGH."""
    paid_by = (row.get('paid_by') or '').strip().lower()
    if paid_by in MISSING_PAYER_VALUES:
        return _make_anomaly(
            row_number=idx + 1,
            severity='HIGH',
            anomaly_type='MISSING_PAID_BY',
            raw_row=row,
            suggested_action='reject',
            details={'raw_paid_by': row.get('paid_by')},
        )
    return None


# ── ANOMALY-07: Unknown User Name ────────────────────────────────────────────

def detect_unknown_user(row, idx, known_users):
    """ANOMALY-07: Name not in system. Severity: MEDIUM."""
    anomalies = []
    known_names = {u.name.lower(): u for u in known_users}

    # Check paid_by
    paid_by_raw = (row.get('paid_by') or '').strip()
    if paid_by_raw and paid_by_raw.lower() not in MISSING_PAYER_VALUES:
        if paid_by_raw.lower() not in known_names:
            matched, confidence = fuzzy_match_user(paid_by_raw, known_users)
            anomalies.append(_make_anomaly(
                row_number=idx + 1,
                severity='MEDIUM',
                anomaly_type='UNKNOWN_USER',
                raw_row=row,
                suggested_action='map_user',
                details={
                    'field': 'paid_by',
                    'unknown_name': paid_by_raw,
                    'closest_match': matched.name if matched else None,
                    'confidence': confidence,
                },
            ))

    # Check participants
    participants_str = row.get('split_with') or ''
    participants = [p.strip() for p in participants_str.split(';') if p.strip()]
    for name in participants:
        if name.lower() not in known_names:
            matched, confidence = fuzzy_match_user(name, known_users)
            # Don't duplicate if already reported for paid_by
            anomalies.append(_make_anomaly(
                row_number=idx + 1,
                severity='MEDIUM',
                anomaly_type='UNKNOWN_USER',
                raw_row=row,
                suggested_action='map_user',
                details={
                    'field': 'split_with',
                    'unknown_name': name,
                    'closest_match': matched.name if matched else None,
                    'confidence': confidence,
                },
            ))

    return anomalies  # returns a list, not a single anomaly


# ── ANOMALY-08: Currency Missing ─────────────────────────────────────────────

def detect_currency_missing(row, idx):
    """ANOMALY-08: Currency field empty. Severity: MEDIUM."""
    currency = (row.get('currency') or '').strip()
    if not currency:
        return _make_anomaly(
            row_number=idx + 1,
            severity='MEDIUM',
            anomaly_type='CURRENCY_MISSING',
            raw_row=row,
            suggested_action='default_inr',
            details={'raw_currency': row.get('currency')},
        )
    return None


# ── ANOMALY-09: Currency Mismatch (USD not converted) ────────────────────────

def detect_currency_mismatch(row, idx):
    """ANOMALY-09: Currency is USD — needs FX conversion. Severity: HIGH."""
    currency = (row.get('currency') or '').strip().upper()
    if currency == 'USD':
        return _make_anomaly(
            row_number=idx + 1,
            severity='HIGH',
            anomaly_type='CURRENCY_MISMATCH',
            raw_row=row,
            suggested_action='apply_fx_rate',
            details={'currency': 'USD', 'suggested_rate': '86.75'},
        )
    return None


# ── ANOMALY-10: Amount Formatting ────────────────────────────────────────────

def detect_amount_formatting(row, idx):
    """ANOMALY-10: Amount has commas, symbols, or precision issues. Severity: LOW."""
    raw = str(row.get('amount') or '')
    amt, was_modified, original = normalize_amount(raw)
    if was_modified and amt is not None:
        return _make_anomaly(
            row_number=idx + 1,
            severity='LOW',
            anomaly_type='AMOUNT_FORMATTING',
            raw_row=row,
            suggested_action='normalize',
            details={'original': original, 'normalized': str(amt)},
        )
    return None


# ── ANOMALY-11: Split Mismatch ───────────────────────────────────────────────

def detect_split_mismatch(row, idx):
    """ANOMALY-11: split_type conflicts with split_details. Severity: MEDIUM."""
    split_type = (row.get('split_type') or '').strip().lower()
    split_details = (row.get('split_details') or '').strip()

    if not split_details:
        return None

    # If split_type is 'equal' but details contain explicit amounts/percentages
    if split_type == 'equal' and split_details:
        # Check if details look like amounts or shares
        parts = [p.strip() for p in split_details.split(';')]
        has_values = any(
            any(c.isdigit() for c in p) for p in parts
        )
        if has_values:
            return _make_anomaly(
                row_number=idx + 1,
                severity='MEDIUM',
                anomaly_type='SPLIT_MISMATCH',
                raw_row=row,
                suggested_action='trust_split_details',
                details={
                    'split_type': split_type,
                    'split_details': split_details,
                },
            )

    # If percentage split, check if percentages sum to ~100
    if split_type == 'percentage' and split_details:
        import re
        pcts = re.findall(r'(\d+(?:\.\d+)?)\s*%', split_details)
        if pcts:
            total = sum(float(p) for p in pcts)
            if abs(total - 100) > 0.01:
                return _make_anomaly(
                    row_number=idx + 1,
                    severity='MEDIUM',
                    anomaly_type='SPLIT_MISMATCH',
                    raw_row=row,
                    suggested_action='flag_review',
                    details={
                        'split_type': split_type,
                        'percentage_sum': total,
                        'expected': 100,
                    },
                )

    return None


# ── ANOMALY-12: Membership Date Conflict ─────────────────────────────────────

def detect_membership_conflict(row, idx, memberships_by_name, expense_date):
    """
    ANOMALY-12: Participant listed but not active on expense date.
    Severity: MEDIUM. Suggested: exclude.
    """
    if expense_date is None:
        return []

    participants_str = row.get('split_with') or ''
    participants = [p.strip() for p in participants_str.split(';') if p.strip()]

    anomalies = []
    for name in participants:
        name_lower = name.lower()
        membership = memberships_by_name.get(name_lower)
        if membership and not membership.is_active_on(expense_date):
            anomalies.append(_make_anomaly(
                row_number=idx + 1,
                severity='MEDIUM',
                anomaly_type='MEMBERSHIP_CONFLICT',
                raw_row=row,
                suggested_action='exclude_member',
                details={
                    'member_name': name,
                    'expense_date': str(expense_date),
                    'joined_at': str(membership.joined_at),
                    'left_at': str(membership.left_at) if membership.left_at else None,
                },
            ))
    return anomalies


# ── ANOMALY-13: Zero Amount ──────────────────────────────────────────────────

def detect_zero_amount(row, idx):
    """ANOMALY-13: Amount is zero. Severity: LOW. Suggested: reject."""
    amt, _, _ = normalize_amount(row.get('amount'))
    if amt is not None and amt == 0:
        return _make_anomaly(
            row_number=idx + 1,
            severity='LOW',
            anomaly_type='ZERO_AMOUNT',
            raw_row=row,
            suggested_action='reject',
            details={},
        )
    return None


# ── ANOMALY-15: Settlement Keyword ───────────────────────────────────────────

def detect_settlement_keyword(row, idx):
    """
    ANOMALY-15: Description contains "settlement" or "debt settled".
    Same behavior as ANOMALY-02 but triggered by specific keywords.
    Severity: MEDIUM.
    """
    desc = (row.get('description') or '').lower()
    if 'settlement' in desc or 'debt settled' in desc:
        return _make_anomaly(
            row_number=idx + 1,
            severity='MEDIUM',
            anomaly_type='SETTLEMENT_KEYWORD',
            raw_row=row,
            suggested_action='convert_to_settlement',
            details={'keyword_found': 'settlement' if 'settlement' in desc else 'debt settled'},
        )
    return None
