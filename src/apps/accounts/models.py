"""OmixFlow Accounts & Organizations Data Models.

Defines scientist user profiles, research institutions, scientific organizations,
and lab team memberships.
"""

from django.db import models
from django.contrib.auth.models import User
import uuid


class Organization(models.Model):
    """Represents a scientific institution, consortium, laboratory, or organization."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, unique=True, help_text="Official name of the organization")
    slug = models.SlugField(max_length=255, unique=True, help_text="URL-friendly identifier")
    description = models.TextField(blank=True, help_text="Description of scientific focus and mission")
    website_url = models.URLField(max_length=512, blank=True, null=True)
    avatar_url = models.URLField(max_length=512, blank=True, null=True)
    is_verified = models.BooleanField(default=False, help_text="Verified institution/consortium badge")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "omixflow_organizations"
        ordering = ["name"]
        verbose_name = "Organization"
        verbose_name_plural = "Organizations"

    def __str__(self) -> str:
        return self.name


class OrganizationMembership(models.Model):
    """Association between a User and an Organization with role-based access control."""

    class Role(models.TextChoices):
        OWNER = "OWNER", "Owner"
        ADMIN = "ADMIN", "Administrator"
        MAINTAINER = "MAINTAINER", "Pipeline Maintainer"
        MEMBER = "MEMBER", "Member"
        COLLABORATOR = "COLLABORATOR", "External Collaborator"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="memberships"
    )
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="organization_memberships"
    )
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.MEMBER)
    title = models.CharField(max_length=150, blank=True, help_text="e.g. Postdoctoral Researcher, Bioinformatician")
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "omixflow_organization_memberships"
        unique_together = ("organization", "user")
        verbose_name = "Organization Membership"
        verbose_name_plural = "Organization Memberships"

    def __str__(self) -> str:
        return f"{self.user.username} ({self.role}) in {self.organization.name}"


class UserProfile(models.Model):
    """Extended profile for bioinformaticians and computational biologists."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    orcid_id = models.CharField(
        max_length=30, blank=True, null=True, unique=True, help_text="ORCID iD (e.g., 0000-0002-1825-0097)"
    )
    github_username = models.CharField(max_length=100, blank=True, null=True)
    gitlab_username = models.CharField(max_length=100, blank=True, null=True)
    institution = models.CharField(max_length=255, blank=True, help_text="Primary research university or institute")
    department = models.CharField(max_length=255, blank=True)
    bio = models.TextField(blank=True, help_text="Short bio and scientific domain")
    avatar_url = models.URLField(max_length=512, blank=True, null=True)
    website_url = models.URLField(max_length=512, blank=True, null=True)
    research_topics = models.JSONField(
        default=list, blank=True, help_text="List of research domain tags, e.g. ['scRNA-seq', 'Metagenomics']"
    )
    is_verified_researcher = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "omixflow_user_profiles"
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"

    def __str__(self) -> str:
        return f"Profile of {self.user.username}"
