from rest_framework import permissions, status
from drf_spectacular.utils import extend_schema
from core.viewsets import BaseAPIView
from task.models import ImportJob, ExportJob
from task.serializers import ImportJobSerializer, ExportJobSerializer


class ImportJobStatusView(BaseAPIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="get_import_job_status",
        responses={200: ImportJobSerializer},
        description="Get status and results of an Excel import job."
    )
    def get(self, request, pk):
        try:
            job = ImportJob.objects.get(pk=pk, created_by=request.user)
        except ImportJob.DoesNotExist:
            return self.respond_error("Import job tidak ditemukan", status_code=status.HTTP_404_NOT_FOUND)
            
        return self.respond_ok(data=ImportJobSerializer(job).data)


class ExportJobStatusView(BaseAPIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="get_export_job_status",
        responses={200: ExportJobSerializer},
        description="Get status and download link of an Excel export job."
    )
    def get(self, request, pk):
        try:
            job = ExportJob.objects.get(pk=pk, created_by=request.user)
        except ExportJob.DoesNotExist:
            return self.respond_error("Export job tidak ditemukan", status_code=status.HTTP_404_NOT_FOUND)
            
        return self.respond_ok(data=ExportJobSerializer(job).data)
