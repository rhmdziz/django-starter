import os
import random
import time


def get_env(name, default=None, required=False):
    value = os.getenv(name)
    if value is None:
        if required:
            raise ValueError(f"Missing required environment variable: {name}")
        return default

    return value


def get_env_bool(name, default=False):
    value = get_env(name)
    if value is None:
        return default

    return value.strip().lower() in {"1", "true", "yes", "on"}


def get_env_list(name, default=None):
    value = get_env(name)
    if value is None:
        return default[:] if default else []

    return [item.strip() for item in value.split(",") if item.strip()]


def generate_reference_code(prefix="TRX"):
    """
    Menghasilkan kode unik berformat: PREFIX-YYYYMMDD-RANDOM (Contoh: INV-20260713-A8D92)
    """
    date_str = time.strftime("%Y%m%d")
    random_str = "".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", k=5))
    return f"{prefix}-{date_str}-{random_str}"

