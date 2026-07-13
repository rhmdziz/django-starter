from django.urls import include, path
from allauth.account.views import ConfirmEmailView

from accounts.views import (
    GoogleConnectView,
    GoogleLoginView,
    GoogleOAuth2LoginStartView,
    MicrosoftConnectView,
    MicrosoftLoginView,
    MicrosoftOAuth2LoginStartView,
    LogoutView,
    google_oauth2_callback,
    microsoft_oauth2_callback,
    password_reset_confirm_redirect,
)


urlpatterns = [
    path("api-auth/", include("rest_framework.urls", namespace="rest_framework")),
    path("logout/", LogoutView.as_view(), name="custom_logout"),
    path("", include("dj_rest_auth.urls")),
    path(
        "registration/account-confirm-email/<str:key>/",
        ConfirmEmailView.as_view(),
        name="account_confirm_email",
    ),
    path("registration/", include("dj_rest_auth.registration.urls")),
    path(
        "password/reset/confirm/<uidb64>/<token>/",
        password_reset_confirm_redirect,
        name="password_reset_confirm",
    ),
    path("google/", GoogleLoginView.as_view(), name="google_login"),
    path("google/connect/", GoogleConnectView.as_view(), name="google_connect"),
    path("microsoft/", MicrosoftLoginView.as_view(), name="microsoft_login"),
    path("microsoft/connect/", MicrosoftConnectView.as_view(), name="microsoft_connect"),
    path("oauth/google/login/", GoogleOAuth2LoginStartView.as_view(), name="google_oauth2_login"),
    path("oauth/google/login/callback/", google_oauth2_callback, name="google_callback"),
    path("oauth/microsoft/login/", MicrosoftOAuth2LoginStartView.as_view(), name="microsoft_oauth2_login"),
    path("oauth/microsoft/login/callback/", microsoft_oauth2_callback, name="microsoft_callback"),
    # path("oauth/", include("allauth.urls")),
]
