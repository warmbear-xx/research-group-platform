"""Settings variant for running core tests without DRF.

Only overrides INSTALLED_APPS / ROOT_URLCONF / middleware so the model and
service tests can run in environments where DRF isn't fully installed.
"""
from .settings import *  # noqa: F401,F403

INSTALLED_APPS = [
    app for app in INSTALLED_APPS
    if app not in {"rest_framework", "django_filters"}
]
ROOT_URLCONF = "config.test_urls"
