import logging
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.exceptions import ObjectDoesNotExist as DjangoObjectDoesNotExist
from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from rest_framework import exceptions, status
from rest_framework.views import exception_handler

logger = logging.getLogger("core.exceptions")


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
    if isinstance(exc, DjangoValidationError):
        if hasattr(exc, "message_dict"):
            exc = exceptions.ValidationError(detail=exc.message_dict)
        elif hasattr(exc, "messages"):
            exc = exceptions.ValidationError(detail=exc.messages)
        else:
            exc = exceptions.ValidationError(detail=str(exc))
    elif isinstance(exc, DjangoObjectDoesNotExist):
        exc = exceptions.NotFound(detail=str(exc))
    elif isinstance(exc, DjangoPermissionDenied):
        exc = exceptions.PermissionDenied(detail=str(exc))

    response = exception_handler(exc, context)

    if response is None:
        # Log unhandled exceptions (will result in 500 Internal Server Error)
        logger.error(
            "Unhandled Exception: %s | Context: %s",
            str(exc),
            context,
            exc_info=True,
        )
        return None

    # Log API warnings (4xx) and errors (5xx)
    if response.status_code >= 500:
        logger.error(
            "Server Error (%s): %s | Context: %s",
            response.status_code,
            str(exc),
            context,
            exc_info=True,
        )
    elif response.status_code >= 400:
        logger.warning(
            "API Warning (%s): %s | Context: %s",
            response.status_code,
            str(exc),
            context,
        )

    message = _extract_message(response.data, response.status_code)
    response.data = {
        "status": response.status_code,
        "message": message,
        "data": None,
        "errors": response.data,
    }
    return response


