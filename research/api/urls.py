"""API routes registered through DRF router."""
from rest_framework.routers import DefaultRouter

from .views import (
    AdminOnlyViewSet,
    DocumentViewSet,
    MemberViewSet,
    ProjectViewSet,
    PublicationViewSet,
)

app_name = "research-api"

router = DefaultRouter()
router.register("members", MemberViewSet, basename="member")
router.register("projects", ProjectViewSet, basename="project")
router.register("publications", PublicationViewSet, basename="publication")
router.register("documents", DocumentViewSet, basename="document")
router.register("audit-issues", AdminOnlyViewSet, basename="audit-issue")

urlpatterns = router.urls
