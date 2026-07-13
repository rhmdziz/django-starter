from rest_framework import serializers, permissions

from drf_spectacular.utils import extend_schema

from core.schemas import envelope_serializer
from core.viewsets import BaseAPIView


@extend_schema(
    responses={
        200: envelope_serializer(
            "ApiRootEnvelope",
            data_field=serializers.DictField(
                child=serializers.URLField(),
            ),
        )
    }
)
class ApiRootView(BaseAPIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return self.respond_ok(
            data={
                "auth": request.build_absolute_uri("/api/auth/"),
                "users": request.build_absolute_uri(f"{request.path}users/"),
            }
        )

