from rest_framework.pagination import PageNumberPagination

from core.responses import paginated_response


class StandardResultsSetPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 100

    def get_paginated_response(self, data):
        return paginated_response(
            data=data,
            count=self.page.paginator.count,
            next_link=self.get_next_link(),
            previous_link=self.get_previous_link(),
            page=self.page.number,
            page_size=self.get_page_size(self.request),
        )
