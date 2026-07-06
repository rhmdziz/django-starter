from rest_framework import status
from rest_framework.response import Response


DEFAULT_SUCCESS_MESSAGES = {
    status.HTTP_200_OK: "Success",
    status.HTTP_201_CREATED: "Created",
    status.HTTP_202_ACCEPTED: "Accepted",
    status.HTTP_204_NO_CONTENT: "Success",
}


def get_success_message(status_code, message=None):
    if message:
        return message
    return DEFAULT_SUCCESS_MESSAGES.get(status_code, "Success")


def build_response_payload(data=None, message=None, status_code=status.HTTP_200_OK, meta=None, errors=None):
    payload = {
        "status": status_code,
        "message": get_success_message(status_code, message),
        "data": data,
    }
    if meta is not None:
        payload["meta"] = meta
    if errors is not None:
        payload["errors"] = errors
    return payload


def success_response(data=None, message=None, status_code=status.HTTP_200_OK, meta=None):
    payload = build_response_payload(
        data=data,
        message=message,
        status_code=status_code,
        meta=meta,
    )
    return Response(payload, status=status_code)


def paginated_response(data, *, count, next_link, previous_link, page, page_size, message=None):
    return success_response(
        data=data,
        message=message,
        meta={
            "count": count,
            "next": next_link,
            "previous": previous_link,
            "page": page,
            "page_size": page_size,
        },
    )


def error_response(message, *, status_code, errors=None, data=None):
    payload = build_response_payload(
        data=data,
        message=message,
        status_code=status_code,
        errors=errors,
    )
    return Response(payload, status=status_code)


def no_content_response(message="Success"):
    return success_response(data=None, message=message, status_code=status.HTTP_204_NO_CONTENT)


def api_response(data=None, message=None, status_code=status.HTTP_200_OK, meta=None):
    return success_response(
        data=data,
        message=message,
        status_code=status_code,
        meta=meta,
    )
