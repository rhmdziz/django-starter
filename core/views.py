from django.views.generic import TemplateView


class AuthPlaygroundView(TemplateView):
    template_name = "auth_playground.html"
