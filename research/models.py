"""Data models for the research group website.

Design notes (interview talking points):
  - A `Profile` extends Django's built-in User with a role, instead of rolling
    our own auth: reuse the framework, add only domain-specific fields.
  - `Publication.authors` is M2M with an explicit `through` table so author
    order is preserved (first author / corresponding author matters in academia).
  - `Document.audit_status` + `AuditIssue` record the automated data checks,
    so the "数据核对工具" is a first-class part of the data model, not a script.
"""
from __future__ import annotations

from django.contrib.auth.models import User
from django.db import models


class Profile(models.Model):
    ROLE_CHOICES = [
        ("admin", "管理员"),
        ("mentor", "导师"),
        ("student", "学生"),
        ("guest", "访客"),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=16, choices=ROLE_CHOICES, default="guest")
    display_name = models.CharField(max_length=64, blank=True)
    department = models.CharField(max_length=128, blank=True)

    def __str__(self) -> str:
        return f"{self.display_name or self.user.username} ({self.role})"


class Member(models.Model):
    name = models.CharField(max_length=64)
    title = models.CharField(max_length=64, blank=True, help_text="职称/身份，如 教授/博士生")
    email = models.EmailField(blank=True)
    profile = models.OneToOneField(
        Profile, on_delete=models.SET_NULL, null=True, blank=True
    )
    is_active_member = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        return self.name


class Project(models.Model):
    STATUS_CHOICES = [("ongoing", "在研"), ("finished", "已结题")]
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    leader = models.ForeignKey(
        Member, on_delete=models.SET_NULL, null=True, related_name="led_projects"
    )
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="ongoing")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-start_date", "id"]


class Publication(models.Model):
    TYPE_CHOICES = [("journal", "期刊论文"), ("conference", "会议论文"), ("patent", "专利")]
    title = models.CharField(max_length=300)
    authors = models.ManyToManyField(Member, through="Authorship", related_name="publications")
    year = models.PositiveSmallIntegerField()
    venue = models.CharField(max_length=200, blank=True, help_text="期刊/会议名")
    doi = models.CharField(max_length=128, blank=True, null=True, unique=True)
    pub_type = models.CharField(max_length=16, choices=TYPE_CHOICES, default="journal")
    abstract = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-year", "-id"]
        indexes = [models.Index(fields=["year", "pub_type"])]


class Authorship(models.Model):
    """Explicit through table: academic authorship order is meaningful."""

    publication = models.ForeignKey(Publication, on_delete=models.CASCADE)
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    order = models.PositiveSmallIntegerField(default=1)
    is_corresponding = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["publication", "member"], name="uniq_pub_member"
            )
        ]
        ordering = ["order"]


class Document(models.Model):
    """An uploaded research material (paper, dataset, report...)."""

    AUDIT_CHOICES = [
        ("pending", "待核对"),
        ("passed", "已通过"),
        ("warning", "有警告"),
        ("failed", "未通过"),
    ]
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to="documents/%Y/%m/")
    category = models.CharField(max_length=64, blank=True)
    uploader = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="uploaded_documents"
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    audit_status = models.CharField(max_length=16, choices=AUDIT_CHOICES, default="pending")
    audit_summary = models.TextField(blank=True)

    class Meta:
        ordering = ["-uploaded_at"]


class AuditIssue(models.Model):
    """One detected problem from the automated data-check tool."""

    LEVEL_CHOICES = [("warning", "警告"), ("error", "错误")]
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="issues")
    level = models.CharField(max_length=16, choices=LEVEL_CHOICES)
    field_name = models.CharField(max_length=64)
    message = models.TextField()

    class Meta:
        ordering = ["id"]
