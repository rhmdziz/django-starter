from rest_framework import status

from core.responses import error_response, no_content_response, paginated_response, success_response


class ApiResponseMixin:
    def respond(self, data=None, message=None, status_code=status.HTTP_200_OK, meta=None):
        return success_response(
            data=data,
            message=message,
            status_code=status_code,
            meta=meta,
        )

    def respond_ok(self, data=None, message=None, meta=None):
        return self.respond(data=data, message=message, meta=meta)

    def respond_created(self, data=None, message="Created", meta=None):
        return self.respond(
            data=data,
            message=message,
            status_code=status.HTTP_201_CREATED,
            meta=meta,
        )

    def respond_accepted(self, data=None, message="Accepted", meta=None):
        return self.respond(
            data=data,
            message=message,
            status_code=status.HTTP_202_ACCEPTED,
            meta=meta,
        )

    def respond_no_content(self, message="Success"):
        return no_content_response(message=message)

    def respond_error(self, message, *, status_code, errors=None, data=None):
        return error_response(
            message=message,
            status_code=status_code,
            errors=errors,
            data=data,
        )

    def respond_paginated(self, data, *, count, next_link, previous_link, page, page_size, message=None):
        return paginated_response(
            data=data,
            count=count,
            next_link=next_link,
            previous_link=previous_link,
            page=page,
            page_size=page_size,
            message=message,
        )
