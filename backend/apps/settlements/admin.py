from django.contrib import admin
from .models import Settlement


@admin.register(Settlement)
class SettlementAdmin(admin.ModelAdmin):
    list_display = ('paid_by', 'paid_to', 'amount', 'group', 'settled_at', 'is_deleted')
    list_filter = ('group', 'is_deleted')
    search_fields = ('paid_by__name', 'paid_to__name')
