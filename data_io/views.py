import io
import logging
from django.db import transaction, IntegrityError
from django.http import HttpResponse
from django.contrib.auth import get_user_model
from django.conf import settings
from rest_framework import status, permissions, serializers
from rest_framework.parsers import MultiPartParser, FormParser
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes

from core.viewsets import BaseAPIView
from data_io.imports import BaseExcelImportProcessor
from task.models import ImportJob, ExportJob
from data_io.serializers import ExcelUploadSerializer, UserImportRowSerializer
from task.serializers import ImportJobSerializer, ExportJobSerializer
from task.tasks import import_excel_task, export_users_excel_task
import os

import openpyxl
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font, PatternFill, Alignment

User = get_user_model()
logger = logging.getLogger("data_io")



class ExcelImportUserView(BaseAPIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="import_users_excel",
        request=ExcelUploadSerializer,
        responses={
            200: ImportJobSerializer,
            400: OpenApiTypes.OBJECT,
        },
        description="Import users from an uploaded Excel file. Supports ALL_OR_NOTHING and SKIP_AND_REPORT modes."
    )
    def post(self, request):
        logger.info("User %s triggered Excel import of users.", request.user.email)
        serializer = ExcelUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        excel_file = serializer.validated_data["file"]
        mode = serializer.validated_data["mode"]

        # Define the header mapping configuration
        header_mapping = {
            "email": {"required": True, "aliases": ["email", "mail"], "display_name": "Email"},
            "full_name": {"required": True, "aliases": ["full name", "fullname", "name"], "display_name": "Full Name"},
            "phone_number": {"required": False, "aliases": ["phone number", "phone", "phone_number"], "display_name": "Phone Number"},
            "password": {"required": True, "aliases": ["password", "pass"], "display_name": "Password"},
        }

        # Check limit synchronously before task queuing to fail immediately for large files
        max_rows = getattr(settings, "EXCEL_IMPORT_MAX_ROWS", 200)
        try:
            excel_file.seek(0)
            wb = openpyxl.load_workbook(io.BytesIO(excel_file.read()), read_only=True)
            sheet = wb.active
            rows = list(sheet.iter_rows(values_only=True))
            total_rows = len(rows) - 1 if rows else 0
            excel_file.seek(0)  # reset pointer
            
            if max_rows and total_rows > max_rows:
                raise serializers.ValidationError({
                    "file": [f"Jumlah baris data ({total_rows}) melebihi batas maksimum ({max_rows}) untuk import synchronous."]
                })
        except Exception as e:
            if isinstance(e, serializers.ValidationError):
                raise e

        # Create tracking entry in ImportJob
        import_job = ImportJob.objects.create(
            file=excel_file,
            status="PENDING",
            mode=mode,
            created_by=request.user
        )

        # Trigger Celery task
        import_excel_task.delay(import_job.id)

        # Refresh from database (if eager/synchronous execution happened)
        import_job.refresh_from_db()

        if import_job.status == "FAILED" and mode == "ALL_OR_NOTHING":
            row_errors = import_job.error_summary.get("row_errors", []) if import_job.error_summary else []
            return self.respond_error(
                message="Proses import gagal karena ada data tidak valid.",
                status_code=status.HTTP_400_BAD_REQUEST,
                errors={"row_errors": row_errors} if row_errors else import_job.error_summary
            )

        if import_job.status == "COMPLETED":
            row_errors = import_job.error_summary.get("row_errors", []) if import_job.error_summary else []
            return self.respond_ok(
                data=ImportJobSerializer(import_job).data,
                message=f"Proses import selesai. Berhasil: {import_job.processed_rows}, Gagal/Skip: {len(row_errors)}."
            )

        # Asynchronous response (PENDING / RUNNING)
        return self.respond_accepted(
            data=ImportJobSerializer(import_job).data,
            message="Proses import telah dijadwalkan secara asinkron."
        )



class ExcelExportUserView(BaseAPIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="export_users_excel",
        responses={
            202: ExportJobSerializer,
            200: OpenApiTypes.BINARY,
        },
        description="Export all users to an Excel file asynchronously. Returns 202 Accepted with job status. If task runs eagerly, returns binary excel directly."
    )
    def get(self, request):
        logger.info("User %s triggered Excel export of users.", request.user.email)
        
        # Create ExportJob in PENDING status
        export_job = ExportJob.objects.create(
            status="PENDING",
            created_by=request.user
        )
        
        # Trigger Celery task
        export_users_excel_task.delay(export_job.id)
        
        # Refresh from DB to check if eager/synchronous execution happened
        export_job.refresh_from_db()
        
        if export_job.status == "COMPLETED":
            # Eager execution (like in tests) - return the binary file directly
            try:
                export_job.file.open("rb")
                file_content = export_job.file.read()
                export_job.file.close()
                
                response = HttpResponse(
                    file_content,
                    content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
                filename = os.path.basename(export_job.file.name)
                response["Content-Disposition"] = f"attachment; filename={filename}"
                return response
            except Exception as e:
                logger.exception("Failed to read generated excel file for export job %s", export_job.id)
                return self.respond_error(
                    message=f"Gagal membaca hasil export: {str(e)}",
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        
        elif export_job.status == "FAILED":
            return self.respond_error(
                message=f"Proses export gagal: {export_job.error_message}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
            
        # Asynchronous response (PENDING / RUNNING)
        return self.respond_accepted(
            data=ExportJobSerializer(export_job).data,
            message="Proses export telah dijadwalkan secara asinkron."
        )


class ExcelImportTemplateUserView(BaseAPIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="import_template_users_excel",
        responses={
            200: OpenApiTypes.BINARY,
        },
        description="Download Excel template for importing users."
    )
    def get(self, request):
        wb = openpyxl.Workbook()
        sheet = wb.active
        sheet.title = "Template Import Users"

        # Headers
        headers = ["Email", "Full Name", "Phone Number", "Password"]
        sheet.append(headers)

        # Style Headers
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")

        for col_idx in range(1, len(headers) + 1):
            cell = sheet.cell(row=1, column=col_idx)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment

        # Example Data Row
        sheet.append([
            "budi.susanto@example.com",
            "Budi Susanto",
            "081234567890",
            "passwordBudi123"
        ])

        # Example Data styling (italic/gray to indicate it's an example)
        example_font = Font(name="Calibri", size=11, italic=True, color="595959")
        for col_idx in range(1, len(headers) + 1):
            cell = sheet.cell(row=2, column=col_idx)
            cell.font = example_font

        # Auto-fit columns
        for col in sheet.columns:
            max_len = 0
            for cell in col:
                val = str(cell.value or "")
                if len(val) > max_len:
                    max_len = len(val)
            col_letter = get_column_letter(col[0].column)
            sheet.column_dimensions[col_letter].width = max(max_len + 3, 15)

        # Generate Response
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = "attachment; filename=users_import_template.xlsx"
        wb.save(response)
        return response


