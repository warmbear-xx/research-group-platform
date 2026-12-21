from django.contrib import admin

from .models import AuditIssue, Authorship, Document, Member, Profile, Project, Publication

admin.site.register([Profile, Member, Project, Publication, Authorship, Document, AuditIssue])
