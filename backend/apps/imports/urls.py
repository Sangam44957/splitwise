"""
Import URL routes.
Reference: AI_CONTEXT.md Section 11.3 (Imports endpoints)
"""
from django.urls import path
from . import views

app_name = 'imports'

urlpatterns = [
    path('upload/', views.UploadCSVView.as_view(), name='upload'),
    path('<uuid:job_id>/', views.ImportJobDetailView.as_view(), name='job-detail'),
    path('<uuid:job_id>/anomalies/', views.AnomalyListView.as_view(), name='anomaly-list'),
    path(
        '<uuid:job_id>/anomalies/<uuid:anomaly_id>/',
        views.AnomalyResolveView.as_view(),
        name='anomaly-resolve',
    ),
    path('<uuid:job_id>/execute/', views.ExecuteImportView.as_view(), name='execute'),
    path('<uuid:job_id>/report/', views.ImportReportView.as_view(), name='report'),
    path(
        '<uuid:job_id>/report/download/',
        views.ImportReportDownloadView.as_view(),
        name='report-download',
    ),
]
