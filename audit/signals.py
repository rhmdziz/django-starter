import json
import threading
from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver
from django.contrib.contenttypes.models import ContentType
from django.contrib.admin.models import LogEntry
from django.contrib.sessions.models import Session
from audit.models import ActivityLog
from core.middleware import get_current_request, get_current_user

# Models to ignore to prevent infinite loops or noise
IGNORE_MODELS = [ActivityLog, LogEntry, Session, ContentType]

# Store old state temporarily per thread
_thread_locals_audit = threading.local()

def get_client_ip(request):
    if not request:
        return None
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')

def serialize_instance(instance):
    """Serialize model instance to dictionary securely"""
    data = {}
    for field in instance._meta.fields:
        # Get the actual database value to avoid complex objects (like related instances)
        value = getattr(instance, field.attname)
        data[field.name] = value
        
    from django.core.serializers.json import DjangoJSONEncoder
    try:
        # Convert to serializable format and back to dict
        return json.loads(json.dumps(data, cls=DjangoJSONEncoder))
    except Exception:
        return {}

@receiver(pre_save)
def capture_old_state(sender, instance, **kwargs):
    if sender in IGNORE_MODELS:
        return
        
    # Exclude specific apps or models if needed
    if sender._meta.app_label in ['sessions', 'contenttypes', 'admin', 'migrations']:
        return
        
    if getattr(instance, '_audit_disable', False):
        return

    if instance.pk:
        try:
            # Fetch the old instance from database
            old_instance = sender.objects.get(pk=instance.pk)
            old_data = serialize_instance(old_instance)
            
            if not hasattr(_thread_locals_audit, 'old_states'):
                _thread_locals_audit.old_states = {}
            _thread_locals_audit.old_states[id(instance)] = old_data
        except sender.DoesNotExist:
            pass
        except Exception:
            pass

@receiver(post_save)
def log_post_save(sender, instance, created, **kwargs):
    if sender in IGNORE_MODELS:
        return
        
    if sender._meta.app_label in ['sessions', 'contenttypes', 'admin', 'migrations']:
        return
        
    if getattr(instance, '_audit_disable', False):
        return

    request = get_current_request()
    user = get_current_user()
    
    if user and not user.is_authenticated:
        user = None

    action = 'CREATE' if created else 'UPDATE'
    new_data = serialize_instance(instance)
    
    old_data = None
    if not created and hasattr(_thread_locals_audit, 'old_states'):
        old_data = _thread_locals_audit.old_states.pop(id(instance), None)
        
    changes = {'new': new_data}
    if old_data:
        changes['old'] = old_data
        
    try:
        content_type = ContentType.objects.get_for_model(instance)
    except Exception:
        content_type = None

    try:
        ActivityLog.objects.create(
            user=user,
            action=action,
            content_type=content_type,
            object_id=str(instance.pk),
            object_repr=str(instance),
            changes=changes,
            ip_address=get_client_ip(request) if request else None,
            user_agent=request.META.get('HTTP_USER_AGENT', '') if request else None
        )
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Failed to create ActivityLog: {str(e)}")

@receiver(post_delete)
def log_post_delete(sender, instance, **kwargs):
    if sender in IGNORE_MODELS:
        return
        
    if sender._meta.app_label in ['sessions', 'contenttypes', 'admin', 'migrations']:
        return
        
    if getattr(instance, '_audit_disable', False):
        return

    request = get_current_request()
    user = get_current_user()
    if user and not user.is_authenticated:
        user = None

    old_data = serialize_instance(instance)
    changes = {'old': old_data}
    
    try:
        content_type = ContentType.objects.get_for_model(instance)
    except Exception:
        content_type = None
        
    try:
        ActivityLog.objects.create(
            user=user,
            action='DELETE',
            content_type=content_type,
            object_id=str(instance.pk),
            object_repr=str(instance),
            changes=changes,
            ip_address=get_client_ip(request) if request else None,
            user_agent=request.META.get('HTTP_USER_AGENT', '') if request else None
        )
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Failed to create ActivityLog on delete: {str(e)}")
