"""
ImportJob and ImportAnomaly models.
Reference: AI_CONTEXT.md Section 5.2 (import_jobs, import_anomalies tables)
                        Section 10 (CSV Import Pipeline)
"""
import uuid
from django.conf import settings
from django.db import models


class ImportJob(models.Model):
    """Tracks CSV import jobs through their lifecycle."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('needs_review', 'Needs Review'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    group = models.ForeignKey(
        'groups.Group',
        on_delete=models.CASCADE,
        related_name='import_jobs',
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='import_jobs',
    )
    file_name = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    total_rows = models.IntegerField(default=0)
    imported_count = models.IntegerField(default=0)
    anomaly_count = models.IntegerField(default=0)
    rejected_count = models.IntegerField(default=0)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    report_data = models.JSONField(default=dict, blank=True)
    raw_rows = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'import_jobs'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.file_name} ({self.status})'


class ImportAnomaly(models.Model):
    """An anomaly detected during CSV import — requires user review."""
    SEVERITY_CHOICES = [
        ('HIGH', 'High'),
        ('MEDIUM', 'Medium'),
        ('LOW', 'Low'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('edited', 'Edited'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    import_job = models.ForeignKey(
        ImportJob,
        on_delete=models.CASCADE,
        related_name='anomalies',
    )
    row_number = models.IntegerField(null=True, blank=True)
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES)
    anomaly_type = models.CharField(max_length=50)
    raw_row = models.JSONField(default=dict, blank=True)
    suggested_action = models.CharField(max_length=50, blank=True, default='')
    approved_action = models.CharField(max_length=50, blank=True, default='')
    resolution_notes = models.TextField(blank=True, default='')
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_anomalies',
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'import_anomalies'
        ordering = ['row_number']

    def __str__(self):
        return f'Row {self.row_number}: {self.anomaly_type} ({self.severity})'
