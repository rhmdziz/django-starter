from django.db import models
from django.conf import settings
from core.models import BaseModel


class ImportJob(BaseModel):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("COMPLETED", "Completed"),
        ("FAILED", "Failed"),
    ]

    MODE_CHOICES = [
        ("ALL_OR_NOTHING", "All or Nothing"),
        ("SKIP_AND_REPORT", "Skip and Report"),
    ]

    file = models.FileField(upload_to="imports/excel/", null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING",
    )
    mode = models.CharField(
        max_length=20,
        choices=MODE_CHOICES,
        default="ALL_OR_NOTHING",
    )
    job_type = models.CharField(max_length=50, default="USERS")
    total_rows = models.IntegerField(default=0)
    processed_rows = models.IntegerField(default=0)
    error_summary = models.JSONField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="import_jobs",
    )

    class Meta:
        db_table = "task_import_job"
        ordering = ["-created_at"]

    def __str__(self):
        return f"ImportJob {self.id} - {self.status} ({self.mode})"


class ExportJob(BaseModel):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("COMPLETED", "Completed"),
        ("FAILED", "Failed"),
    ]

    file = models.FileField(upload_to="exports/excel/", null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING",
    )
    job_type = models.CharField(max_length=50, default="USERS")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="export_jobs",
    )
    error_message = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "task_export_job"
        ordering = ["-created_at"]

    def __str__(self):
        return f"ExportJob {self.id} - {self.status}"
