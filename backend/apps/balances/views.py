"""
Balance API views — computed on demand, never stored (DEC-01).
Reference: AI_CONTEXT.md Section 11.3 (Balances endpoints)
"""
from rest_framework.views import APIView
from rest_framework import status
from drf_spectacular.utils import extend_schema

from config.api_response import success_response, error_response
from config.permissions import require_group_membership
from . import services


class GroupBalancesView(APIView):
    """GET /groups/{id}/balances/ → All member net balances."""

    def get(self, request, group_id):
        err = require_group_membership(request, group_id)
        if err:
            return err
        balances = services.get_group_balances(group_id)
        # Convert UUID keys to strings and format
        from apps.users.models import User
        user_ids = list(balances.keys())
        users = {u.id: u.name for u in User.objects.filter(id__in=user_ids)}

        result = [
            {
                'user_id': str(uid),
                'user_name': users.get(uid, 'Unknown'),
                'balance': str(bal),
            }
            for uid, bal in balances.items()
        ]
        return success_response(data=result)


class UserBalanceView(APIView):
    """GET /groups/{id}/balances/{user_id}/ → Single user net balance."""

    def get(self, request, group_id, user_id):
        err = require_group_membership(request, group_id)
        if err:
            return err
        balance = services.compute_balance(user_id, group_id)
        return success_response(data={
            'user_id': str(user_id),
            'balance': str(balance),
        })


class ExplainBalanceView(APIView):
    """
    GET /groups/{id}/balances/{user_id}/explain/
    Ledger trace for Rohan's requirement.
    """

    def get(self, request, group_id, user_id):
        err = require_group_membership(request, group_id)
        if err:
            return err
        entries = services.explain_balance(user_id, group_id)
        balance = services.compute_balance(user_id, group_id)
        return success_response(data={
            'user_id': str(user_id),
            'net_balance': str(balance),
            'entries': entries,
        })


class SuggestSettlementsView(APIView):
    """
    GET /groups/{id}/settlements/suggest/
    Minimum settlement suggestions for Aisha's requirement.
    """

    def get(self, request, group_id):
        err = require_group_membership(request, group_id)
        if err:
            return err
        suggestions = services.suggest_settlements(group_id)
        return success_response(data=suggestions)
