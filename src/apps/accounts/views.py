"""API Views for OmixFlow Accounts, Organizations, and Profiles."""

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.contrib.auth.models import User
from apps.accounts.models import Organization, UserProfile
from apps.accounts.serializers import (
    OrganizationSerializer,
    UserProfileSerializer,
    UserSummarySerializer,
)


class OrganizationViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for exploring research organizations and consortia."""

    queryset = Organization.objects.all()
    serializer_class = OrganizationSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = "slug"


class ProfileViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing scientist profiles."""

    queryset = UserProfile.objects.select_related("user").all()
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.AllowAny]

    @action(detail=False, methods=["get"], permission_classes=[permissions.AllowAny])
    def me(self, request):
        """Returns the currently authenticated user's profile, or a guest profile."""
        if request.user.is_authenticated:
            profile, _ = UserProfile.objects.get_or_create(user=request.user)
            return Response(UserProfileSerializer(profile).data)
        
        # Guest representation for Hub exploration
        return Response({
            "is_authenticated": False,
            "guest": True,
            "message": "Explore OmixFlow Hub as a guest researcher.",
        })
