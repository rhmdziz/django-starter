from django.contrib.contenttypes.models import ContentType
from audit.models import ActivityLog

class AuditLogMixin:
    """
    Mixin for DRF ViewSets to automatically log CREATE, UPDATE, and DELETE actions.
    Must be used alongside CrudResponseMixin or DRF mixins.
    """
    
    def _get_client_ip(self, request):
        if not request:
            return None
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR')

    def _log_activity(self, action, instance, old_data=None, new_data=None):
        request = getattr(self, 'request', None)
        user = request.user if request and hasattr(request, 'user') and request.user.is_authenticated else None
        
        ip_address = self._get_client_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '') if request else None
            
        changes = {}
        if old_data or new_data:
            changes = {'old': old_data, 'new': new_data}
            
        ActivityLog.objects.create(
            user=user,
            action=action,
            content_type=ContentType.objects.get_for_model(instance) if instance else None,
            object_id=str(instance.pk) if instance else None,
            object_repr=str(instance) if instance else None,
            changes=changes,
            ip_address=ip_address,
            user_agent=user_agent
        )

    def perform_create(self, serializer):
        super().perform_create(serializer)
        # Assuming serializer.data is available after save
        self._log_activity('CREATE', serializer.instance, new_data=serializer.data)

    def perform_update(self, serializer):
        # Capture old data before it's updated
        instance = self.get_object()
        old_data = None
        if hasattr(self, 'get_serializer'):
            old_data = self.get_serializer(instance).data
        
        super().perform_update(serializer)
        
        new_data = serializer.data
        self._log_activity('UPDATE', serializer.instance, old_data=old_data, new_data=new_data)

    def perform_destroy(self, instance):
        old_data = None
        if hasattr(self, 'get_serializer'):
            old_data = self.get_serializer(instance).data
            
        super().perform_destroy(instance)
        self._log_activity('DELETE', instance, old_data=old_data)
