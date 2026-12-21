"""Core tests that depend only on Django (not DRF).

These verify the parts that matter most for the interview story: the data
model, the M2M authorship ordering, RBAC role lookup, and the automated
data-audit service. They run in any Django install, and are the first tests
to run when the full DRF stack is unavailable.

Run: python manage.py test research.tests.test_core
"""
from __future__ import annotations

from django.contrib.auth.models import User
from django.test import TestCase

from research.models import AuditIssue, Authorship, Document, Member, Profile, Publication
from research.services.data_audit import audit_document


class DataAuditServiceTests(TestCase):
    def test_clean_document_passes(self):
        status, summary, issues = audit_document(
            title="科研论文", filename="paper.pdf", size=1024, category="论文"
        )
        self.assertEqual(status, "passed")
        self.assertEqual(issues, [])

    def test_bad_extension_fails_with_issue(self):
        status, summary, issues = audit_document(
            title="材料", filename="payload.exe", size=100, category="其他"
        )
        self.assertEqual(status, "failed")
        self.assertIn("file", [i.field_name for i in issues])

    def test_missing_title_and_category(self):
        status, summary, issues = audit_document(
            title="", filename="a.pdf", size=100, category=""
        )
        self.assertEqual(status, "failed")
        levels = {(i.field_name, i.level) for i in issues}
        self.assertIn(("title", "error"), levels)
        self.assertIn(("category", "warning"), levels)

    def test_oversized_file(self):
        status, _, issues = audit_document(
            title="大文件", filename="d.csv", size=60 * 1024 * 1024, category="数据"
        )
        self.assertEqual(status, "failed")


class ModelTests(TestCase):
    def test_authorship_preserves_order(self):
        m1 = Member.objects.create(name="第一作者")
        m2 = Member.objects.create(name="通讯作者")
        pub = Publication.objects.create(title="论文", year=2025)
        Authorship.objects.create(publication=pub, member=m2, order=2, is_corresponding=True)
        Authorship.objects.create(publication=pub, member=m1, order=1)
        ordered = list(pub.authorship_set.values_list("member__name", flat=True))
        self.assertEqual(ordered, ["第一作者", "通讯作者"])

    def test_document_audit_issues_relation(self):
        doc = Document.objects.create(title="资料", file="documents/x.pdf")
        AuditIssue.objects.create(document=doc, level="error", field_name="file", message="x")
        AuditIssue.objects.create(document=doc, level="warning", field_name="category", message="y")
        self.assertEqual(doc.issues.count(), 2)

    def test_profile_role_defaults_to_guest(self):
        user = User.objects.create_user("guest", password="p")
        profile = Profile.objects.create(user=user, display_name="访客")
        self.assertEqual(profile.role, "guest")
        self.assertIn("guest", str(profile))

    def test_publication_ordering_by_year(self):
        Publication.objects.create(title="old", year=2020)
        Publication.objects.create(title="new", year=2025)
        years = list(Publication.objects.values_list("year", flat=True))
        self.assertEqual(years, [2025, 2020])
