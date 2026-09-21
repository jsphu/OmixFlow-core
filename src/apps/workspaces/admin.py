from django.contrib import admin
from .models import Workspace, WorkspaceMember, WorkspaceDataset, WorkspaceSnippet, CollaborationDoc

class WorkspaceMemberInline(admin.TabularInline):
    model = WorkspaceMember
    extra = 1

@admin.register(Workspace)
class WorkspaceAdmin(admin.ModelAdmin):
    list_display = ("name", "owner_user", "owner_org", "is_private", "updated_at")
    list_filter = ("is_private",)
    search_fields = ("name", "slug")
    inlines = [WorkspaceMemberInline]

@admin.register(WorkspaceDataset)
class WorkspaceDatasetAdmin(admin.ModelAdmin):
    list_display = ("name", "workspace", "format", "file_size_bytes", "created_at")
    list_filter = ("format",)
    search_fields = ("name", "storage_uri")

@admin.register(WorkspaceSnippet)
class WorkspaceSnippetAdmin(admin.ModelAdmin):
    list_display = ("title", "workspace", "language", "created_at")
    list_filter = ("language",)

@admin.register(CollaborationDoc)
class CollaborationDocAdmin(admin.ModelAdmin):
    list_display = ("title", "workspace", "last_edited_by", "updated_at")
