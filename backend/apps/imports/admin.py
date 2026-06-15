from django.contrib import admin
from django.db import models as db_models
from .models import ImportJob, ImportAnomaly


class ImportAnomalyInline(admin.TabularInline):
    model = ImportAnomaly
    extra = 0
    readonly_fields = ('created_at',)


@admin.register(ImportJob)
class ImportJobAdmin(admin.ModelAdmin):
    list_display = (
        'file_name', 'group', 'status', 'total_rows',
        'imported_count', 'anomaly_count', 'rejected_count', 'created_at',
    )
    list_filter = ('status', 'group')
    inlines = [ImportAnomalyInline]


@admin.register(ImportAnomaly)
class ImportAnomalyAdmin(admin.ModelAdmin):
    list_display = (
        'row_number', 'anomaly_type', 'severity', 'status',
        'suggested_action', 'approved_action', 'import_job',
    )
    list_filter = ('severity', 'status', 'anomaly_type')
    actions = ['bulk_approve_low']

    @admin.action(description='Approve all selected LOW severity anomalies')
    def bulk_approve_low(self, request, queryset):
        updated = queryset.filter(severity='LOW').update(
            status='approved',
            approved_action=db_models.F('suggested_action'),
        )
        self.message_user(request, f'{updated} LOW severity anomalies approved.')
