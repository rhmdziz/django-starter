from django.http import JsonResponse

from dj_rest_auth.jwt_auth import JWTCookieAuthentication
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed

from core.responses import build_response_payload


class ApiAuthMiddleware:
    public_prefixes = (
        "/api/auth/",
        "/api/schema/",
        "/api/docs/",
    )
    public_paths = {
        "/",
        "/api/",
    }

    def __init__(self, get_response):
        self.get_response = get_response
        self.jwt_authentication = JWTCookieAuthentication()

    def __call__(self, request):
        if self._should_skip_auth(request.path):
            return self.get_response(request)

        if request.path.startswith("/api/") and not self._is_authenticated(request):
            return self._build_unauthorized_response()

        return self.get_response(request)

    def _should_skip_auth(self, path):
        if path in self.public_paths:
            return True
        return path.startswith(self.public_prefixes)

    def _is_authenticated(self, request):
        user = getattr(request, "user", None)
        if user and user.is_authenticated:
            return True

        try:
            auth_result = self.jwt_authentication.authenticate(request)
        except AuthenticationFailed:
            return False

        if auth_result is None:
            return False

        user, auth = auth_result
        request.user = user
        request.auth = auth
        if hasattr(request, "_cached_user"):
            request._cached_user = user
        return True

    def _build_unauthorized_response(self):
        payload = build_response_payload(
            data=None,
            message="Authentication credentials were not provided.",
            status_code=status.HTTP_403_FORBIDDEN,
            errors={"detail": "Authentication credentials were not provided."},
        )
        return JsonResponse(payload, status=status.HTTP_403_FORBIDDEN)
