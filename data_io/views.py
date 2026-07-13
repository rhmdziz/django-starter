import io
import logging
from django.db import transaction, IntegrityError
from django.http import HttpResponse
from django.contrib.auth import get_user_model
from django.conf import settings
from rest_framework import status, permissions
from rest_framework.parsers import MultiPartParser, FormParser
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes

from core.viewsets import BaseAPIView
from data_io.imports import BaseExcelImportProcessor
from data_io.models import ImportJob
from data_io.serializers import ExcelUploadSerializer, UserImportRowSerializer, ImportJobSerializer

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

        # Process the excel file using core processor
        max_rows = getattr(settings, "EXCEL_IMPORT_MAX_ROWS", 200)
        processor = BaseExcelImportProcessor(
            excel_file=excel_file,
            mode=mode,
            row_serializer_class=UserImportRowSerializer,
            header_mapping=header_mapping,
            max_rows=max_rows
        )

        total_rows, processed_rows, row_errors = processor.process()

        # Determine job status
        if processed_rows == 0 and total_rows > 0:
            status_job = "FAILED"
        else:
            status_job = "COMPLETED"

        # Create tracking entry in ImportJob
        import_job = ImportJob.objects.create(
            file=excel_file,
            status=status_job,
            mode=mode,
            total_rows=total_rows,
            processed_rows=processed_rows,
            error_summary={"row_errors": row_errors} if row_errors else None,
            created_by=request.user
        )

        if status_job == "FAILED" and mode == "ALL_OR_NOTHING":
            return self.respond_error(
                message="Proses import gagal karena ada data tidak valid.",
                status_code=status.HTTP_400_BAD_REQUEST,
                errors={"row_errors": row_errors}
            )

        return self.respond_ok(
            data=ImportJobSerializer(import_job).data,
            message=f"Proses import selesai. Berhasil: {processed_rows}, Gagal/Skip: {len(row_errors)}."
        )



class ExcelExportUserView(BaseAPIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="export_users_excel",
        responses={
            200: OpenApiTypes.BINARY,
        },
        description="Export all users to an Excel file with fields: Email, Full Name, Phone Number."
    )
    def get(self, request):
        logger.info("User %s triggered Excel export of users.", request.user.email)
        users = User.objects.all().order_by("created_at")

        # Create Excel
        wb = openpyxl.Workbook()
        sheet = wb.active
        sheet.title = "Daftar Users"

        # Headers
        headers = ["Email", "Full Name", "Phone Number"]
        sheet.append(headers)

        # Style Headers
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")

        for col_idx in range(1, len(headers) + 1):
            cell = sheet.cell(row=1, column=col_idx)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment

        # Write Data
        for user in users:
            sheet.append([
                user.email,
                user.full_name or "",
                user.phone_number or ""
            ])

        # Auto-fit columns
        for col in sheet.columns:
            max_len = 0
            for cell in col:
                val = str(cell.value or "")
                if len(val) > max_len:
                    max_len = len(val)
            col_letter = get_column_letter(col[0].column)
            sheet.column_dimensions[col_letter].width = max(max_len + 3, 12)

        # Generate Response
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = "attachment; filename=users_export.xlsx"
        
        # Save directly to HTTP response
        wb.save(response)
        return response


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

