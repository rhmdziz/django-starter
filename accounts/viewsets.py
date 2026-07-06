from django.contrib.auth import get_user_model
from rest_framework import permissions
from rest_framework.decorators import action
from drf_spectacular.utils import extend_schema, extend_schema_view

from accounts.serializers import UserSerializer
from core.schemas import envelope_serializer
from core.viewsets import BaseGenericViewSet


@extend_schema_view(
    list=extend_schema(
        responses={
            200: envelope_serializer(
                "UserListEnvelope",
                data_field=UserSerializer(many=True),
                include_meta=True,
            )
        }
    ),
    retrieve=extend_schema(
        responses={200: envelope_serializer("UserDetailEnvelope", data_field=UserSerializer())}
    ),
    create=extend_schema(
        responses={201: envelope_serializer("UserCreateEnvelope", data_field=UserSerializer())}
    ),
    update=extend_schema(
        responses={200: envelope_serializer("UserUpdateEnvelope", data_field=UserSerializer())}
    ),
    partial_update=extend_schema(
        responses={200: envelope_serializer("UserPartialUpdateEnvelope", data_field=UserSerializer())}
    ),
    destroy=extend_schema(
        responses={200: envelope_serializer("UserDeleteEnvelope")}
    ),
)
class UserViewSet(BaseGenericViewSet):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAdminUser]
    create_success_message = "User created successfully"
    update_success_message = "User updated successfully"
    destroy_success_message = "User deleted successfully"

    def get_queryset(self):
        return get_user_model().objects.all().order_by("sequence_id")

    @action(
        detail=False,
        methods=["get"],
        permission_classes=[permissions.IsAuthenticated],
        url_path="me",
    )
    @extend_schema(
        responses={200: envelope_serializer("UserMeEnvelope", data_field=UserSerializer())}
    )
    def me(self, request):
        serializer = self.get_serializer(request.user)
        return self.respond_ok(data=serializer.data)
