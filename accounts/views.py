import logging

from django.conf import settings
from django.contrib.auth import logout as django_logout
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseRedirect
from requests import RequestException

from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.helpers import complete_social_login
from allauth.socialaccount.providers.base import ProviderException
from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.microsoft.views import MicrosoftGraphOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Client
from allauth.socialaccount.providers.oauth2.views import OAuth2CallbackView, OAuth2LoginView
from dj_rest_auth.jwt_auth import set_jwt_cookies
from dj_rest_auth.registration.views import SocialConnectView, SocialLoginView
from dj_rest_auth.utils import jwt_encode
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from core.permissions import HasVerifiedEmail

logger = logging.getLogger(__name__)


def clear_auth_cookies(response):
    cookie_names = {
        "token",
        settings.SESSION_COOKIE_NAME,
        settings.REST_AUTH["JWT_AUTH_COOKIE"],
        settings.REST_AUTH["JWT_AUTH_REFRESH_COOKIE"],
    }

    for cookie_name in cookie_names:
        response.delete_cookie(cookie_name, path="/")

    return response


def append_jwt_cookies(request, response, login=None):
    user = getattr(login, "user", None)
    if user is None and getattr(request, "user", None) and request.user.is_authenticated:
        user = request.user

    if user is not None:
        access_token, refresh_token = jwt_encode(user)
        set_jwt_cookies(response, access_token, refresh_token)
        response.delete_cookie("token", path="/")

    return response


def build_social_redirect_url(error=None):
    redirect_url = settings.SOCIAL_LOGIN_REDIRECT_URL
    if not error:
        return redirect_url

    separator = "&" if "?" in redirect_url else "?"
    return f"{redirect_url}{separator}error={error}"


def redirect_social_auth_error(error_code):
    response = HttpResponseRedirect(build_social_redirect_url(error=error_code))
    return clear_auth_cookies(response)


class GoogleLoginView(SocialLoginView):
    adapter_class = GoogleOAuth2Adapter
    callback_url = settings.GOOGLE_OAUTH_CALLBACK_URL
    client_class = OAuth2Client


class GoogleConnectView(SocialConnectView):
    adapter_class = GoogleOAuth2Adapter
    callback_url = settings.GOOGLE_OAUTH_CALLBACK_URL
    client_class = OAuth2Client
    permission_classes = (IsAuthenticated, HasVerifiedEmail)


class MicrosoftLoginView(SocialLoginView):
    adapter_class = MicrosoftGraphOAuth2Adapter
    callback_url = settings.MICROSOFT_OAUTH_CALLBACK_URL
    client_class = OAuth2Client


class MicrosoftConnectView(SocialConnectView):
    adapter_class = MicrosoftGraphOAuth2Adapter
    callback_url = settings.MICROSOFT_OAUTH_CALLBACK_URL
    client_class = OAuth2Client
    permission_classes = (IsAuthenticated, HasVerifiedEmail)


class SocialOAuth2LoginStartView(GenericAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    oauth_login = None
    error_code = "social_login_failed"

    def get(self, request):
        try:
            response = type(self).oauth_login(request)
            return clear_auth_cookies(response)
        except ImmediateHttpResponse as exc:
            return clear_auth_cookies(exc.response)
        except Exception:
            logger.exception("Social OAuth start failed")
            return redirect_social_auth_error(self.error_code)


class GoogleOAuth2LoginStartView(SocialOAuth2LoginStartView):
    oauth_login = OAuth2LoginView.adapter_view(GoogleOAuth2Adapter)
    error_code = "google_login_failed"


class MicrosoftOAuth2LoginStartView(SocialOAuth2LoginStartView):
    oauth_login = OAuth2LoginView.adapter_view(MicrosoftGraphOAuth2Adapter)
    error_code = "microsoft_login_failed"


class SocialOAuth2CallbackView(OAuth2CallbackView):
    authentication_classes = []
    provider_error_code = "social_login_failed"

    def dispatch(self, request, *args, **kwargs):
        auth_error = request.GET.get("error")
        if auth_error:
            if auth_error == self.adapter.login_cancelled_error:
                return redirect_social_auth_error(f"{self.provider_error_code}_cancelled")
            return redirect_social_auth_error(self.provider_error_code)

        if "code" not in request.GET:
            return redirect_social_auth_error(self.provider_error_code)

        provider = self.adapter.get_provider()
        state, resp = self._get_state(request, provider)
        if resp:
            return resp

        app = provider.app
        client = self.adapter.get_client(self.request, app)

        try:
            access_token = self.adapter.get_access_token_data(
                request,
                app,
                client,
                pkce_code_verifier=state.get("pkce_code_verifier"),
            )
            token = self.adapter.parse_token(access_token)
            if app.pk:
                token.app = app
            login = self.adapter.complete_login(
                request,
                app,
                token,
                response=access_token,
            )
            login.token = token
            login.state = state
            response = complete_social_login(request, login)
            return append_jwt_cookies(request, response, login)
        except ImmediateHttpResponse as exc:
            return clear_auth_cookies(exc.response)
        except (
            PermissionDenied,
            ProviderException,
            RequestException,
        ):
            logger.exception("Social OAuth callback failed")
            return redirect_social_auth_error(self.provider_error_code)


class GoogleOAuth2CallbackView(SocialOAuth2CallbackView):
    adapter_class = GoogleOAuth2Adapter
    provider_error_code = "google_login_failed"


class MicrosoftOAuth2CallbackView(SocialOAuth2CallbackView):
    adapter_class = MicrosoftGraphOAuth2Adapter
    provider_error_code = "microsoft_login_failed"


class LogoutView(GenericAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return self._build_logout_response(request)

    def post(self, request):
        return self._build_logout_response(request)

    def _build_logout_response(self, request):
        django_logout(request)
        response = Response(
            {
                "status": 200,
                "message": "Logged out successfully.",
                "data": None,
            }
        )
        return clear_auth_cookies(response)


google_oauth2_callback = GoogleOAuth2CallbackView.adapter_view(GoogleOAuth2Adapter)
microsoft_oauth2_callback = MicrosoftOAuth2CallbackView.adapter_view(MicrosoftGraphOAuth2Adapter)


def password_reset_confirm_redirect(request, uidb64, token):
    frontend_url = settings.FRONTEND_URL.rstrip("/")
    return HttpResponseRedirect(f"{frontend_url}/reset-password/{uidb64}/{token}/")
