# Agent Guidelines & Rules for Django Starter Project

This document provides style guidelines, behavioral constraints, and coding conventions for AI agents working on the **django-starter** workspace. All modifications, new features, and bug fixes must adhere to the patterns documented below.

---

## 1. Project Architecture & Directory Layout

- **`config/`**: Main Django settings, URL configurations, WSGI/ASGI entry points.
- **`core/`**: Shared components, base classes, utilities, responses, exception handling, and Excel imports.
- **`accounts/`**: User authentication, custom user model (`User` inheriting from `AbstractUser`), token/JWT settings, and related configurations.
- **`data_io/`**: App handling file exports, uploads, and Excel processing logic.
- **`task/`**: Background task tracking (ImportJob/ExportJob models), Celery background/beat tasks, and status polling endpoints.
- **`audit/`**: Audit logging, activity tracking, and automated log cleanup.
- **`templates/`**: HTML/text email templates for allauth and django-starter.

---

## 2. Coding Conventions

### A. Models
- Subclass all models from `core.models.BaseModel` rather than `models.Model` unless it is a third-party extension or a simple pivot table.
- `BaseModel` handles:
  - UUID primary key (`id`).
  - Auto-incrementing, database-locked `sequence_id` for predictable indexing.
  - Timestamp fields: `created_at` and `updated_at`.
- Avoid direct database transactions for sequence generation; use the built-in `BaseModel.next_sequence_id()`.

### B. REST API & Response Serialization
- Always use **Django REST Framework (DRF)**.
- **Views**: Inherit from classes defined in [core/viewsets.py](file:///Users/selunaa/Projects/App%20Auth/core/viewsets.py):
  - `BaseAPIView`
  - `BaseModelViewSet`
  - `BaseGenericViewSet` (for standard CRUD actions)
  - `BaseReadOnlyViewSet` (for read-only operations)
- **Response Format**: Do not construct raw `Response` objects manually. Use the methods provided by `ApiResponseMixin`:
  - Success responses: `self.respond_ok(data=...)` or `self.respond_created(data=...)`
  - No content: `self.respond_no_content()`
  - Errors: `self.respond_error(message, status_code=..., errors=...)`
- Paginated responses must be handled via `core.pagination.StandardResultsSetPagination`.

### C. Exception Handling
- API exceptions are caught globally by `core.exceptions.custom_exception_handler`.
- Do not catch exceptions manually to return standard API error dictionaries. Raise appropriate Django core exceptions or DRF exceptions:
  - Raise `django.core.exceptions.ValidationError` or `rest_framework.exceptions.ValidationError` for validation issues.
  - Raise `django.core.exceptions.ObjectDoesNotExist` or `rest_framework.exceptions.NotFound` for missing resources.
  - The custom handler will map them cleanly to standard API payloads:
    ```json
    {
      "status": 400,
      "message": "Error details...",
      "data": null,
      "errors": { ... }
    }
    ```

### D. Settings & Environment Variables
- Do not access `os.environ` or `os.getenv` directly inside code files.
- Use helpers from [core/utils.py](file:///Users/selunaa/Projects/App%20Auth/core/utils.py):
  - `get_env(key, default, required)`
  - `get_env_bool(key, default)`
  - `get_env_list(key, default)`
- All external services/configs should be represented in the `.env` file and documented in `.env.example`.

### E. Excel File Imports & Exports
- For importing structured data from spreadsheet uploads:
  - Implement a row serializer using DRF `serializers.Serializer`.
  - Process imports through the generic `data_io.imports.BaseExcelImportProcessor`.
  - Ensure the logic respects both import modes:
    - `ALL_OR_NOTHING`: Rollback entire transaction if any validation/import fails.
    - `SKIP_AND_REPORT`: Skip invalid rows and report validation failures per row.

### F. Logging
- Always configure module-specific loggers.
- Format: `logger = logging.getLogger(__name__)`.
- Log database errors, warning events, file upload starts, and important transactional triggers.

---

## 3. Workflow & Verification Rules

- **Testing**:
  - Always write unit tests in `tests.py` of the respective app.
  - Run all tests before completing work using:
    ```bash
    python manage.py test
    ```
- **Linter & Formatting**:
  - Adhere to PEP 8 standards.
  - Use `pyright` or configured linters to ensure imports and type hints are valid.
