import os
from celery import Celery

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('config')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
# - namespace='CELERY' means all celery-related configuration keys
#   should have a `CELERY_` prefix.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

from celery.schedules import crontab

app.conf.beat_schedule = {
    "cleanup-old-export-import-jobs-daily": {
        "task": "task.tasks.cleanup_old_jobs_task",
        "schedule": crontab(hour=0, minute=00, day_of_week="sunday"),  # Runs every sunday at 00:00
        "args": (7,),  # Delete jobs older than 7 days
    },
    "cleanup-audit-logs-daily": {
        "task": "task.tasks.cleanup_audit_logs_task",
        "schedule": crontab(hour=0, minute=00, day_of_week='sunday'),  # Runs every sunday at 00:00
        "args": (30,),  # Delete audit logs older than 30 days
    },
}
