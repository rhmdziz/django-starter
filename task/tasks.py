import logging
import io
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from celery import shared_task
from django.core.files.base import ContentFile
from django.contrib.auth import get_user_model

logger = logging.getLogger(__name__)


@shared_task
def import_excel_task(import_job_id):
    from task.models import ImportJob
    from data_io.serializers import UserImportRowSerializer
    from data_io.imports import BaseExcelImportProcessor
    
    try:
        import_job = ImportJob.objects.get(id=import_job_id)
    except ImportJob.DoesNotExist:
        logger.error("ImportJob with id %s not found", import_job_id)
        return
        
    import_job.status = "PENDING"
    import_job.save()
    
    header_mapping = {
        "email": {"required": True, "aliases": ["email", "mail"], "display_name": "Email"},
        "full_name": {"required": True, "aliases": ["full name", "fullname", "name"], "display_name": "Full Name"},
        "phone_number": {"required": False, "aliases": ["phone number", "phone", "phone_number"], "display_name": "Phone Number"},
        "password": {"required": True, "aliases": ["password", "pass"], "display_name": "Password"},
    }
    
    try:
        # We need to open the file from storage
        excel_file = import_job.file
        excel_file.open("rb")
        
        # In async mode, we bypass max_rows by passing None
        processor = BaseExcelImportProcessor(
            excel_file=excel_file,
            mode=import_job.mode,
            row_serializer_class=UserImportRowSerializer,
            header_mapping=header_mapping,
            max_rows=None
        )
        
        total_rows, processed_rows, row_errors = processor.process()
        excel_file.close()
        
        if processed_rows == 0 and total_rows > 0:
            status_job = "FAILED"
        else:
            status_job = "COMPLETED"
            
        import_job.status = status_job
        import_job.total_rows = total_rows
        import_job.processed_rows = processed_rows
        import_job.error_summary = {"row_errors": row_errors} if row_errors else None
        import_job.save()
        
        logger.info("Import job %s completed. Processed: %d/%d, errors: %d", import_job_id, processed_rows, total_rows, len(row_errors))
        
    except Exception as e:
        logger.exception("Failed to process Excel import job %s", import_job_id)
        import_job.status = "FAILED"
        import_job.error_summary = {"detail": str(e)}
        import_job.save()


@shared_task
def export_users_excel_task(export_job_id):
    from task.models import ExportJob
    
    User = get_user_model()
    
    try:
        export_job = ExportJob.objects.get(id=export_job_id)
    except ExportJob.DoesNotExist:
        logger.error("ExportJob with id %s not found", export_job_id)
        return
        
    try:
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

        # Save to buffer
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        
        # Save file to FileField
        file_name = f"users_export_{export_job.id}.xlsx"
        export_job.file.save(file_name, ContentFile(buffer.read()), save=False)
        export_job.status = "COMPLETED"
        export_job.save()
        
        logger.info("Export job %s completed successfully", export_job_id)
    except Exception as e:
        logger.exception("Failed to process Excel export job %s", export_job_id)
        export_job.status = "FAILED"
        export_job.error_message = str(e)
        export_job.save()

@shared_task
def cleanup_old_jobs_task(days=7):
    """
    Menjalankan management command cleanup_old_jobs secara otomatis melalui Celery Beat.
    """
    from django.core.management import call_command
    
    logger.info("Starting old jobs cleanup for jobs older than %d days...", days)
    try:
        call_command('cleanup_old_jobs', days=days)
        logger.info("Old jobs cleanup completed successfully.")
    except Exception as e:
        logger.exception("Failed to run old jobs cleanup: %s", e)

@shared_task
def cleanup_audit_logs_task(days=90):
    """
    Menjalankan management command cleanup_audit_logs secara otomatis melalui Celery Beat.
    """
    from django.core.management import call_command
    
    logger.info("Starting audit logs cleanup for logs older than %d days...", days)
    try:
        call_command('cleanup_audit_logs', days=days)
        logger.info("Audit logs cleanup completed successfully.")
    except Exception as e:
        logger.exception("Failed to run audit logs cleanup: %s", e)
