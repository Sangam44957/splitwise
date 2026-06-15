"""
Expense views — CRUD for expenses under a group.
Split calculation logic deferred to Phase 3 (services.py).
Reference: AI_CONTEXT.md Section 11.3 (Expenses endpoints)
"""
from rest_framework import status
from rest_framework.views import APIView
from django.db import transaction
from drf_spectacular.utils import extend_schema

from config.api_response import success_response, error_response
from config.permissions import require_group_membership
from apps.users.models import User
from apps.groups.models import Group, GroupMembership
from apps.groups.views import log_activity
from .models import Expense, ExpenseParticipant
from .serializers import ExpenseSerializer, ExpenseCreateSerializer
from .services import calculate_splits
from apps.balances.services import invalidate_group_balances


class ExpenseListCreateView(APIView):
    """
    GET  /groups/{id}/expenses/      → List expenses (paginated, filterable)
    POST /groups/{id}/expenses/      → Create expense
    """

    @extend_schema(responses={200: ExpenseSerializer(many=True)})
    def get(self, request, group_id):
        err = require_group_membership(request, group_id)
        if err:
            return err
        expenses = Expense.objects.filter(
            group_id=group_id, is_deleted=False
        ).select_related('paid_by', 'created_by').prefetch_related('participants__user')
        serializer = ExpenseSerializer(expenses, many=True)
        return success_response(data=serializer.data)

    @extend_schema(request=ExpenseCreateSerializer, responses={201: ExpenseSerializer})
    def post(self, request, group_id):
        try:
            group = Group.objects.get(id=group_id)
        except Group.DoesNotExist:
            return error_response(
                message='Group not found.', status_code=status.HTTP_404_NOT_FOUND
            )

        serializer = ExpenseCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # Validate payer exists
        try:
            payer = User.objects.get(id=data['paid_by_id'])
        except User.DoesNotExist:
            return error_response(
                errors={'paid_by_id': ['User not found.']},
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        participants_data = data.get('participants_data', [])
        split_type = data['split_type']
        expense_date = data['expense_date']
        total_amount = data['total_amount']

        # Determine participants and calculate splits BEFORE creating the expense
        participant_ids = []
        split_details = {}

        if not participants_data and split_type == 'equal':
            # Auto-populate active members if no participants provided
            active_memberships = GroupMembership.objects.filter(
                group=group,
                joined_at__lte=expense_date
            ).exclude(left_at__lt=expense_date).select_related('user')
            participant_ids = [m.user.id for m in active_memberships]
            if not participant_ids:
                return error_response(
                    message='No active members in the group on this date.',
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
        else:
            for p in participants_data:
                try:
                    uid = p['user_id']
                    # Verify user exists
                    User.objects.get(id=uid)
                    participant_ids.append(uid)
                    if split_type != 'equal' and 'share_value' in p:
                        split_details[uid] = p['share_value']
                except (User.DoesNotExist, KeyError):
                    return error_response(
                        errors={'participants_data': [f'Invalid participant data for user {p.get("user_id")}']},
                        status_code=status.HTTP_400_BAD_REQUEST,
                    )
            if not participant_ids:
                 return error_response(
                    errors={'participants_data': ['Participants are required.']},
                    status_code=status.HTTP_400_BAD_REQUEST,
                )

        try:
            splits = calculate_splits(
                total_amount=total_amount,
                split_type=split_type,
                participant_ids=participant_ids,
                split_data=split_details if split_type != 'equal' else None,
                payer_id=payer.id
            )
        except ValueError as e:
            return error_response(
                message=str(e),
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            # Create expense
            expense = Expense.objects.create(
                group=group,
                description=data['description'],
                paid_by=payer,
                total_amount=total_amount,
                original_amount=data.get('original_amount'),
                original_currency=data.get('original_currency', 'INR'),
                exchange_rate=data.get('exchange_rate'),
                split_type=split_type,
                expense_date=expense_date,
                notes=data.get('notes', ''),
                created_by=request.user,
            )

            # Create participants using secure backend calculation
            participants_to_create = []
            for user_id, calc_amount in splits:
                share_val = split_details.get(user_id) if split_type != 'equal' else None
                participants_to_create.append(
                    ExpenseParticipant(
                        expense=expense,
                        user_id=user_id,
                        share_value=share_val,
                        calculated_amount=calc_amount,
                    )
                )
            ExpenseParticipant.objects.bulk_create(participants_to_create)

            log_activity(
                group, request.user, 'added_expense',
                expense.id, 'expense',
                {'description': expense.description, 'amount': str(expense.total_amount)},
            )
            
            invalidate_group_balances(group.id)

        return success_response(
            data=ExpenseSerializer(expense).data,
            message='Expense created.',
            status_code=status.HTTP_201_CREATED,
        )


class ExpenseDetailView(APIView):
    """
    GET    /groups/{id}/expenses/{eid}/     → Expense detail with participants
    PATCH  /groups/{id}/expenses/{eid}/     → Update expense
    DELETE /groups/{id}/expenses/{eid}/     → Soft delete expense
    """

    def _get_expense(self, group_id, expense_id):
        try:
            return Expense.objects.select_related(
                'paid_by', 'created_by'
            ).prefetch_related(
                'participants__user'
            ).get(id=expense_id, group_id=group_id, is_deleted=False)
        except Expense.DoesNotExist:
            return None

    @extend_schema(responses={200: ExpenseSerializer})
    def get(self, request, group_id, expense_id):
        expense = self._get_expense(group_id, expense_id)
        if not expense:
            return error_response(
                message='Expense not found.', status_code=status.HTTP_404_NOT_FOUND
            )
        return success_response(data=ExpenseSerializer(expense).data)

    @extend_schema(request=ExpenseCreateSerializer, responses={200: ExpenseSerializer})
    def patch(self, request, group_id, expense_id):
        expense = self._get_expense(group_id, expense_id)
        if not expense:
            return error_response(
                message='Expense not found.', status_code=status.HTTP_404_NOT_FOUND
            )

        if request.user != expense.created_by and request.user != expense.paid_by:
            return error_response(
                message='You do not have permission to modify this expense.', status_code=status.HTTP_403_FORBIDDEN
            )

        serializer = ExpenseCreateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        with transaction.atomic():
            needs_recalculation = False
            if 'total_amount' in data and data['total_amount'] != expense.total_amount:
                needs_recalculation = True
            if 'split_type' in data and data['split_type'] != expense.split_type:
                needs_recalculation = True
            if 'participants_data' in data:
                needs_recalculation = True
            if 'paid_by_id' in data:
                if str(data['paid_by_id']) != str(expense.paid_by_id):
                    try:
                        expense.paid_by = User.objects.get(id=data['paid_by_id'])
                        needs_recalculation = True
                    except User.DoesNotExist:
                        return error_response(
                            errors={'paid_by_id': ['User not found.']},
                            status_code=status.HTTP_400_BAD_REQUEST,
                        )

            # Update core fields
            updatable = [
                'description', 'total_amount', 'original_amount',
                'original_currency', 'exchange_rate', 'split_type',
                'expense_date', 'notes',
            ]
            for field in updatable:
                if field in data:
                    setattr(expense, field, data[field])

            if needs_recalculation:
                # We need to recalculate splits
                participant_ids = []
                split_details = {}
                participants_data = data.get('participants_data')
                
                if participants_data is None:
                    # If not explicitly provided in PATCH, retrieve existing from DB
                    for p in expense.participants.all():
                        participant_ids.append(p.user_id)
                        if expense.split_type != 'equal' and p.share_value is not None:
                            split_details[p.user_id] = p.share_value
                elif not participants_data and expense.split_type == 'equal':
                    # Auto-populate active members if empty participants given for equal
                    active_memberships = GroupMembership.objects.filter(
                        group=expense.group,
                        joined_at__lte=expense.expense_date
                    ).exclude(left_at__lt=expense.expense_date).select_related('user')
                    participant_ids = [m.user.id for m in active_memberships]
                else:
                    for p in participants_data:
                        try:
                            uid = p['user_id']
                            participant_ids.append(uid)
                            if expense.split_type != 'equal' and 'share_value' in p:
                                split_details[uid] = p['share_value']
                        except KeyError:
                            pass

                if not participant_ids:
                    return error_response(
                        errors={'participants_data': ['Participants are required for recalculation.']},
                        status_code=status.HTTP_400_BAD_REQUEST,
                    )

                try:
                    splits = calculate_splits(
                        total_amount=expense.total_amount,
                        split_type=expense.split_type,
                        participant_ids=participant_ids,
                        split_data=split_details if expense.split_type != 'equal' else None,
                        payer_id=expense.paid_by_id
                    )
                except ValueError as e:
                    return error_response(
                        message=str(e),
                        status_code=status.HTTP_400_BAD_REQUEST,
                    )

                # Delete old participants and bulk create new ones
                expense.participants.all().delete()
                participants_to_create = []
                for user_id, calc_amount in splits:
                    share_val = split_details.get(user_id) if expense.split_type != 'equal' else None
                    participants_to_create.append(
                        ExpenseParticipant(
                            expense=expense,
                            user_id=user_id,
                            share_value=share_val,
                            calculated_amount=calc_amount,
                        )
                    )
                ExpenseParticipant.objects.bulk_create(participants_to_create)

            expense.save()

            log_activity(
                expense.group, request.user, 'updated_expense',
                expense.id, 'expense',
                {'description': expense.description},
            )
            
            invalidate_group_balances(expense.group_id)

        # Refresh from db to get new participants
        expense = self._get_expense(group_id, expense_id)
        return success_response(
            data=ExpenseSerializer(expense).data, message='Expense updated.'
        )

    def delete(self, request, group_id, expense_id):
        expense = self._get_expense(group_id, expense_id)
        if not expense:
            return error_response(
                message='Expense not found.', status_code=status.HTTP_404_NOT_FOUND
            )

        if request.user != expense.created_by and request.user != expense.paid_by:
            return error_response(
                message='You do not have permission to delete this expense.', status_code=status.HTTP_403_FORBIDDEN
            )

        expense.is_deleted = True
        expense.save()

        log_activity(
            expense.group, request.user, 'deleted_expense',
            expense.id, 'expense',
            {'description': expense.description},
        )
        
        invalidate_group_balances(expense.group_id)

        return success_response(message='Expense deleted.')
