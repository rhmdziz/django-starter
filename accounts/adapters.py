from allauth.account.adapter import DefaultAccountAdapter
from django.conf import settings


class AccountAdapter(DefaultAccountAdapter):
    def get_email_confirmation_url(self, request, emailconfirmation):
        url_template = getattr(settings, "EMAIL_CONFIRMATION_URL_TEMPLATE", "").strip()
        if url_template:
            return url_template.format(key=emailconfirmation.key)
        return super().get_email_confirmation_url(request, emailconfirmation)
