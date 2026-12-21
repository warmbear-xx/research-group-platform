"""API views.

Kept as generic ViewSets: minimal code, consistent CRUD, easy to extend.
The only custom logic is DocumentViewSet.perform_create, which plugs in the
automated data-audit service and writes issues back in one transaction.
"""
from __future__ import annotations

from django.db import transaction
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets

from research.models import AuditIssue, Document, Member, Project, Publication
from research.services.data_audit import audit_document

from .permissions import CanEditContent, IsAdminOrReadOnly
from .serializers import (
    AuditIssueSerializer,
    DocumentSerializer,
    DocumentUploadSerializer,
    MemberSerializer,
    ProjectSerializer,
    PublicationSerializer,
)


class MemberViewSet(viewsets.ModelViewSet):
    queryset = Member.objects.all()
    serializer_class = MemberSerializer
    permission_classes = [CanEditContent]
    filter_backends = [filters.SearchFilter]
    search_fields = ["name", "title"]


class ProjectViewSet(viewsets.ModelViewSet):
    queryset = Project.objects.select_related("leader").all()
    serializer_class = ProjectSerializer
    permission_classes = [CanEditContent]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["status"]
    search_fields = ["name", "description"]


class PublicationViewSet(viewsets.ModelViewSet):
    queryset = Publication.objects.prefetch_related("authorship_set__member").all()
    serializer_class = PublicationSerializer
    permission_classes = [CanEditContent]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["year", "pub_type"]
    search_fields = ["title", "venue", "doi"]
    ordering_fields = ["year", "created_at"]


class DocumentViewSet(viewsets.ModelViewSet):
    queryset = Document.objects.prefetch_related("issues").select_related("uploader").all()
    permission_classes = [CanEditContent]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["audit_status", "category"]
    search_fields = ["title"]

    def get_serializer_class(self):
        if self.action == "create":
            return DocumentUploadSerializer
        return DocumentSerializer

    def perform_create(self, serializer):
        """Run the data-check tool on upload and persist the result atomically."""
        uploaded = serializer.validated_data["file"]
        title = serializer.validated_data.get("title", "")
        category = serializer.validated_data.get("category", "")
        status, summary, issues = audit_document(
            title=title,
            filename=uploaded.name,
            size=uploaded.size,
            category=category,
        )
        with transaction.atomic():
            doc = serializer.save(
                uploader=self.request.user,
                audit_status=status,
                audit_summary=summary,
            )
            AuditIssue.objects.bulk_create(
                [
                    AuditIssue(
                        document=doc,
                        level=i.level,
                        field_name=i.field_name,
                        message=i.message,
                    )
                    for i in issues
                ]
            )


class AdminOnlyViewSet(viewsets.ReadOnlyModelViewSet):
    """Example of stricter permission: only admin sees raw audit issues."""

    queryset = AuditIssue.objects.select_related("document").all()
    serializer_class = AuditIssueSerializer
    permission_classes = [IsAdminOrReadOnly]
