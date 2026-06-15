"""
Expense, ExpenseParticipant, and ExchangeRate models.
Reference: AI_CONTEXT.md Section 5.2 (expenses, expense_participants, exchange_rates tables)
                        Section 9 (Currency Handling)
"""
import uuid
from django.conf import settings
from django.db import models


class ExchangeRate(models.Model):
    """
    Currency conversion rates.
    Reference: AI_CONTEXT.md Section 9.2 — seed USD→INR = 86.75
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    from_currency = models.CharField(max_length=3)
    to_currency = models.CharField(max_length=3, default='INR')
    rate = models.DecimalField(max_digits=12, decimal_places=6)
    effective_date = models.DateField()
    source = models.CharField(max_length=100, default='manual')

    class Meta:
        db_table = 'exchange_rates'
        constraints = [
            models.UniqueConstraint(
                fields=['from_currency', 'to_currency', 'effective_date'],
                name='unique_fx_rate_per_date',
            )
        ]
        ordering = ['-effective_date']

    def __str__(self):
        return f'{self.from_currency}→{self.to_currency} = {self.rate} ({self.effective_date})'


class Expense(models.Model):
    """
    A shared expense paid by one person, split among participants.
    Reference: AI_CONTEXT.md Section 5.2 (expenses table)
    """
    SPLIT_TYPE_CHOICES = [
        ('equal', 'Equal'),
        ('unequal', 'Unequal'),
        ('percentage', 'Percentage'),
        ('share', 'By Share'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    group = models.ForeignKey(
        'groups.Group',
        on_delete=models.CASCADE,
        related_name='expenses',
    )
    description = models.CharField(max_length=255)
    paid_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='expenses_paid',
    )
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)  # always in group currency (INR)
    original_amount = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    original_currency = models.CharField(max_length=3, default='INR')
    exchange_rate = models.DecimalField(max_digits=12, decimal_places=6, null=True, blank=True)
    split_type = models.CharField(max_length=20, choices=SPLIT_TYPE_CHOICES)
    expense_date = models.DateField()
    notes = models.TextField(blank=True, default='')
    is_deleted = models.BooleanField(default=False)
    imported_from = models.ForeignKey(
        'imports.ImportJob',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='imported_expenses',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='expenses_created',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'expenses'
        ordering = ['-expense_date', '-created_at']

    def __str__(self):
        return f'{self.description} — ₹{self.total_amount} by {self.paid_by}'


class ExpenseParticipant(models.Model):
    """
    How an expense is split among participants.
    Reference: AI_CONTEXT.md Section 5.2 (expense_participants table)

    Rule: sum(calculated_amount) for an expense must equal expense.total_amount
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    expense = models.ForeignKey(
        Expense,
        on_delete=models.CASCADE,
        related_name='participants',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='expense_participations',
    )
    share_value = models.DecimalField(
        max_digits=12, decimal_places=4, null=True, blank=True,
        help_text='Raw share/percentage/amount depending on split_type',
    )
    calculated_amount = models.DecimalField(
        max_digits=12, decimal_places=2,
        help_text='Final INR amount this user owes for this expense',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'expense_participants'

    def __str__(self):
        return f'{self.user.name} owes ₹{self.calculated_amount} for {self.expense.description}'
