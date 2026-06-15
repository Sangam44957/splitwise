from django.contrib import admin
from .models import Group, GroupMembership, ActivityLog


class GroupMembershipInline(admin.TabularInline):
    model = GroupMembership
    extra = 0
    readonly_fields = ('created_at',)


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'currency', 'created_by', 'created_at')
    search_fields = ('name',)
    inlines = [GroupMembershipInline]


@admin.register(GroupMembership)
class GroupMembershipAdmin(admin.ModelAdmin):
    list_display = ('user', 'group', 'joined_at', 'left_at')
    list_filter = ('group', 'left_at')
    search_fields = ('user__name', 'group__name')


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('actor', 'action', 'group', 'target_type', 'created_at')
    list_filter = ('action', 'group')
    readonly_fields = ('created_at',)
