"""Automated data-check logic extracted from the standalone tool.

In the real project this was a Python script that processed 800+ materials
and cut manual checking effort by ~40%. Here it is a reusable service called
when a document is uploaded, so the same rules apply everywhere.

Design: pure functions returning structured issues -> easy to unit test and
to reuse from a management command for batch backfill.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv", ".txt"}
MAX_FILE_BYTES = 50 * 1024 * 1024  # 50 MB


@dataclass
class Issue:
    level: str
    field_name: str
    message: str


def audit_document(
    *, title: str, filename: str, size: int, category: str = ""
) -> tuple[str, str, list[Issue]]:
    """Return (audit_status, summary, issues)."""
    issues: list[Issue] = []

    if not title or not title.strip():
        issues.append(Issue("error", "title", "标题不能为空"))
    elif len(title.strip()) > 200:
        issues.append(Issue("warning", "title", "标题超过 200 字符"))

    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        issues.append(Issue("error", "file", f"不支持的文件类型: {ext or '无扩展名'}"))
    if size <= 0:
        issues.append(Issue("error", "file", "文件为空"))
    elif size > MAX_FILE_BYTES:
        issues.append(Issue("error", "file", "文件超过 50MB 上限"))
    if not category.strip():
        issues.append(Issue("warning", "category", "未填写材料分类，可能影响汇总口径"))

    errors = [i for i in issues if i.level == "error"]
    if errors:
        status = "failed"
    elif issues:
        status = "warning"
    else:
        status = "passed"
    summary = f"检查完成：{len(errors)} 项错误，{len(issues) - len(errors)} 项警告"
    return status, summary, issues
