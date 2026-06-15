"""
Settlement views — CRUD for settlements under a group.
Reference: AI_CONTEXT.md Section 11.3 (Settlements endpoints)
"""
from rest_framework import status
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from config.api_response import success_response, error_response
from config.permissions import require_group_membership
from apps.users.models import User
from apps.groups.models import Group
from apps.groups.views import log_activity
from .models import Settlement
from .serializers import SettlementSerializer, SettlementCreateSerializer
from apps.balances.services import invalidate_group_balances


class SettlementListCreateView(APIView):
    """
    GET  /groups/{id}/settlements/      → List settlements
    POST /groups/{id}/settlements/      → Record settlement
    """

    @extend_schema(responses={200: SettlementSerializer(many=True)})
    def get(self, request, group_id):
        err = require_group_membership(request, group_id)
        if err:
            return err
        settlements = Settlement.objects.filter(
            group_id=group_id, is_deleted=False
        ).select_related('paid_by', 'paid_to', 'created_by')
        serializer = SettlementSerializer(settlements, many=True)
        return success_response(data=serializer.data)

    @extend_schema(request=SettlementCreateSerializer, responses={201: SettlementSerializer})
    def post(self, request, group_id):
        try:
            group = Group.objects.get(id=group_id)
        except Group.DoesNotExist:
            return error_response(
                message='Group not found.', status_code=status.HTTP_404_NOT_FOUND
            )

        serializer = SettlementCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            paid_by = User.objects.get(id=data['paid_by_id'])
            paid_to = User.objects.get(id=data['paid_to_id'])
        except User.DoesNotExist:
            return error_response(
                errors={'user': ['One or more users not found.']},
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        settlement = Settlement.objects.create(
            group=group,
            paid_by=paid_by,
            paid_to=paid_to,
            amount=data['amount'],
            settled_at=data['settled_at'],
            notes=data.get('notes', ''),
            created_by=request.user,
        )

        log_activity(
            group, request.user, 'settled_debt',
            settlement.id, 'settlement',
            {
                'from': paid_by.name,
                'to': paid_to.name,
                'amount': str(settlement.amount),
            },
        )
        
        invalidate_group_balances(group.id)

        return success_response(
            data=SettlementSerializer(settlement).data,
            message='Settlement recorded.',
            status_code=status.HTTP_201_CREATED,
        )


class SettlementDetailView(APIView):
    """
    GET    /groups/{id}/settlements/{sid}/    → Settlement detail
    DELETE /groups/{id}/settlements/{sid}/    → Soft delete settlement
    """

    def _get_settlement(self, group_id, settlement_id):
        try:
            return Settlement.objects.select_related(
                'paid_by', 'paid_to', 'created_by'
            ).get(id=settlement_id, group_id=group_id, is_deleted=False)
        except Settlement.DoesNotExist:
            return None

    @extend_schema(responses={200: SettlementSerializer})
    def get(self, request, group_id, settlement_id):
        settlement = self._get_settlement(group_id, settlement_id)
        if not settlement:
            return error_response(
                message='Settlement not found.',
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return success_response(data=SettlementSerializer(settlement).data)

    def delete(self, request, group_id, settlement_id):
        settlement = self._get_settlement(group_id, settlement_id)
        if not settlement:
            return error_response(
                message='Settlement not found.',
                status_code=status.HTTP_404_NOT_FOUND,
            )

        settlement.is_deleted = True
        settlement.save()

        log_activity(
            settlement.group, request.user, 'deleted_settlement',
            settlement.id, 'settlement',
        )

        invalidate_group_balances(settlement.group_id)

        return success_response(message='Settlement deleted.')
