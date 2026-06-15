"""
Group serializers.
Reference: AI_CONTEXT.md Section 11.3 (Groups endpoints)
"""
from rest_framework import serializers
from apps.users.serializers import UserSerializer
from .models import Group, GroupMembership, ActivityLog


class GroupMembershipSerializer(serializers.ModelSerializer):
    """Membership with user details and time-scope dates."""
    user = UserSerializer(read_only=True)
    user_id = serializers.UUIDField(write_only=True)

    class Meta:
        model = GroupMembership
        fields = [
            'id', 'user', 'user_id', 'joined_at', 'left_at', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def validate(self, data):
        if data.get('left_at') and data.get('joined_at'):
            if data['left_at'] < data['joined_at']:
                raise serializers.ValidationError(
                    {'left_at': 'Leave date cannot be before join date.'}
                )
        return data


class GroupSerializer(serializers.ModelSerializer):
    """Group with nested member list."""
    members = GroupMembershipSerializer(source='memberships', many=True, read_only=True)
    created_by = UserSerializer(read_only=True)
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Group
        fields = [
            'id', 'name', 'description', 'currency',
            'created_by', 'member_count', 'members',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']

    def get_member_count(self, obj):
        return obj.memberships.filter(left_at__isnull=True).count()


class GroupCreateSerializer(serializers.ModelSerializer):
    """Create group — sets created_by to the request user."""

    class Meta:
        model = Group
        fields = ['name', 'description', 'currency']

    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class ActivityLogSerializer(serializers.ModelSerializer):
    """Activity log entries."""
    actor = UserSerializer(read_only=True)

    class Meta:
        model = ActivityLog
        fields = [
            'id', 'actor', 'action', 'target_id',
            'target_type', 'metadata', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']
