"""
Settlement serializers.
Reference: AI_CONTEXT.md Section 11.3 (Settlements endpoints)
"""
from rest_framework import serializers
from apps.users.serializers import UserSerializer
from .models import Settlement


class SettlementSerializer(serializers.ModelSerializer):
    """Read serializer for settlements."""
    paid_by = UserSerializer(read_only=True)
    paid_to = UserSerializer(read_only=True)
    created_by = UserSerializer(read_only=True)

    class Meta:
        model = Settlement
        fields = [
            'id', 'group', 'paid_by', 'paid_to', 'amount',
            'currency', 'settled_at', 'notes', 'is_deleted',
            'created_by', 'created_at',
        ]
        read_only_fields = ['id', 'created_by', 'created_at']


class SettlementCreateSerializer(serializers.Serializer):
    """Create serializer for settlements."""
    paid_by_id = serializers.UUIDField()
    paid_to_id = serializers.UUIDField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    settled_at = serializers.DateField()
    notes = serializers.CharField(required=False, default='', allow_blank=True)

    def validate(self, data):
        if data['paid_by_id'] == data['paid_to_id']:
            raise serializers.ValidationError('Cannot settle with yourself.')
        if data['amount'] <= 0:
            raise serializers.ValidationError({'amount': 'Amount must be positive.'})
        return data
