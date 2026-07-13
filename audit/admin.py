from django.contrib import admin
from audit.models import ActivityLog

@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'content_type', 'object_repr', 'created_at', 'ip_address')
    list_filter = ('action', 'created_at', 'content_type')
    search_fields = ('user__username', 'user__email', 'object_repr', 'ip_address')
    readonly_fields = ('user', 'action', 'content_type', 'object_id', 'object_repr', 'changes', 'ip_address', 'user_agent', 'created_at', 'updated_at')
    
    def has_add_permission(self, request):
        return False
        
    def has_change_permission(self, request, obj=None):
        return False
        
    def has_delete_permission(self, request, obj=None):
        return False
