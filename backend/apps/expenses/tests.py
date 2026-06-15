"""
Tests for split calculation service.
Reference: AI_CONTEXT.md Section 6 (Split Type Logic), Section 15.2

Priority 1: Balance service — equal, unequal, percentage, share splits
Priority 7: Split calculation rounding (sum must always == total)
"""
import pytest
from decimal import Decimal
from apps.expenses.services import (
    calculate_equal_split,
    calculate_unequal_split,
    calculate_percentage_split,
    calculate_share_split,
    calculate_splits,
)


# ── Equal Split Tests ────────────────────────────────────────────────────────

class TestEqualSplit:
    """Section 6.1: Equal split tests."""

    def test_three_people_equal(self):
        """100 / 3 = 33.33, 33.33, 33.34 (remainder to payer)."""
        result = calculate_equal_split(
            Decimal('100'), ['A', 'B', 'C'], payer_id='A'
        )
        amounts = {uid: amt for uid, amt in result}
        assert len(amounts) == 3
        assert sum(amounts.values()) == Decimal('100')
        # Payer gets the remainder
        assert amounts['A'] == Decimal('33.34')
        assert amounts['B'] == Decimal('33.33')
        assert amounts['C'] == Decimal('33.33')

    def test_single_person(self):
        """100 / 1 = 100."""
        result = calculate_equal_split(Decimal('100'), ['A'], payer_id='A')
        assert result == [('A', Decimal('100'))]

    def test_two_people_even(self):
        """100 / 2 = 50, 50."""
        result = calculate_equal_split(Decimal('100'), ['A', 'B'], payer_id='A')
        amounts = {uid: amt for uid, amt in result}
        assert amounts['A'] == Decimal('50')
        assert amounts['B'] == Decimal('50')

    def test_four_people_household(self):
        """48000 / 4 = 12000 each (even division)."""
        result = calculate_equal_split(
            Decimal('48000'), ['aisha', 'rohan', 'priya', 'meera'],
            payer_id='aisha'
        )
        amounts = {uid: amt for uid, amt in result}
        assert sum(amounts.values()) == Decimal('48000')
        assert all(amt == Decimal('12000') for amt in amounts.values())

    def test_sum_always_equals_total(self):
        """Rounding rule: sum must always equal total exactly."""
        for total in [Decimal('100'), Decimal('99.99'), Decimal('1'),
                      Decimal('7.77'), Decimal('10000.01')]:
            for n in range(1, 8):
                ids = [f'user_{i}' for i in range(n)]
                result = calculate_equal_split(total, ids, payer_id=ids[0])
                assert sum(amt for _, amt in result) == total, \
                    f'Failed for total={total}, n={n}'

    def test_zero_participants_raises(self):
        with pytest.raises(ValueError, match='zero participants'):
            calculate_equal_split(Decimal('100'), [])


# ── Unequal Split Tests ──────────────────────────────────────────────────────

class TestUnequalSplit:
    """Section 6.2: Unequal split tests."""

    def test_explicit_amounts(self):
        """Rohan 700, Priya 400, Meera 400 = 1500."""
        result = calculate_unequal_split(
            Decimal('1500'),
            {'rohan': Decimal('700'), 'priya': Decimal('400'), 'meera': Decimal('400')}
        )
        amounts = dict(result)
        assert amounts['rohan'] == Decimal('700')
        assert amounts['priya'] == Decimal('400')
        assert amounts['meera'] == Decimal('400')
        assert sum(amounts.values()) == Decimal('1500')

    def test_rounding_tolerance(self):
        """Sum mismatch within 0.01 should auto-correct."""
        result = calculate_unequal_split(
            Decimal('100'),
            {'A': Decimal('33.33'), 'B': Decimal('33.33'), 'C': Decimal('33.33')}
        )
        assert sum(amt for _, amt in result) == Decimal('100')

    def test_mismatch_over_tolerance_raises(self):
        """Sum mismatch > 0.01 should raise ValueError."""
        with pytest.raises(ValueError, match='mismatch'):
            calculate_unequal_split(
                Decimal('100'),
                {'A': Decimal('50'), 'B': Decimal('40')}
            )


# ── Percentage Split Tests ───────────────────────────────────────────────────

class TestPercentageSplit:
    """Section 6.3: Percentage split tests."""

    def test_percentages_sum_to_100(self):
        """30% + 30% + 30% + 10% = 100%."""
        result = calculate_percentage_split(
            Decimal('1440'),
            {'A': 30, 'B': 30, 'C': 30, 'D': 10},
            payer_id='A'
        )
        amounts = dict(result)
        assert sum(amounts.values()) == Decimal('1440')
        assert amounts['D'] == Decimal('144')  # 10% of 1440

    def test_rounding_correction(self):
        """Percentages that produce rounding issues."""
        result = calculate_percentage_split(
            Decimal('100'),
            {'A': Decimal('33.33'), 'B': Decimal('33.33'), 'C': Decimal('33.34')},
            payer_id='A'
        )
        assert sum(amt for _, amt in result) == Decimal('100')

    def test_invalid_percentage_sum_raises(self):
        """Sum != 100 should raise."""
        with pytest.raises(ValueError, match='100'):
            calculate_percentage_split(
                Decimal('100'),
                {'A': 50, 'B': 40}  # sum = 90
            )

    def test_pizza_friday_scenario(self):
        """AI_CONTEXT.md: Pizza Friday ₹1440 at 30/30/30/20 (sums to 110)."""
        # This should raise because 30+30+30+20 = 110 != 100
        with pytest.raises(ValueError):
            calculate_percentage_split(
                Decimal('1440'),
                {'aisha': 30, 'rohan': 30, 'priya': 30, 'meera': 20}
            )


# ── Share Split Tests ────────────────────────────────────────────────────────

class TestShareSplit:
    """Section 6.4: Share split tests."""

    def test_scooter_rental(self):
        """Aisha:1, Rohan:2, Priya:1, Dev:2 — total shares = 6."""
        result = calculate_share_split(
            Decimal('3600'),
            {'aisha': 1, 'rohan': 2, 'priya': 1, 'dev': 2},
            payer_id='priya'
        )
        amounts = dict(result)
        assert sum(amounts.values()) == Decimal('3600')
        assert amounts['aisha'] == Decimal('600')
        assert amounts['rohan'] == Decimal('1200')
        assert amounts['dev'] == Decimal('1200')

    def test_equal_shares(self):
        """All shares = 1 should equal an equal split."""
        result = calculate_share_split(
            Decimal('1000'),
            {'A': 1, 'B': 1, 'C': 1, 'D': 1},
            payer_id='A'
        )
        amounts = dict(result)
        assert all(amt == Decimal('250') for amt in amounts.values())

    def test_zero_shares_raises(self):
        with pytest.raises(ValueError, match='zero'):
            calculate_share_split(Decimal('100'), {'A': 0, 'B': 0})


# ── Unified Entry Point Tests ────────────────────────────────────────────────

class TestCalculateSplits:
    """Test the unified calculate_splits dispatcher."""

    def test_equal_dispatch(self):
        result = calculate_splits(
            Decimal('100'), 'equal',
            participant_ids=['A', 'B'], payer_id='A'
        )
        assert sum(amt for _, amt in result) == Decimal('100')

    def test_invalid_type_raises(self):
        with pytest.raises(ValueError, match='Unknown split type'):
            calculate_splits(Decimal('100'), 'invalid')

    def test_missing_data_raises(self):
        with pytest.raises(ValueError, match='required'):
            calculate_splits(Decimal('100'), 'unequal')
