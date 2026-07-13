import io
import logging
import openpyxl
from django.db import transaction, IntegrityError
from rest_framework import serializers

logger = logging.getLogger("core.imports")


class BaseExcelImportProcessor:
    """
    Base processor to handle parsing and importing data from Excel files dynamically.
    Independent of any specific database model.
    """

    def __init__(self, excel_file, mode, row_serializer_class, header_mapping, max_rows=200):
        """
        Args:
            excel_file: The uploaded file object (e.g., request.FILES['file']).
            mode: 'ALL_OR_NOTHING' or 'SKIP_AND_REPORT'.
            row_serializer_class: DRF serializer class to validate/save each row.
            header_mapping: Dict mapping of field names to validation rules and aliases.
                Example format:
                {
                    'email': {'required': True, 'aliases': ['email', 'mail'], 'display_name': 'Email'},
                    'full_name': {'required': True, 'aliases': ['full name', 'name'], 'display_name': 'Full Name'},
                }
            max_rows: Maximum allowed rows for synchronous processing.
        """
        self.excel_file = excel_file
        self.mode = mode
        self.row_serializer_class = row_serializer_class
        self.header_mapping = header_mapping
        self.max_rows = max_rows

    def process(self):
        """
        Processes the Excel import and returns a tuple: (total_rows, processed_rows, row_errors).
        """
        filename = getattr(self.excel_file, "name", "unknown_file")
        logger.info(
            "Starting Excel Import: Mode=%s, File=%s, Serializer=%s, MaxRows=%s",
            self.mode,
            filename,
            self.row_serializer_class.__name__,
            self.max_rows,
        )

        # 1. Read the Excel workbook
        file_content = self.excel_file.read()
        self.excel_file.seek(0)  # Reset pointer so the file can be saved to the database field correctly
        try:
            wb = openpyxl.load_workbook(io.BytesIO(file_content), read_only=True, data_only=True)
            sheet = wb.active
        except Exception as e:
            logger.error("Failed to read Excel workbook for file %s: %s", filename, str(e), exc_info=True)
            raise serializers.ValidationError({
                "file": [f"Gagal membaca file Excel. Pastikan file tidak rusak: {str(e)}"]
            })

        # 2. Get headers from first row
        rows_generator = sheet.iter_rows(values_only=True)
        try:
            headers = next(rows_generator)
        except StopIteration:
            logger.warning("Empty Excel file uploaded: %s", filename)
            raise serializers.ValidationError({"file": ["File Excel kosong."]})

        if not headers:
            logger.warning("No column headers found in Excel file: %s", filename)
            raise serializers.ValidationError({"file": ["Header kolom Excel tidak ditemukan."]})

        # 3. Match headers using aliases
        clean_headers = [
            str(h).replace("_", " ").replace("-", " ").strip().lower() if h is not None else ""
            for h in headers
        ]

        indices = {}
        missing_required = []

        for field_name, rules in self.header_mapping.items():
            required = rules.get("required", False)
            aliases = [a.lower().strip() for a in rules.get("aliases", [])]
            
            found_idx = -1
            for idx, h in enumerate(clean_headers):
                if h in aliases:
                    found_idx = idx
                    break
            
            if found_idx == -1 and required:
                display_name = rules.get("display_name", field_name.replace("_", " ").title())
                missing_required.append(display_name)
            else:
                indices[field_name] = found_idx

        if missing_required:
            logger.warning("Missing required headers %s in Excel file %s", missing_required, filename)
            raise serializers.ValidationError({
                "file": [f"Kolom wajib berikut tidak ditemukan di Excel: {', '.join(missing_required)}"]
            })

        # 4. Parse data rows
        raw_rows = list(rows_generator)
        total_rows = len(raw_rows)

        if self.max_rows and total_rows > self.max_rows:
            logger.warning("Excel file %s row count (%d) exceeds max allowed (%d)", filename, total_rows, self.max_rows)
            raise serializers.ValidationError({
                "file": [f"Jumlah baris data ({total_rows}) melebihi batas maksimum ({self.max_rows}) untuk import synchronous."]
            })

        row_errors = []
        processed_rows = 0

        # Calculate dynamic pad length to prevent IndexError
        max_idx = max(indices.values()) if indices.values() else 0

        if self.mode == "ALL_OR_NOTHING":
            try:
                with transaction.atomic():
                    for row_idx, row in enumerate(raw_rows, start=2):
                        row_data = list(row) + [None] * (max_idx + 1 - len(row))
                        
                        # Skip completely empty rows
                        if not any(row_data):
                            continue

                        data_dict = {}
                        for field_name, col_idx in indices.items():
                            data_dict[field_name] = row_data[col_idx] if col_idx != -1 else None

                        row_serializer = self.row_serializer_class(data=data_dict)
                        if not row_serializer.is_valid():
                            row_errors.append({
                                "row": row_idx,
                                "errors": row_serializer.errors
                            })
                        else:
                            row_serializer.save()
                            processed_rows += 1

                    if row_errors:
                        raise IntegrityError("Ada data tidak valid")

                logger.info(
                    "Excel Import (ALL_OR_NOTHING) Completed: File=%s, Total=%d, Processed=%d",
                    filename,
                    total_rows,
                    processed_rows,
                )
                return total_rows, processed_rows, []

            except Exception as e:
                logger.warning(
                    "Excel Import (ALL_OR_NOTHING) Failed & Rolled Back: File=%s, Errors=%s",
                    filename,
                    str(row_errors),
                )
                # Return list with errors compiled
                if not row_errors:
                    row_errors.append({
                        "row": "system",
                        "errors": {"system": [str(e)]}
                    })
                return total_rows, 0, row_errors

        elif self.mode == "SKIP_AND_REPORT":
            for row_idx, row in enumerate(raw_rows, start=2):
                row_data = list(row) + [None] * (max_idx + 1 - len(row))
                
                if not any(row_data):
                    continue

                data_dict = {}
                for field_name, col_idx in indices.items():
                    data_dict[field_name] = row_data[col_idx] if col_idx != -1 else None

                try:
                    with transaction.atomic():
                        row_serializer = self.row_serializer_class(data=data_dict)
                        if not row_serializer.is_valid():
                            row_errors.append({
                                "row": row_idx,
                                "errors": row_serializer.errors
                            })
                        else:
                            row_serializer.save()
                            processed_rows += 1
                except Exception as e:
                    logger.warning("Exception during SKIP_AND_REPORT at row %d: %s", row_idx, str(e))
                    row_errors.append({
                        "row": row_idx,
                        "errors": {"system": [str(e)]}
                    })

            logger.info(
                "Excel Import (SKIP_AND_REPORT) Completed: File=%s, Total=%d, Processed=%d, Errors=%d",
                filename,
                total_rows,
                processed_rows,
                len(row_errors),
            )
            return total_rows, processed_rows, row_errors

