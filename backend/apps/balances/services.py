"""
Balance computation service — balances are NEVER stored (DEC-01).
Reference: AI_CONTEXT.md Section 7 (Balance Calculation Logic)

All functions are pure DB queries → computations. No HTTP calls.
"""
from decimal import Decimal
from collections import defaultdict
from django.db.models import Q, Sum, F, DecimalField
from django.db.models.functions import Coalesce
from django.core.cache import cache

from apps.expenses.models import Expense, ExpenseParticipant
from apps.settlements.models import Settlement


def invalidate_group_balances(group_id):
    """Invalidate the cached group balances."""
    cache.delete(f'group_balances_{group_id}')

def get_group_balances(group_id):
    """
    Section 7.2: Compute net balance for every member in a group.

    For each user U:
        balance = paid_for_others - owes_others + received - sent

    Returns: dict {user_id: Decimal balance}
        Positive = group owes user (user is owed)
        Negative = user owes the group
    """
    cache_key = f'group_balances_{group_id}'
    cached_balances = cache.get(cache_key)
    if cached_balances is not None:
        return cached_balances

    balances = defaultdict(Decimal)

    # Calculate Total Expenses Paid By Users (Total amount they paid for the group)
    expenses_paid = Expense.objects.filter(
        group_id=group_id, is_deleted=False
    ).values('paid_by_id').annotate(
        total_paid=Sum('total_amount')
    )
    for p in expenses_paid:
        balances[p['paid_by_id']] += p['total_paid'] or Decimal('0')

    # Calculate Total User Shares (Amount each user consumed from expenses)
    # Regardless of who paid, this is what the user owes to the group pool.
    user_shares = ExpenseParticipant.objects.filter(
        expense__group_id=group_id, expense__is_deleted=False
    ).values('user_id').annotate(
        total_share=Sum('calculated_amount')
    )
    for s in user_shares:
        balances[s['user_id']] -= s['total_share'] or Decimal('0')

    # Settlements — per Section 7.1:
    # received = settlements where paid_to == user → +amount
    settlements_received = Settlement.objects.filter(
        group_id=group_id, is_deleted=False
    ).values('paid_to_id').annotate(
        total_received=Sum('amount')
    )
    for r in settlements_received:
        balances[r['paid_to_id']] += r['total_received'] or Decimal('0')

    # sent = settlements where paid_by == user → -amount
    settlements_sent = Settlement.objects.filter(
        group_id=group_id, is_deleted=False
    ).values('paid_by_id').annotate(
        total_sent=Sum('amount')
    )
    for s in settlements_sent:
        balances[s['paid_by_id']] -= s['total_sent'] or Decimal('0')

    final_balances = dict(balances)
    cache.set(cache_key, final_balances, timeout=60 * 5)  # Cache for 5 minutes
    return final_balances


def compute_balance(user_id, group_id):
    """Section 7.2: Net balance for a single user in a group."""
    all_balances = get_group_balances(group_id)
    return all_balances.get(user_id, Decimal('0'))


def explain_balance(user_id, group_id):
    """
    Section 7.3: Ledger trace showing every line item contributing to balance.
    For Rohan's requirement: "I want to see exactly which expenses make that up."

    Returns: list of ledger entries sorted by date
    """
    entries = []

    # Expenses
    expenses = Expense.objects.filter(
        group_id=group_id, is_deleted=False
    ).select_related('paid_by').prefetch_related('participants__user')

    for expense in expenses:
        user_participant = None
        for p in expense.participants.all():
            if p.user_id == user_id:
                user_participant = p
                break

        if expense.paid_by_id == user_id:
            # User paid for this expense
            user_share = user_participant.calculated_amount if user_participant else Decimal('0')
            others_share = expense.total_amount - user_share
            if others_share > 0:
                entries.append({
                    'type': 'paid_for_others',
                    'description': expense.description,
                    'date': str(expense.expense_date),
                    'expense_id': str(expense.id),
                    'total_amount': str(expense.total_amount),
                    'your_share': str(user_share),
                    'amount': str(others_share),
                })
        elif user_participant:
            entries.append({
                'type': 'owes',
                'description': expense.description,
                'date': str(expense.expense_date),
                'expense_id': str(expense.id),
                'paid_by': expense.paid_by.name,
                'amount': str(-user_participant.calculated_amount),
            })

    # Settlements
    settlements = Settlement.objects.filter(
        group_id=group_id, is_deleted=False
    ).filter(Q(paid_by_id=user_id) | Q(paid_to_id=user_id)).select_related('paid_by', 'paid_to')

    for settlement in settlements:
        if settlement.paid_to_id == user_id:
            entries.append({
                'type': 'received',
                'description': f'Settlement from {settlement.paid_by.name}',
                'date': str(settlement.settled_at),
                'settlement_id': str(settlement.id),
                'from': settlement.paid_by.name,
                'amount': str(settlement.amount),
            })
        if settlement.paid_by_id == user_id:
            entries.append({
                'type': 'sent',
                'description': f'Settlement to {settlement.paid_to.name}',
                'date': str(settlement.settled_at),
                'settlement_id': str(settlement.id),
                'to': settlement.paid_to.name,
                'amount': str(-settlement.amount),
            })

    entries.sort(key=lambda x: x['date'])
    return entries


def suggest_settlements(group_id):
    """
    Section 7.4: Greedy min-transactions algorithm.
    "One number per person. Who pays whom, how much, done."

    Returns: list of {from_id, from_name, to_id, to_name, amount}
    """
    from apps.users.models import User

    balances = get_group_balances(group_id)

    # Filter out zero balances
    non_zero = [
        (uid, bal) for uid, bal in balances.items()
        if abs(bal) > Decimal('0.01')
    ]

    creditors = []  # positive balance = owed money
    debtors = []    # negative balance = owes money

    for uid, bal in non_zero:
        if bal > 0:
            creditors.append([uid, bal])
        else:
            debtors.append([uid, -bal])  # store as positive

    creditors.sort(key=lambda x: x[1], reverse=True)
    debtors.sort(key=lambda x: x[1], reverse=True)

    user_ids = [uid for uid, _ in creditors + debtors]
    users = {u.id: u.name for u in User.objects.filter(id__in=user_ids)}

    suggestions = []

    while creditors and debtors:
        creditor = creditors[0]
        debtor = debtors[0]

        amount = min(creditor[1], debtor[1])
        amount = Decimal(str(amount)).quantize(Decimal('0.01'))

        if amount > 0:
            suggestions.append({
                'from_id': str(debtor[0]),
                'from_name': users.get(debtor[0], 'Unknown'),
                'to_id': str(creditor[0]),
                'to_name': users.get(creditor[0], 'Unknown'),
                'amount': str(amount),
            })

        creditor[1] -= amount
        debtor[1] -= amount

        if creditor[1] <= Decimal('0.01'):
            creditors.pop(0)
        if debtor[1] <= Decimal('0.01'):
            debtors.pop(0)

    return suggestions
