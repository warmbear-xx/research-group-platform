"""Minimal URLconf used by `test_core` when DRF is unavailable.

Usage:
    DJANGO_SETTINGS_MODULE=config.test_settings python manage.py test research.tests.test_core
"""
from django.urls import path

urlpatterns = [path("health/", lambda request: None)]
