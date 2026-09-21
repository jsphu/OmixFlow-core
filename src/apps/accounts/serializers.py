"""Serializers for OmixFlow Accounts, Organizations, and Profiles."""

from rest_framework import serializers
from django.contrib.auth.models import User
from apps.accounts.models import Organization, OrganizationMembership, UserProfile


class UserSummarySerializer(serializers.ModelSerializer):
    """Compact user representation for feed posts, comments, and author cards."""

    orcid_id = serializers.CharField(source="profile.orcid_id", read_only=True)
    avatar_url = serializers.URLField(source="profile.avatar_url", read_only=True)
    institution = serializers.CharField(source="profile.institution", read_only=True)
    is_verified_researcher = serializers.BooleanField(source="profile.is_verified_researcher", read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "orcid_id",
            "avatar_url",
            "institution",
            "is_verified_researcher",
        ]


class UserProfileSerializer(serializers.ModelSerializer):
    user = UserSummarySerializer(read_only=True)

    class Meta:
        model = UserProfile
        fields = [
            "id",
            "user",
            "orcid_id",
            "github_username",
            "gitlab_username",
            "institution",
            "department",
            "bio",
            "avatar_url",
            "website_url",
            "research_topics",
            "is_verified_researcher",
            "created_at",
        ]


class OrganizationSerializer(serializers.ModelSerializer):
    members_count = serializers.IntegerField(source="memberships.count", read_only=True)

    class Meta:
        model = Organization
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "website_url",
            "avatar_url",
            "is_verified",
            "members_count",
            "created_at",
        ]
