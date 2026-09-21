from django.contrib import admin
from .models import Organization, OrganizationMembership, UserProfile

@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "website_url", "is_verified", "created_at")
    search_fields = ("name", "slug", "description")

@admin.register(OrganizationMembership)
class OrganizationMembershipAdmin(admin.ModelAdmin):
    list_display = ("organization", "user", "role", "title", "joined_at")
    list_filter = ("role",)

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "orcid_id", "github_username", "institution", "is_verified_researcher")
    search_fields = ("user__username", "orcid_id", "institution")
