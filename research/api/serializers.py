"""DRF serializers.

Note: nested writer serializers are read-only. Writes go through primary keys,
which keeps the API payload simple and avoids accidental deep updates.
"""
from __future__ import annotations

from rest_framework import serializers

from research.models import (
    AuditIssue,
    Authorship,
    Document,
    Member,
    Project,
    Publication,
)


class MemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = Member
        fields = ["id", "name", "title", "email", "is_active_member"]


class AuthorshipSerializer(serializers.ModelSerializer):
    member = MemberSerializer(read_only=True)

    class Meta:
        model = Authorship
        fields = ["member", "order", "is_corresponding"]


class PublicationSerializer(serializers.ModelSerializer):
    authors = AuthorshipSerializer(source="authorship_set", many=True, read_only=True)

    class Meta:
        model = Publication
        fields = [
            "id", "title", "year", "venue", "doi", "pub_type",
            "abstract", "authors", "created_at",
        ]
        read_only_fields = ["created_at"]

    def validate_year(self, value: int) -> int:
        from datetime import date

        if value > date.today().year + 1:
            raise serializers.ValidationError("年份不能大于当前年份+1")
        return value


class ProjectSerializer(serializers.ModelSerializer):
    leader_name = serializers.CharField(source="leader.name", read_only=True)

    class Meta:
        model = Project
        fields = [
            "id", "name", "description", "leader", "leader_name",
            "status", "start_date", "end_date",
        ]

    def validate(self, attrs):
        start = attrs.get("start_date")
        end = attrs.get("end_date")
        if start and end and end < start:
            raise serializers.ValidationError("结束日期不能早于开始日期")
        return attrs


class AuditIssueSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditIssue
        fields = ["id", "level", "field_name", "message"]


class DocumentSerializer(serializers.ModelSerializer):
    issues = AuditIssueSerializer(many=True, read_only=True)
    uploader_name = serializers.CharField(source="uploader.username", read_only=True)

    class Meta:
        model = Document
        fields = [
            "id", "title", "file", "category", "uploader", "uploader_name",
            "uploaded_at", "audit_status", "audit_summary", "issues",
        ]
        read_only_fields = ["uploader", "uploaded_at", "audit_status", "audit_summary"]


class DocumentUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ["id", "title", "file", "category", "audit_status", "audit_summary"]
        read_only_fields = ["audit_status", "audit_summary"]
