from rest_framework import serializers
from task.models import ImportJob, ExportJob

class ImportJobSerializer(serializers.ModelSerializer):
    created_by_email = serializers.ReadOnlyField(source="created_by.email")

    class Meta:
        model = ImportJob
        fields = [
            "id",
            "sequence_id",
            "file",
            "job_type",
            "status",
            "mode",
            "total_rows",
            "processed_rows",
            "error_summary",
            "created_at",
            "updated_at",
            "created_by_email",
        ]
        read_only_fields = fields


class ExportJobSerializer(serializers.ModelSerializer):
    created_by_email = serializers.ReadOnlyField(source="created_by.email")

    class Meta:
        model = ExportJob
        fields = [
            "id",
            "sequence_id",
            "file",
            "job_type",
            "status",
            "error_message",
            "created_at",
            "updated_at",
            "created_by_email",
        ]
        read_only_fields = fields
