"""Django tests: model constraints, RBAC, and upload->audit integration.

Run with: python manage.py test research
"""
from __future__ import annotations

from datetime import date

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from research.models import AuditIssue, Document, Member, Profile, Project, Publication


class ModelConstraintTests(TestCase):
    def test_project_dates_validated_in_serializer(self):
        client = APIClient()
        user = User.objects.create_user("u", password="p")
        Profile.objects.create(user=user, role="admin")
        client.force_authenticate(user)
        payload = {
            "name": "Bad project",
            "start_date": "2025-01-01",
            "end_date": "2024-01-01",
        }
        resp = client.post(reverse("research-api:project-list"), payload, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_publication_year_serializer(self):
        from research.api.serializers import PublicationSerializer

        s = PublicationSerializer(data={"title": "T", "year": date.today().year + 5})
        self.assertFalse(s.is_valid())
        self.assertIn("year", s.errors)


class PermissionTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.member = Member.objects.create(name="测试成员")

    def test_guest_can_read(self):
        resp = self.client.get(reverse("research-api:member-list"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_guest_cannot_write(self):
        resp = self.client.post(
            reverse("research-api:member-list"), {"name": "new"}, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_write(self):
        user = User.objects.create_user("admin", password="p")
        Profile.objects.create(user=user, role="admin")
        self.client.force_authenticate(user)
        resp = self.client.post(
            reverse("research-api:member-list"), {"name": "new"}, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)


class UploadAuditTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.user = User.objects.create_user("uploader", password="p")
        Profile.objects.create(user=self.user, role="student")
        self.client.force_authenticate(self.user)

    def test_upload_triggers_audit(self):
        good = SimpleUploadedFile(
            "paper.pdf", b"%PDF-1.4 dummy content", content_type="application/pdf"
        )
        resp = self.client.post(
            reverse("research-api:document-list"),
            {"title": "测试论文", "file": good, "category": "论文"},
            format="multipart",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED, resp.content)
        doc = Document.objects.get(id=resp.data["id"])
        self.assertEqual(doc.audit_status, "passed")
        self.assertEqual(doc.uploader, self.user)

    def test_upload_with_bad_extension_creates_issue(self):
        bad = SimpleUploadedFile("malware.exe", b"MZ", content_type="application/octet-stream")
        resp = self.client.post(
            reverse("research-api:document-list"),
            {"title": "坏文件", "file": bad, "category": "其他"},
            format="multipart",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED, resp.content)
        doc = Document.objects.get(id=resp.data["id"])
        self.assertEqual(doc.audit_status, "failed")
        self.assertTrue(AuditIssue.objects.filter(document=doc).exists())
