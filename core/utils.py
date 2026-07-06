import os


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
