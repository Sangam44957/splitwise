"""
Shared permission helpers for group-scoped views.
"""
from rest_framework import status
from config.api_response import error_response
from apps.groups.models import GroupMembership


def require_group_membership(request, group_id):
    """
    Returns an error_response if the request.user is not a member of group_id,
    otherwise returns None (meaning access is allowed).
    """
    if not GroupMembership.objects.filter(group_id=group_id, user=request.user).exists():
        return error_response(
            message='Group not found.', status_code=status.HTTP_404_NOT_FOUND
        )
    return None
