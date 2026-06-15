"""
Root URL configuration.
Reference: AI_CONTEXT.md Section 11.1, 11.3
"""
from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)
from apps.expenses.serializers import ExchangeRateSerializer
from apps.expenses.models import ExchangeRate
from rest_framework import generics
from config.api_response import success_response


class ExchangeRateListView(generics.ListAPIView):
    """GET /exchange-rates/ → List all exchange rates."""
    serializer_class = ExchangeRateSerializer
    queryset = ExchangeRate.objects.all()

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        return success_response(data=response.data)


urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),

    # API v1 — Auth
    path('api/v1/auth/', include('apps.users.urls')),

    # API v1 — Groups
    path('api/v1/groups/', include('apps.groups.urls')),

    # API v1 — Expenses (nested under groups)
    path('api/v1/groups/<uuid:group_id>/expenses/', include('apps.expenses.urls')),

    # API v1 — Settlements (nested under groups)
    path('api/v1/groups/<uuid:group_id>/settlements/', include('apps.settlements.urls')),

    # API v1 — Balances (nested under groups)
    path('api/v1/groups/<uuid:group_id>/balances/', include('apps.balances.urls')),


    # API v1 — Imports
    path('api/v1/imports/', include('apps.imports.urls')),

    # API v1 — Exchange rates
    path('api/v1/exchange-rates/', ExchangeRateListView.as_view(), name='exchange-rates'),

    # API Documentation (drf-spectacular)
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]
