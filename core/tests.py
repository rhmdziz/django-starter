from django.contrib.auth import get_user_model
from django.test import TestCase
from django.core.exceptions import (
    ValidationError as DjangoValidationError,
    ObjectDoesNotExist as DjangoObjectDoesNotExist,
    PermissionDenied as DjangoPermissionDenied,
)
from core.exceptions import custom_exception_handler
from core.responses import build_response_payload
from core.viewsets import BaseGenericViewSet, BaseListCreateViewSet, BaseReadOnlyViewSet



class ResponseHelpersTests(TestCase):
    def test_build_response_payload_supports_meta_and_errors(self):
        payload = build_response_payload(
            data=[],
            message="Custom message",
            status_code=200,
            meta={"count": 0},
            errors={"detail": "sample"},
        )

        self.assertEqual(
            payload,
            {
                "status": 200,
                "message": "Custom message",
                "data": [],
                "meta": {"count": 0},
                "errors": {"detail": "sample"},
            },
        )


class CustomExceptionHandlerTests(TestCase):
    def test_handles_django_validation_error(self):
        exc = DjangoValidationError("Validation error message")
        response = custom_exception_handler(exc, {})

        self.assertIsNotNone(response)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["status"], 400)
        self.assertEqual(response.data["message"], "Validation error message")

    def test_handles_django_object_does_not_exist(self):
        exc = DjangoObjectDoesNotExist("Object does not exist message")
        response = custom_exception_handler(exc, {})

        self.assertIsNotNone(response)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["status"], 404)
        self.assertEqual(response.data["message"], "Object does not exist message")

    def test_handles_django_permission_denied(self):
        exc = DjangoPermissionDenied("Permission denied message")
        response = custom_exception_handler(exc, {})

        self.assertIsNotNone(response)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.data["status"], 403)
        self.assertEqual(response.data["message"], "Permission denied message")



class BaseViewSetTests(TestCase):
    def test_read_only_viewset_limits_http_methods(self):
        self.assertEqual(
            BaseReadOnlyViewSet.http_method_names,
            ["get", "head", "options"],
        )

    def test_list_create_viewset_limits_http_methods(self):
        self.assertEqual(
            BaseListCreateViewSet.http_method_names,
            ["get", "post", "head", "options"],
        )

    def test_generic_viewset_allows_full_crud_methods(self):
        self.assertEqual(
            BaseGenericViewSet.http_method_names,
            ["get", "post", "put", "patch", "delete", "head", "options"],
        )


class ApiLinksViewTests(TestCase):
    def setUp(self):
        self.user_model = get_user_model()
        self.admin_user = self.user_model.objects.create_superuser(
            email="admin@example.com",
            password="adminpass123",
        )

    def test_auth_playground_page_exists(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Auth Playground")

    def test_api_root_lists_top_level_api_links(self):
        response = self.client.get("/api/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data,
            {
                "status": 200,
                "message": "Success",
                "data": {
                    "auth": "http://testserver/api/auth/",
                    "users": "http://testserver/api/users/",
                },
            },
        )

    def test_users_endpoint_requires_admin(self):
        # 1. Unauthenticated requests should get 401
        response = self.client.get("/api/users/")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["status"], 401)

        # 2. Authenticated non-admin requests should get 403
        non_admin = self.user_model.objects.create_user(
            email="user@example.com",
            password="userpass123",
        )
        self.client.force_login(non_admin)
        response = self.client.get("/api/users/")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["status"], 403)
        self.assertIsNone(response.json()["data"])

    def test_private_api_routes_require_authentication(self):
        response = self.client.get("/api/users/me/")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["status"], 401)
        self.assertEqual(
            response.json()["message"],
            "Authentication credentials were not provided.",
        )

    def test_public_auth_routes_allow_anonymous(self):
        response = self.client.get("/api/auth/login/")

        self.assertEqual(response.status_code, 405)

    def test_admin_can_list_users(self):
        self.client.force_login(self.admin_user)

        response = self.client.get("/api/users/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], 200)
        self.assertEqual(response.data["meta"]["count"], 1)
        self.assertEqual(response.data["meta"]["page"], 1)
        self.assertEqual(response.data["meta"]["page_size"], 10)
        self.assertEqual(response.data["data"][0]["email"], "admin@example.com")

    def test_admin_can_create_user(self):
        self.client.force_login(self.admin_user)

        response = self.client.post(
            "/api/users/",
            data={
                "email": "member@example.com",
                "password": "memberpass123",
                "is_staff": False,
                "is_active": True,
                "is_superuser": False,
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], 201)
        self.assertEqual(response.data["data"]["email"], "member@example.com")
        self.assertFalse("password" in response.data["data"])
        self.assertTrue(self.user_model.objects.filter(email="member@example.com").exists())

    def test_users_me_endpoint_requires_authentication(self):
        response = self.client.get("/api/users/me/")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["status"], 401)

    def test_auth_endpoint_exists(self):
        response = self.client.get("/api/auth/login/")

        self.assertEqual(response.status_code, 405)

