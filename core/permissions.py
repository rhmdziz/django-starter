from allauth.account.models import EmailAddress
from rest_framework.permissions import BasePermission


class HasVerifiedEmail(BasePermission):
    message = "Verified email is required."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False

        return EmailAddress.objects.filter(
            user=user,
            email__iexact=user.email,
            verified=True,
        ).exists()
