"""
Import serializers.
Reference: AI_CONTEXT.md Section 11.3 (Imports endpoints)
"""
from rest_framework import serializers
from apps.users.serializers import UserSerializer
from .models import ImportJob, ImportAnomaly


class ImportAnomalySerializer(serializers.ModelSerializer):
    """Anomaly with resolution fields."""
    resolved_by = UserSerializer(read_only=True)

    class Meta:
        model = ImportAnomaly
        fields = [
            'id', 'row_number', 'severity', 'anomaly_type',
            'raw_row', 'suggested_action', 'approved_action',
            'resolution_notes', 'resolved_by', 'resolved_at',
            'status', 'details', 'created_at',
        ]
        read_only_fields = [
            'id', 'row_number', 'severity', 'anomaly_type',
            'raw_row', 'suggested_action', 'details', 'created_at',
        ]


class ImportAnomalyResolveSerializer(serializers.Serializer):
    """Resolve an anomaly — approve, reject, or edit."""
    action = serializers.ChoiceField(
        choices=['approved', 'rejected', 'edited'],
        help_text='Resolution status',
    )
    approved_action = serializers.CharField(
        required=False, allow_blank=True,
        help_text='The action to take (e.g. keep_first, convert_to_settlement)',
    )
    resolution_notes = serializers.CharField(
        required=False, allow_blank=True, default='',
    )


class ImportJobSerializer(serializers.ModelSerializer):
    """Import job with anomaly count summary."""
    uploaded_by = UserSerializer(read_only=True)
    anomaly_summary = serializers.SerializerMethodField()

    class Meta:
        model = ImportJob
        fields = [
            'id', 'group', 'uploaded_by', 'file_name', 'status',
            'total_rows', 'imported_count', 'anomaly_count',
            'rejected_count', 'started_at', 'completed_at',
            'anomaly_summary', 'created_at',
        ]
        read_only_fields = fields

    def get_anomaly_summary(self, obj):
        anomalies = obj.anomalies.all()
        return {
            'total': anomalies.count(),
            'pending': anomalies.filter(status='pending').count(),
            'approved': anomalies.filter(status='approved').count(),
            'rejected': anomalies.filter(status='rejected').count(),
            'by_severity': {
                'HIGH': anomalies.filter(severity='HIGH').count(),
                'MEDIUM': anomalies.filter(severity='MEDIUM').count(),
                'LOW': anomalies.filter(severity='LOW').count(),
            },
        }
