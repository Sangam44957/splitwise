"""
Settlement URL routes.
Reference: AI_CONTEXT.md Section 11.3 (Settlements endpoints)
"""
from django.urls import path
from . import views
from apps.balances.views import SuggestSettlementsView

app_name = 'settlements'

urlpatterns = [
    path('', views.SettlementListCreateView.as_view(), name='list-create'),
    path('suggest/', SuggestSettlementsView.as_view(), name='suggest'),
    path('<uuid:settlement_id>/', views.SettlementDetailView.as_view(), name='detail'),
]
