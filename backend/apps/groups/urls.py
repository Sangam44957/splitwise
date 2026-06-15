"""
Group URL routes.
Reference: AI_CONTEXT.md Section 11.3 (Groups endpoints)
"""
from django.urls import path
from . import views

app_name = 'groups'

urlpatterns = [
    path('', views.GroupListCreateView.as_view(), name='list-create'),
    path('<uuid:group_id>/', views.GroupDetailView.as_view(), name='detail'),
    path('<uuid:group_id>/members/', views.GroupMemberListView.as_view(), name='members'),
    path(
        '<uuid:group_id>/members/<uuid:user_id>/',
        views.GroupMemberDetailView.as_view(),
        name='member-detail',
    ),
    path(
        '<uuid:group_id>/activity/',
        views.ActivityLogListView.as_view(),
        name='activity',
    ),
]
