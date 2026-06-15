"""
Expense serializers. Split calculation logic is NOT here — it's in services.py (Phase 3).
Reference: AI_CONTEXT.md Section 11.3 (Expense endpoints)
"""
from rest_framework import serializers
from apps.users.serializers import UserSerializer
from .models import Expense, ExpenseParticipant, ExchangeRate


class ExpenseParticipantSerializer(serializers.ModelSerializer):
    """Participant in an expense with computed share."""
    user = UserSerializer(read_only=True)
    user_id = serializers.UUIDField(write_only=True)

    class Meta:
        model = ExpenseParticipant
        fields = [
            'id', 'user', 'user_id', 'share_value',
            'calculated_amount', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class ExpenseSerializer(serializers.ModelSerializer):
    """Read serializer for expenses with nested participants."""
    paid_by = UserSerializer(read_only=True)
    created_by = UserSerializer(read_only=True)
    participants = ExpenseParticipantSerializer(many=True, read_only=True)

    class Meta:
        model = Expense
        fields = [
            'id', 'group', 'description', 'paid_by', 'total_amount',
            'original_amount', 'original_currency', 'exchange_rate',
            'split_type', 'expense_date', 'notes', 'is_deleted',
            'participants', 'created_by', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']


class ExpenseCreateSerializer(serializers.Serializer):
    """
    Create/update serializer for expenses.
    Accepts participants_data for split calculation (handled in services.py).
    """
    description = serializers.CharField(max_length=255)
    paid_by_id = serializers.UUIDField()
    total_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    original_amount = serializers.DecimalField(
        max_digits=12, decimal_places=4, required=False, allow_null=True,
    )
    original_currency = serializers.CharField(max_length=3, default='INR')
    exchange_rate = serializers.DecimalField(
        max_digits=12, decimal_places=6, required=False, allow_null=True,
    )
    split_type = serializers.ChoiceField(
        choices=['equal', 'unequal', 'percentage', 'share'],
    )
    expense_date = serializers.DateField()
    notes = serializers.CharField(required=False, default='', allow_blank=True)
    # participants_data: list of {user_id, share_value} for non-equal splits
    participants_data = serializers.ListField(
        child=serializers.DictField(), required=False, default=list,
    )


class ExchangeRateSerializer(serializers.ModelSerializer):
    """Exchange rate serializer."""

    class Meta:
        model = ExchangeRate
        fields = [
            'id', 'from_currency', 'to_currency', 'rate',
            'effective_date', 'source',
        ]
        read_only_fields = ['id']
