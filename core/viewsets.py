from rest_framework import mixins, status, viewsets
from rest_framework.views import APIView

from core.mixins import ApiResponseMixin
from audit.mixins import AuditLogMixin


class BaseAPIView(ApiResponseMixin, APIView):
    pass


class BaseModelViewSet(ApiResponseMixin, viewsets.GenericViewSet):
    pass


class CrudResponseMixin:
    create_success_message = "Created"
    update_success_message = "Updated successfully"
    destroy_success_message = "Deleted successfully"
    destroy_status_code = status.HTTP_200_OK

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)

        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return self.respond_ok(data=serializer.data)

    def retrieve(self, request, *args, **kwargs):
        serializer = self.get_serializer(self.get_object())
        return self.respond_ok(data=serializer.data)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return self.respond_created(
            data=serializer.data,
            message=self.get_create_success_message(serializer),
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return self.respond_ok(
            data=serializer.data,
            message=self.get_update_success_message(serializer, partial=partial),
        )

    def partial_update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.perform_destroy(instance)
        return self.respond(
            data=None,
            message=self.get_destroy_success_message(instance),
            status_code=self.get_destroy_status_code(),
        )

    def get_create_success_message(self, serializer):
        return self.create_success_message

    def get_update_success_message(self, serializer, *, partial):
        return self.update_success_message

    def get_destroy_success_message(self, instance):
        return self.destroy_success_message

    def get_destroy_status_code(self):
        return self.destroy_status_code


class BaseReadOnlyViewSet(
    CrudResponseMixin,
    BaseModelViewSet,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
):
    http_method_names = ["get", "head", "options"]


class BaseListCreateViewSet(
    CrudResponseMixin,
    BaseModelViewSet,
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
):
    http_method_names = ["get", "post", "head", "options"]


class BaseGenericViewSet(
    AuditLogMixin,
    CrudResponseMixin,
    BaseModelViewSet,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    mixins.ListModelMixin,
):
    http_method_names = ["get", "post", "put", "patch", "delete", "head", "options"]

