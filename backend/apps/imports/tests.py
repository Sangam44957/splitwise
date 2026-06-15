"""
Tests for anomaly detectors and normalizers.
Reference: AI_CONTEXT.md Section 10.4 (Anomaly Types), Section 15.1
"""
import pytest
from decimal import Decimal
from datetime import date
from apps.imports.normalizers import normalize_amount, normalize_date, fuzzy_match_user
from apps.imports.anomaly_detectors import (
    detect_duplicates,
    detect_settlement_disguised,
    detect_negative_amount,
    detect_ambiguous_date,
    detect_unparseable_date,
    detect_missing_paid_by,
    detect_currency_missing,
    detect_currency_mismatch,
    detect_amount_formatting,
    detect_zero_amount,
    detect_split_mismatch,
)


# ── Normalizer Tests ─────────────────────────────────────────────────────────

class TestNormalizeAmount:
    def test_plain_number(self):
        amt, modified, _ = normalize_amount('1200')
        assert amt == Decimal('1200.00')
        assert not modified

    def test_with_commas(self):
        amt, modified, _ = normalize_amount('1,200')
        assert amt == Decimal('1200.00')
        assert modified

    def test_with_symbol(self):
        amt, modified, _ = normalize_amount('₹500')
        assert amt == Decimal('500.00')
        assert modified

    def test_precision_rounding(self):
        amt, modified, _ = normalize_amount('899.995')
        assert amt == Decimal('900.00')
        assert modified

    def test_negative(self):
        amt, _, _ = normalize_amount('-30')
        assert amt == Decimal('-30.00')

    def test_unparseable(self):
        amt, _, _ = normalize_amount('abc')
        assert amt is None


class TestNormalizeDate:
    def test_iso_format(self):
        d, status, _ = normalize_date('2026-02-01')
        assert d == date(2026, 2, 1)
        assert status == 'ok'

    def test_dd_mm_yyyy(self):
        d, status, _ = normalize_date('15/03/2026')
        assert d == date(2026, 3, 15)
        assert status == 'ok'

    def test_ambiguous_date(self):
        """04/05/2026 could be Apr 5 or May 4."""
        d, status, alts = normalize_date('04/05/2026')
        assert status == 'ambiguous'
        assert len(alts) == 2

    def test_unparseable(self):
        d, status, _ = normalize_date('not a date')
        assert status == 'unparseable'

    def test_month_day_no_year(self):
        """'Mar 14' → should parse with default year."""
        d, status, _ = normalize_date('Mar 14', default_year=2026)
        assert d == date(2026, 3, 14)
        assert status == 'ok'


# ── Anomaly Detector Tests ───────────────────────────────────────────────────

class TestDuplicateDetector:
    def test_exact_duplicate(self):
        rows = [
            {'description': 'Dinner at Marina Bites', 'date': '2026-02-08',
             'paid_by': 'Dev', 'amount': '3200'},
            {'description': 'dinner - marina bites', 'date': '2026-02-08',
             'paid_by': 'Dev', 'amount': '3200'},
        ]
        anomalies = detect_duplicates(rows)
        assert len(anomalies) == 1
        assert anomalies[0]['anomaly_type'] == 'DUPLICATE_ENTRY'
        assert anomalies[0]['severity'] == 'MEDIUM'

    def test_case_insensitive(self):
        rows = [
            {'description': 'Groceries', 'date': '2026-02-03', 'paid_by': 'Priya', 'amount': '2340'},
            {'description': 'groceries', 'date': '2026-02-03', 'paid_by': 'priya', 'amount': '2340'},
        ]
        anomalies = detect_duplicates(rows)
        assert len(anomalies) == 1

    def test_amount_within_5_percent(self):
        rows = [
            {'description': 'Test', 'date': '2026-01-01', 'paid_by': 'A', 'amount': '100'},
            {'description': 'test', 'date': '2026-01-01', 'paid_by': 'A', 'amount': '104'},
        ]
        anomalies = detect_duplicates(rows)
        assert len(anomalies) == 1  # 4% diff, within tolerance

    def test_no_false_positive(self):
        rows = [
            {'description': 'Rent', 'date': '2026-02-01', 'paid_by': 'Aisha', 'amount': '48000'},
            {'description': 'Rent', 'date': '2026-03-01', 'paid_by': 'Aisha', 'amount': '48000'},
        ]
        anomalies = detect_duplicates(rows)
        assert len(anomalies) == 0  # different dates


class TestSettlementDetector:
    def test_paid_back(self):
        row = {'description': 'Rohan paid Aisha back', 'notes': '', 'split_with': 'Aisha'}
        result = detect_settlement_disguised(row, 0)
        assert result is not None
        assert result['anomaly_type'] == 'SETTLEMENT_AS_EXPENSE'

    def test_no_false_positive(self):
        row = {'description': 'Groceries BigBasket', 'notes': '', 'split_with': 'A;B;C;D'}
        result = detect_settlement_disguised(row, 0)
        assert result is None


class TestDateDetectors:
    def test_ambiguous(self):
        row = {'date': '04/05/2026'}
        result = detect_ambiguous_date(row, 0)
        assert result is not None
        assert result['anomaly_type'] == 'AMBIGUOUS_DATE'

    def test_unparseable(self):
        row = {'date': 'Mar 14'}
        # 'Mar 14' is parseable with our normalizer
        result = detect_unparseable_date(row, 0)
        assert result is None

    def test_truly_unparseable(self):
        row = {'date': 'whenever'}
        result = detect_unparseable_date(row, 0)
        assert result is not None


class TestOtherDetectors:
    def test_missing_paid_by(self):
        row = {'paid_by': ''}
        assert detect_missing_paid_by(row, 0) is not None

        row = {'paid_by': "can't remember"}
        assert detect_missing_paid_by(row, 0) is not None

    def test_currency_missing(self):
        row = {'currency': ''}
        assert detect_currency_missing(row, 0) is not None

    def test_currency_mismatch_usd(self):
        row = {'currency': 'USD'}
        assert detect_currency_mismatch(row, 0) is not None

    def test_amount_formatting(self):
        row = {'amount': '1,200'}
        result = detect_amount_formatting(row, 0)
        assert result is not None
        assert result['anomaly_type'] == 'AMOUNT_FORMATTING'

    def test_zero_amount(self):
        row = {'amount': '0'}
        assert detect_zero_amount(row, 0) is not None

    def test_negative_amount(self):
        row = {'amount': '-30', 'notes': 'refund', 'description': 'Parasailing refund'}
        result = detect_negative_amount(row, 0)
        assert result is not None
        assert result['details']['is_likely_refund'] is True

    def test_split_mismatch(self):
        row = {'split_type': 'equal', 'split_details': 'Aisha 1; Rohan 1; Priya 1; Sam 1'}
        result = detect_split_mismatch(row, 0)
        assert result is not None
        assert result['anomaly_type'] == 'SPLIT_MISMATCH'
