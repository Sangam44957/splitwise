"""
Balance URL routes.
Reference: AI_CONTEXT.md Section 11.3 (Balances endpoints)
"""
from django.urls import path
from . import views

app_name = 'balances'

urlpatterns = [
    path('', views.GroupBalancesView.as_view(), name='group-balances'),
    path('<uuid:user_id>/', views.UserBalanceView.as_view(), name='user-balance'),
    path('<uuid:user_id>/explain/', views.ExplainBalanceView.as_view(), name='explain-balance'),
]
