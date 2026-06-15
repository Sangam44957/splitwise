"""
Import views — upload, status, anomaly review, execute, report.
Reference: AI_CONTEXT.md Section 11.3 (Imports endpoints)
"""
from django.http import JsonResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser
from drf_spectacular.utils import extend_schema

from config.api_response import success_response, error_response
from apps.groups.models import Group
from apps.groups.views import log_activity
from .models import ImportJob, ImportAnomaly
from .serializers import (
    ImportJobSerializer,
    ImportAnomalySerializer,
    ImportAnomalyResolveSerializer,
)
from .pipeline import process_upload, execute_import, generate_report


class UploadCSVView(APIView):
    """POST /imports/upload/ — Upload CSV, start import job."""
    parser_classes = [MultiPartParser]

    def post(self, request):
        csv_file = request.FILES.get('file')
        group_id = request.data.get('group_id')

        if not csv_file:
            return error_response(
                errors={'file': ['CSV file is required.']},
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if not group_id:
            return error_response(
                errors={'group_id': ['Group ID is required.']},
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        try:
            group = Group.objects.get(id=group_id)
        except Group.DoesNotExist:
            return error_response(
                message='Group not found.', status_code=status.HTTP_404_NOT_FOUND
            )

        # Create import job
        import_job = ImportJob.objects.create(
            group=group,
            uploaded_by=request.user,
            file_name=csv_file.name,
        )

        # Process the upload (parse + detect anomalies)
        file_content = csv_file.read()
        try:
            process_upload(import_job, file_content)
        except Exception as e:
            return error_response(
                message=f'Import failed: {str(e)}',
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        log_activity(
            group, request.user, 'imported_csv',
            import_job.id, 'import_job',
            {'file_name': csv_file.name, 'total_rows': import_job.total_rows},
        )

        return success_response(
            data=ImportJobSerializer(import_job).data,
            message='CSV uploaded and processed.',
            status_code=status.HTTP_201_CREATED,
        )


class ImportJobDetailView(APIView):
    """GET /imports/{job_id}/ — Import job status."""

    def get(self, request, job_id):
        try:
            job = ImportJob.objects.get(id=job_id)
        except ImportJob.DoesNotExist:
            return error_response(
                message='Import job not found.', status_code=status.HTTP_404_NOT_FOUND
            )
        return success_response(data=ImportJobSerializer(job).data)


class AnomalyListView(APIView):
    """GET /imports/{job_id}/anomalies/ — List anomalies for this job."""

    def get(self, request, job_id):
        try:
            job = ImportJob.objects.get(id=job_id)
        except ImportJob.DoesNotExist:
            return error_response(
                message='Import job not found.', status_code=status.HTTP_404_NOT_FOUND
            )

        anomalies = job.anomalies.all().select_related('resolved_by')

        # Filter by status if provided
        anomaly_status = request.query_params.get('status')
        if anomaly_status:
            anomalies = anomalies.filter(status=anomaly_status)

        # Filter by severity if provided
        severity = request.query_params.get('severity')
        if severity:
            anomalies = anomalies.filter(severity=severity.upper())

        serializer = ImportAnomalySerializer(anomalies, many=True)
        return success_response(data=serializer.data)


class AnomalyResolveView(APIView):
    """PATCH /imports/{job_id}/anomalies/{aid}/ — Approve/edit/reject anomaly."""

    @extend_schema(request=ImportAnomalyResolveSerializer)
    def patch(self, request, job_id, anomaly_id):
        try:
            anomaly = ImportAnomaly.objects.get(
                id=anomaly_id, import_job_id=job_id
            )
        except ImportAnomaly.DoesNotExist:
            return error_response(
                message='Anomaly not found.', status_code=status.HTTP_404_NOT_FOUND
            )

        serializer = ImportAnomalyResolveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        anomaly.status = data['action']
        anomaly.approved_action = data.get('approved_action', anomaly.suggested_action)
        anomaly.resolution_notes = data.get('resolution_notes', '')
        anomaly.resolved_by = request.user
        anomaly.resolved_at = timezone.now()
        anomaly.save()

        return success_response(
            data=ImportAnomalySerializer(anomaly).data,
            message=f'Anomaly {data["action"]}.',
        )


class ExecuteImportView(APIView):
    """POST /imports/{job_id}/execute/ — Execute approved import."""

    def post(self, request, job_id):
        try:
            job = ImportJob.objects.get(id=job_id)
        except ImportJob.DoesNotExist:
            return error_response(
                message='Import job not found.', status_code=status.HTTP_404_NOT_FOUND
            )

        if job.status != 'needs_review':
            return error_response(
                message=f'Job is in "{job.status}" state, cannot execute.',
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        # Check all anomalies are resolved
        pending = job.anomalies.filter(status='pending').count()
        if pending > 0:
            return error_response(
                message=f'{pending} anomalies still pending review.',
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        try:
            execute_import(job)
        except Exception as e:
            return error_response(
                message=f'Import execution failed: {str(e)}',
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return success_response(
            data=ImportJobSerializer(job).data,
            message='Import completed successfully.',
        )


class ImportReportView(APIView):
    """GET /imports/{job_id}/report/ — Get import report."""

    def get(self, request, job_id):
        try:
            job = ImportJob.objects.get(id=job_id)
        except ImportJob.DoesNotExist:
            return error_response(
                message='Import job not found.', status_code=status.HTTP_404_NOT_FOUND
            )

        if not job.report_data:
            # Generate report on the fly if not yet generated
            report = generate_report(job)
        else:
            report = job.report_data

        return success_response(data=report)


class ImportReportDownloadView(APIView):
    """GET /imports/{job_id}/report/download/ — Download report as JSON file."""

    def get(self, request, job_id):
        try:
            job = ImportJob.objects.get(id=job_id)
        except ImportJob.DoesNotExist:
            return error_response(
                message='Import job not found.', status_code=status.HTTP_404_NOT_FOUND
            )

        if not job.report_data:
            generate_report(job)

        response = JsonResponse(job.report_data)
        response['Content-Disposition'] = (
            f'attachment; filename="import_report_{job_id}.json"'
        )
        return response
