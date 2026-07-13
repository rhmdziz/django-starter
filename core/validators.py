from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


def validate_file_size(max_mb=5):
    """
    Validator untuk membatasi ukuran maksimal file yang diunggah.
    """
    def validator(file):
        limit = max_mb * 1024 * 1024
        if file.size > limit:
            raise ValidationError(
                _("Ukuran file tidak boleh melebihi %(max_mb)s MB."),
                params={"max_mb": max_mb},
            )
    return validator


def validate_file_extensions(allowed_extensions):
    """
    Validator untuk membatasi format file (misal: ['.jpg', '.png', '.pdf']).
    """
    def validator(file):
        import os
        ext = os.path.splitext(file.name)[1].lower()
        if ext not in allowed_extensions:
            raise ValidationError(
                _("Format file tidak didukung. Format yang diizinkan: %(extensions)s."),
                params={"extensions": ", ".join(allowed_extensions)},
            )
    return validator
