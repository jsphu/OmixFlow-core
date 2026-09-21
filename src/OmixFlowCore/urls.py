"""URL configuration for OmixFlowCore project.

Exposes REST API endpoints for OmixFlow Hub and Studio under /api/v1/.
"""

from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.accounts.views import (
    OrganizationViewSet,
    ProfileViewSet,
    LoginView,
    SignupView,
    MeView,
    LogoutView,
)
from apps.pipelines.views import WorkflowViewSet, ComponentViewSet
from apps.social.views import (
    PostViewSet,
    DiscussionThreadViewSet,
    PipelineReviewViewSet,
    ConferenceViewSet,
)
from apps.workspaces.views import (
    WorkspaceViewSet,
    WorkspaceDatasetViewSet,
    WorkspaceSnippetViewSet,
)

# API v1 Router configuration
router = DefaultRouter()
router.register(r"workflows", WorkflowViewSet, basename="workflow")
router.register(r"pipelines", WorkflowViewSet, basename="pipeline")  # Alias for convenience
router.register(r"components", ComponentViewSet, basename="component")
router.register(r"posts", PostViewSet, basename="post")
router.register(r"discussions", DiscussionThreadViewSet, basename="discussion")
router.register(r"reviews", PipelineReviewViewSet, basename="review")
router.register(r"conferences", ConferenceViewSet, basename="conference")
router.register(r"workspaces", WorkspaceViewSet, basename="workspace")
router.register(r"datasets", WorkspaceDatasetViewSet, basename="dataset")
router.register(r"snippets", WorkspaceSnippetViewSet, basename="snippet")
router.register(r"organizations", OrganizationViewSet, basename="organization")
router.register(r"profiles", ProfileViewSet, basename="profile")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/auth/login/", LoginView.as_view(), name="auth-login"),
    path("api/v1/auth/signup/", SignupView.as_view(), name="auth-signup"),
    path("api/v1/auth/me/", MeView.as_view(), name="auth-me"),
    path("api/v1/auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("api/v1/", include(router.urls)),
]

