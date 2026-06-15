from django.contrib import admin
from .models import ExchangeRate, Expense, ExpenseParticipant


class ExpenseParticipantInline(admin.TabularInline):
    model = ExpenseParticipant
    extra = 0
    readonly_fields = ('created_at',)


@admin.register(ExchangeRate)
class ExchangeRateAdmin(admin.ModelAdmin):
    list_display = ('from_currency', 'to_currency', 'rate', 'effective_date', 'source')
    list_filter = ('from_currency', 'to_currency')


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = (
        'description', 'total_amount', 'paid_by', 'group',
        'split_type', 'expense_date', 'is_deleted',
    )
    list_filter = ('split_type', 'group', 'is_deleted', 'original_currency')
    search_fields = ('description',)
    inlines = [ExpenseParticipantInline]
