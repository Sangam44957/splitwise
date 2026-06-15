"""
Group, GroupMembership, and ActivityLog models.
Reference: AI_CONTEXT.md Section 5.2 (groups, group_memberships, activity_logs tables)
                        Section 8 (Membership Logic)
"""
import uuid
from django.conf import settings
from django.db import models


class Group(models.Model):
    """A shared expense group (e.g. 'Flat Expenses')."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default='')
    currency = models.CharField(max_length=3, default='INR')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_groups',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'groups'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class GroupMembership(models.Model):
    """
    Time-scoped membership — tracks when a user joined and (optionally) left.
    Reference: AI_CONTEXT.md Section 8.1

    Rule: user is active on date D iff joined_at <= D AND (left_at IS NULL OR left_at >= D)
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        related_name='memberships',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='group_memberships',
    )
    joined_at = models.DateField()
    left_at = models.DateField(null=True, blank=True)  # NULL = still active
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'group_memberships'
        constraints = [
            models.UniqueConstraint(
                fields=['group', 'user', 'joined_at'],
                name='unique_group_user_joined',
            )
        ]
        ordering = ['joined_at']

    def __str__(self):
        status = f'left {self.left_at}' if self.left_at else 'active'
        return f'{self.user.name} in {self.group.name} ({status})'

    def is_active_on(self, date):
        """Check if member was active on a given date (Section 8.1 rule)."""
        return self.joined_at <= date and (self.left_at is None or self.left_at >= date)


class ActivityLog(models.Model):
    """
    Activity feed entries for a group.
    Reference: AI_CONTEXT.md Section 5.2 (activity_logs table)
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        related_name='activity_logs',
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='activities',
    )
    action = models.CharField(max_length=100)  # e.g. "added_expense", "settled_debt"
    target_id = models.UUIDField(null=True, blank=True)
    target_type = models.CharField(max_length=50, blank=True, default='')
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'activity_logs'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.actor} → {self.action} in {self.group.name}'
