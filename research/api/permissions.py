"""Role-based permissions built on Django's auth system.

Roles: admin > mentor > student > guest. Read is public; write is restricted.
"""
from __future__ import annotations

from rest_framework.permissions import BasePermission, SAFE_METHODS

WRITE_ROLES = {"admin", "mentor", "student"}


def get_role(user) -> str:
    if not user or not user.is_authenticated:
        return "guest"
    profile = getattr(user, "profile", None)
    if profile:
        return profile.role
    if user.is_superuser:
        return "admin"
    if user.is_staff:
        return "mentor"
    return "guest"


class IsAdminOrReadOnly(BasePermission):
    """Only admin may modify; everyone else can read."""

    def has_permission(self, request, view) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return get_role(request.user) == "admin"


class CanEditContent(BasePermission):
    """admin/mentor/student may write; guests are read-only."""

    def has_permission(self, request, view) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return get_role(request.user) in WRITE_ROLES

    def has_object_permission(self, request, view, obj) -> bool:
        if request.method in SAFE_METHODS:
            return True
        role = get_role(request.user)
        if role in {"admin", "mentor"}:
            return True
        # Students may only edit their own uploads.
        owner = getattr(obj, "uploader", None)
        return role == "student" and owner == request.user
