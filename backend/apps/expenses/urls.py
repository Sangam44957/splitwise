"""
Expense URL routes.
Reference: AI_CONTEXT.md Section 11.3 (Expenses endpoints)
"""
from django.urls import path
from . import views

app_name = 'expenses'

urlpatterns = [
    path('', views.ExpenseListCreateView.as_view(), name='list-create'),
    path('<uuid:expense_id>/', views.ExpenseDetailView.as_view(), name='detail'),
]
