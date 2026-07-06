from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

from accounts.models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ("sequence_id", "email")
    list_display = ("sequence_id", "email", "full_name", "phone_number", "is_staff", "is_active")
    search_fields = ("email", "full_name", "phone_number", "id")

    fieldsets = (
        (None, {"fields": ("id", "sequence_id", "email", "password")}),
        (_("Personal info"), {"fields": ("full_name", "phone_number")}),
        (
            _("Permissions"),
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        (_("Important dates"), {"fields": ("last_login", "created_at", "updated_at")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "full_name", "phone_number", "password1", "password2", "is_staff", "is_active"),
            },
        ),
    )
    readonly_fields = ("id", "sequence_id", "created_at", "updated_at")
