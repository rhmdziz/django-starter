from rest_framework import status
from rest_framework.views import exception_handler


def _extract_message(data, status_code):
    if isinstance(data, dict):
        detail = data.get("detail")
        if isinstance(detail, str):
            return detail
        non_field_errors = data.get("non_field_errors")
        if isinstance(non_field_errors, list) and non_field_errors:
            return str(non_field_errors[0])
        return "Validation error" if status_code == status.HTTP_400_BAD_REQUEST else "Request failed"
    if isinstance(data, list) and data:
        return str(data[0])
    if isinstance(data, str):
        return data
    return "Request failed"


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is None:
        return None

    message = _extract_message(response.data, response.status_code)
    response.data = {
        "status": response.status_code,
        "message": message,
        "data": None,
        "errors": response.data,
    }
    return response
