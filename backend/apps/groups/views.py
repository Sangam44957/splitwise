"""
Group views: CRUD for groups, member management, activity feed.
Reference: AI_CONTEXT.md Section 11.3 (Groups endpoints)
"""
from datetime import date
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.generics import ListAPIView
from drf_spectacular.utils import extend_schema

from config.api_response import success_response, error_response
from apps.users.models import User
from .models import Group, GroupMembership, ActivityLog
from .serializers import (
    GroupSerializer,
    GroupCreateSerializer,
    GroupMembershipSerializer,
    ActivityLogSerializer,
)
import structlog

logger = structlog.get_logger(__name__)


def log_activity(group, actor, action, target_id=None, target_type='', metadata=None):
    """Helper to create activity log entries."""
    ActivityLog.objects.create(
        group=group,
        actor=actor,
        action=action,
        target_id=target_id,
        target_type=target_type,
        metadata=metadata or {},
    )
    logger.info(
        "activity_logged",
        group_id=str(group.id),
        actor_id=str(actor.id),
        action=action,
        target_id=str(target_id) if target_id else None,
        target_type=target_type,
        metadata=metadata
    )


class GroupListCreateView(APIView):
    """
    GET  /groups/           → List groups for current user
    POST /groups/           → Create group
    """

    @extend_schema(responses={200: GroupSerializer(many=True)})
    def get(self, request):
        # Only groups where the current user is a member
        group_ids = GroupMembership.objects.filter(
            user=request.user,
        ).values_list('group_id', flat=True).distinct()
        groups = Group.objects.filter(id__in=group_ids)
        serializer = GroupSerializer(groups, many=True)
        return success_response(data=serializer.data)

    @extend_schema(request=GroupCreateSerializer, responses={201: GroupSerializer})
    def post(self, request):
        serializer = GroupCreateSerializer(
            data=request.data, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        group = serializer.save()

        # Auto-add creator as member
        GroupMembership.objects.create(
            group=group,
            user=request.user,
            joined_at=date.today(),
        )

        log_activity(group, request.user, 'created_group', group.id, 'group')

        return success_response(
            data=GroupSerializer(group).data,
            message='Group created.',
            status_code=status.HTTP_201_CREATED,
        )


class GroupDetailView(APIView):
    """
    GET    /groups/{id}/    → Group detail
    PATCH  /groups/{id}/    → Update group
    DELETE /groups/{id}/    → Soft delete group
    """

    def _get_group(self, group_id, user):
        try:
            group = Group.objects.get(id=group_id)
        except Group.DoesNotExist:
            return None
        # Verify membership
        if not GroupMembership.objects.filter(group=group, user=user).exists():
            return None
        return group

    @extend_schema(responses={200: GroupSerializer})
    def get(self, request, group_id):
        group = self._get_group(group_id, request.user)
        if not group:
            return error_response(
                message='Group not found.', status_code=status.HTTP_404_NOT_FOUND
            )
        return success_response(data=GroupSerializer(group).data)

    @extend_schema(request=GroupCreateSerializer, responses={200: GroupSerializer})
    def patch(self, request, group_id):
        group = self._get_group(group_id, request.user)
        if not group:
            return error_response(
                message='Group not found.', status_code=status.HTTP_404_NOT_FOUND
            )
        serializer = GroupCreateSerializer(group, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(
            data=GroupSerializer(group).data, message='Group updated.'
        )

    def delete(self, request, group_id):
        group = self._get_group(group_id, request.user)
        if not group:
            return error_response(
                message='Group not found.', status_code=status.HTTP_404_NOT_FOUND
            )
        group.delete()
        return success_response(message='Group deleted.')


class GroupMemberListView(APIView):
    """
    GET  /groups/{id}/members/          → List members with membership dates
    POST /groups/{id}/members/          → Add member (with join date)
    """

    def _get_group(self, group_id, user):
        try:
            group = Group.objects.get(id=group_id)
        except Group.DoesNotExist:
            return None
        if not GroupMembership.objects.filter(group=group, user=user).exists():
            return None
        return group

    @extend_schema(responses={200: GroupMembershipSerializer(many=True)})
    def get(self, request, group_id):
        group = self._get_group(group_id, request.user)
        if not group:
            return error_response(
                message='Group not found.', status_code=status.HTTP_404_NOT_FOUND
            )
        memberships = group.memberships.select_related('user').all()
        serializer = GroupMembershipSerializer(memberships, many=True)
        return success_response(data=serializer.data)

    @extend_schema(request=GroupMembershipSerializer, responses={201: GroupMembershipSerializer})
    def post(self, request, group_id):
        group = self._get_group(group_id, request.user)
        if not group:
            return error_response(
                message='Group not found.', status_code=status.HTTP_404_NOT_FOUND
            )

        user_id = request.data.get('user_id')
        try:
            member_user = User.objects.get(id=user_id)
        except (User.DoesNotExist, ValueError):
            return error_response(
                errors={'user_id': ['User not found.']},
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        # Check for existing active membership
        if GroupMembership.objects.filter(
            group=group, user=member_user, left_at__isnull=True
        ).exists():
            return error_response(
                errors={'user_id': ['User is already an active member.']},
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        serializer = GroupMembershipSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        membership = GroupMembership.objects.create(
            group=group,
            user=member_user,
            joined_at=serializer.validated_data.get('joined_at', date.today()),
            left_at=serializer.validated_data.get('left_at'),
        )

        log_activity(
            group, request.user, 'added_member',
            member_user.id, 'user',
            {'member_name': member_user.name},
        )

        return success_response(
            data=GroupMembershipSerializer(membership).data,
            message=f'{member_user.name} added to group.',
            status_code=status.HTTP_201_CREATED,
        )


class GroupMemberDetailView(APIView):
    """
    PATCH  /groups/{id}/members/{user_id}/   → Update member (set leave date)
    DELETE /groups/{id}/members/{user_id}/   → Remove member (set leave date = today)
    """

    def _get_membership(self, group_id, user_id, request_user):
        try:
            group = Group.objects.get(id=group_id)
        except Group.DoesNotExist:
            return None, None
        if not GroupMembership.objects.filter(group=group, user=request_user).exists():
            return None, None
        try:
            membership = GroupMembership.objects.get(
                group=group, user_id=user_id, left_at__isnull=True
            )
        except GroupMembership.DoesNotExist:
            return group, None
        return group, membership

    @extend_schema(request=GroupMembershipSerializer, responses={200: GroupMembershipSerializer})
    def patch(self, request, group_id, user_id):
        group, membership = self._get_membership(group_id, user_id, request.user)
        if not group:
            return error_response(
                message='Group not found.', status_code=status.HTTP_404_NOT_FOUND
            )
        if not membership:
            return error_response(
                message='Active membership not found.',
                status_code=status.HTTP_404_NOT_FOUND,
            )

        left_at = request.data.get('left_at')
        if left_at:
            membership.left_at = left_at
            membership.save()

            log_activity(
                group, request.user, 'updated_member',
                membership.user.id, 'user',
                {'member_name': membership.user.name, 'left_at': str(left_at)},
            )

        return success_response(
            data=GroupMembershipSerializer(membership).data,
            message='Membership updated.',
        )

    def delete(self, request, group_id, user_id):
        group, membership = self._get_membership(group_id, user_id, request.user)
        if not group:
            return error_response(
                message='Group not found.', status_code=status.HTTP_404_NOT_FOUND
            )
        if not membership:
            return error_response(
                message='Active membership not found.',
                status_code=status.HTTP_404_NOT_FOUND,
            )

        membership.left_at = date.today()
        membership.save()

        log_activity(
            group, request.user, 'removed_member',
            membership.user.id, 'user',
            {'member_name': membership.user.name},
        )

        return success_response(message=f'{membership.user.name} removed from group.')


class ActivityLogListView(ListAPIView):
    """GET /groups/{id}/activity/ → Activity feed (paginated)."""
    serializer_class = ActivityLogSerializer

    def get_queryset(self):
        return ActivityLog.objects.filter(
            group_id=self.kwargs['group_id']
        ).select_related('actor')

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        return success_response(data=response.data)
