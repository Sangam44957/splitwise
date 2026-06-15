"""
Split calculation service — the core calculation engine.
Reference: AI_CONTEXT.md Section 6 (Split Type Logic)

Every split type produces a list of (user_id, calculated_amount) pairs
that sum EXACTLY to the expense total.

Rounding rule (Section 6.5): remainder always goes to participant[0] (the payer).
"""
from decimal import Decimal, ROUND_HALF_UP


def _round2(value):
    """Round to 2 decimal places using banker's rounding."""
    return Decimal(str(value)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def _apply_remainder(calculated, total_amount, payer_index=0):
    """
    Guarantee sum(calculated) == total_amount exactly.
    Add/subtract any rounding remainder to payer's share (Section 6.5).
    """
    current_sum = sum(calculated)
    diff = _round2(total_amount - current_sum)
    if diff != 0:
        calculated[payer_index] = _round2(calculated[payer_index] + diff)
    return calculated


def calculate_equal_split(total_amount, participant_ids, payer_id=None):
    """
    Section 6.1: Equal split among all participants.

    Returns: list of (user_id, calculated_amount) tuples
    """
    total = Decimal(str(total_amount))
    n = len(participant_ids)
    if n == 0:
        raise ValueError('Cannot split with zero participants.')

    raw_share = total / n
    shares = [_round2(raw_share) for _ in participant_ids]

    # Find payer index for remainder assignment
    payer_index = 0
    if payer_id:
        try:
            payer_index = list(participant_ids).index(payer_id)
        except ValueError:
            payer_index = 0

    shares = _apply_remainder(shares, total, payer_index)

    return list(zip(participant_ids, shares))


def calculate_unequal_split(total_amount, user_amounts):
    """
    Section 6.2: Unequal split with explicit amounts per user.

    Args:
        user_amounts: dict of {user_id: explicit_amount}

    Returns: list of (user_id, calculated_amount) tuples
    Raises: ValueError if sum mismatch > 0.01
    """
    total = Decimal(str(total_amount))
    amounts = {uid: _round2(amt) for uid, amt in user_amounts.items()}
    amount_sum = sum(amounts.values())
    mismatch = abs(total - amount_sum)

    if mismatch > Decimal('0.01'):
        raise ValueError(
            f'Unequal split amounts sum to {amount_sum}, '
            f'but total is {total} (mismatch: {mismatch}).'
        )

    # If mismatch ≤ 0.01, adjust the largest share
    if mismatch > 0:
        largest_uid = max(amounts, key=lambda uid: amounts[uid])
        amounts[largest_uid] = _round2(amounts[largest_uid] + (total - amount_sum))

    return list(amounts.items())


def calculate_percentage_split(total_amount, user_percentages, payer_id=None):
    """
    Section 6.3: Percentage split.

    Args:
        user_percentages: dict of {user_id: percentage}

    Returns: list of (user_id, calculated_amount) tuples
    Raises: ValueError if percentages don't sum to 100 ± 0.01
    """
    total = Decimal(str(total_amount))
    percentages = {uid: Decimal(str(pct)) for uid, pct in user_percentages.items()}
    pct_sum = sum(percentages.values())

    if abs(pct_sum - Decimal('100')) > Decimal('0.01'):
        raise ValueError(
            f'Percentages sum to {pct_sum}, expected 100.'
        )

    participant_ids = list(percentages.keys())
    calculated = [_round2((percentages[uid] / Decimal('100')) * total) for uid in participant_ids]

    # Find payer index for remainder
    payer_index = 0
    if payer_id:
        try:
            payer_index = participant_ids.index(payer_id)
        except ValueError:
            payer_index = 0

    calculated = _apply_remainder(calculated, total, payer_index)

    return list(zip(participant_ids, calculated))


def calculate_share_split(total_amount, user_shares, payer_id=None):
    """
    Section 6.4: Split by shares (e.g. {A: 2, B: 1, C: 1}).

    Args:
        user_shares: dict of {user_id: shares}

    Returns: list of (user_id, calculated_amount) tuples
    """
    total = Decimal(str(total_amount))
    shares = {uid: Decimal(str(s)) for uid, s in user_shares.items()}
    total_shares = sum(shares.values())

    if total_shares == 0:
        raise ValueError('Total shares cannot be zero.')

    participant_ids = list(shares.keys())
    calculated = [
        _round2((shares[uid] / total_shares) * total) for uid in participant_ids
    ]

    payer_index = 0
    if payer_id:
        try:
            payer_index = participant_ids.index(payer_id)
        except ValueError:
            payer_index = 0

    calculated = _apply_remainder(calculated, total, payer_index)

    return list(zip(participant_ids, calculated))


def calculate_splits(total_amount, split_type, participant_ids=None,
                     split_data=None, payer_id=None):
    """
    Unified entry point — dispatches to the correct split calculator.

    Args:
        total_amount: total expense amount (Decimal or number)
        split_type: 'equal' | 'unequal' | 'percentage' | 'share'
        participant_ids: list of user_ids (required for equal split)
        split_data: dict of {user_id: value} (required for other split types)
        payer_id: the payer's user_id (for remainder assignment)

    Returns: list of (user_id, calculated_amount) tuples
    """
    if split_type == 'equal':
        if not participant_ids:
            raise ValueError('participant_ids required for equal split.')
        return calculate_equal_split(total_amount, participant_ids, payer_id)

    elif split_type == 'unequal':
        if not split_data:
            raise ValueError('split_data required for unequal split.')
        return calculate_unequal_split(total_amount, split_data)

    elif split_type == 'percentage':
        if not split_data:
            raise ValueError('split_data required for percentage split.')
        return calculate_percentage_split(total_amount, split_data, payer_id)

    elif split_type == 'share':
        if not split_data:
            raise ValueError('split_data required for share split.')
        return calculate_share_split(total_amount, split_data, payer_id)

    else:
        raise ValueError(f'Unknown split type: {split_type}')
