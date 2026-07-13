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
        db_table = "data_io_import_job"
        ordering = ["-created_at"]

    def __str__(self):
        return f"ImportJob {self.id} - {self.status} ({self.mode})"
