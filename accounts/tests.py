from uuid import UUID

from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.http import HttpResponseRedirect
from django.test import TestCase
from django.test.utils import override_settings

from accounts.serializers import UserSerializer
from accounts.views import append_jwt_cookies, build_social_redirect_url, clear_auth_cookies


class SocialAuthRoutesTests(TestCase):
    def test_append_jwt_cookies_sets_access_and_refresh_token_cookies(self):
        user = get_user_model().objects.create_user(
            email="social@example.com",
            password="secret123",
        )
        request = self.client.get("/").wsgi_request
        request.user = user
        response = HttpResponseRedirect("/")

        response = append_jwt_cookies(request, response)

        self.assertIn("access_token", response.cookies)
        self.assertIn("refresh_token", response.cookies)

    @override_settings(SOCIAL_LOGIN_REDIRECT_URL="/auth/playground")
    def test_build_social_redirect_url_supports_error_code(self):
        self.assertEqual(build_social_redirect_url(), "/auth/playground")
        self.assertEqual(
            build_social_redirect_url(error="google_login_failed"),
            "/auth/playground?error=google_login_failed",
        )

    def test_clear_auth_cookies_removes_legacy_and_jwt_cookies(self):
        response = HttpResponseRedirect("/")
        response = clear_auth_cookies(response)

        self.assertIn("token", response.cookies)
        self.assertIn("access_token", response.cookies)
        self.assertIn("refresh_token", response.cookies)

    def test_custom_logout_clears_auth_related_cookies(self):
        user = get_user_model().objects.create_user(
            email="logout@example.com",
            password="secret123",
        )
        self.client.force_login(user)
        self.client.cookies["token"] = "legacy"
        self.client.cookies["access_token"] = "access"
        self.client.cookies["refresh_token"] = "refresh"

        response = self.client.post("/api/auth/logout/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["message"], "Logged out successfully.")
        self.assertIn("token", response.cookies)
        self.assertIn("access_token", response.cookies)
        self.assertIn("refresh_token", response.cookies)

    def test_password_reset_confirm_redirect_exists(self):
        response = self.client.get("/api/auth/password/reset/confirm/testuid/testtoken/")

        self.assertEqual(response.status_code, 302)

    def test_google_browser_login_redirect_exists(self):
        response = self.client.get("/api/auth/oauth/google/login/")

        self.assertEqual(response.status_code, 302)

    def test_google_login_endpoint_exists(self):
        response = self.client.get("/api/auth/google/")

        self.assertEqual(response.status_code, 405)

    def test_microsoft_browser_login_redirect_exists(self):
        response = self.client.get("/api/auth/oauth/microsoft/login/")

        self.assertEqual(response.status_code, 302)

    def test_microsoft_login_endpoint_exists(self):
        response = self.client.get("/api/auth/microsoft/")

        self.assertEqual(response.status_code, 405)

    def test_google_connect_requires_authentication(self):
        response = self.client.post("/api/auth/google/connect/", data={}, content_type="application/json")

        self.assertEqual(response.status_code, 401)

    def test_google_connect_requires_verified_email(self):
        user = get_user_model().objects.create_user(
            email="unverified@example.com",
            password="secret123",
        )
        self.client.force_login(user)

        response = self.client.post("/api/auth/google/connect/", data={}, content_type="application/json")

        self.assertEqual(response.status_code, 403)

    def test_google_connect_allows_verified_email_to_reach_serializer(self):
        user = get_user_model().objects.create_user(
            email="verified@example.com",
            password="secret123",
        )
        EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)
        self.client.force_login(user)

        response = self.client.post("/api/auth/google/connect/", data={}, content_type="application/json")

        self.assertEqual(response.status_code, 400)


class UserModelTests(TestCase):
    def test_user_uses_uuid_primary_key_and_sequential_id(self):
        user = get_user_model().objects.create_user(
            email="user1@example.com",
            password="secret123",
        )

        self.assertIsInstance(user.id, UUID)
        self.assertEqual(user.sequence_id, 1)

    def test_sequence_id_increments_for_each_new_user(self):
        first_user = get_user_model().objects.create_user(
            email="user1@example.com",
            password="secret123",
        )
        second_user = get_user_model().objects.create_user(
            email="user2@example.com",
            password="secret123",
        )

        self.assertLess(first_user.sequence_id, second_user.sequence_id)

    def test_user_serializer_can_write_identity_fields(self):
        serializer = UserSerializer(
            data={
                "email": "nested@example.com",
                "password": "secret123",
                "full_name": "Nested User",
                "phone_number": "+628123456789",
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        user = serializer.save()

        self.assertEqual(user.full_name, "Nested User")
        self.assertEqual(user.phone_number, "+628123456789")

    def test_user_serializer_restricts_admin_fields_for_non_superusers(self):
        # Without a request context (or with a regular user), admin fields are read-only
        serializer = UserSerializer(
            data={
                "email": "nonadmin@example.com",
                "password": "secret123",
                "is_staff": True,
                "is_active": False,
                "is_superuser": True,
            }
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        user = serializer.save()
        self.assertFalse(user.is_staff)
        self.assertTrue(user.is_active)  # default is True
        self.assertFalse(user.is_superuser)

    def test_user_serializer_allows_admin_fields_for_superusers(self):
        superuser = get_user_model().objects.create_superuser(
            email="superadmin@example.com",
            password="secret123",
        )
        # Mock request context with superuser
        from unittest.mock import Mock
        request = Mock()
        request.user = superuser

        serializer = UserSerializer(
            data={
                "email": "newadmin@example.com",
                "password": "secret123",
                "is_staff": True,
                "is_active": False,
                "is_superuser": True,
            },
            context={"request": request}
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        user = serializer.save()
        self.assertTrue(user.is_staff)
        self.assertFalse(user.is_active)
        self.assertTrue(user.is_superuser)

