"""Serializers for OmixFlow Research Workspaces, Datasets, and Snippets."""

from rest_framework import serializers
from apps.accounts.serializers import UserSummarySerializer, OrganizationSerializer
from apps.workspaces.models import (
    Workspace,
    WorkspaceDataset,
    WorkspaceSnippet,
    CollaborationDoc,
)


class WorkspaceDatasetSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkspaceDataset
        fields = [
            "id",
            "workspace",
            "name",
            "description",
            "format",
            "storage_uri",
            "file_size_bytes",
            "checksum_sha256",
            "sample_metadata",
            "created_at",
        ]


class WorkspaceSnippetSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkspaceSnippet
        fields = [
            "id",
            "workspace",
            "title",
            "language",
            "code",
            "description",
            "created_at",
        ]


class CollaborationDocSerializer(serializers.ModelSerializer):
    last_edited_by = UserSummarySerializer(read_only=True)

    class Meta:
        model = CollaborationDoc
        fields = [
            "id",
            "workspace",
            "title",
            "content_markdown",
            "doi_citations",
            "last_edited_by",
            "updated_at",
        ]


class WorkspaceSerializer(serializers.ModelSerializer):
    owner_user = UserSummarySerializer(read_only=True)
    owner_org = OrganizationSerializer(read_only=True)
    datasets_count = serializers.IntegerField(source="datasets.count", read_only=True)
    snippets_count = serializers.IntegerField(source="snippets.count", read_only=True)
    docs_count = serializers.IntegerField(source="documents.count", read_only=True)

    class Meta:
        model = Workspace
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "owner_user",
            "owner_org",
            "is_private",
            "datasets_count",
            "snippets_count",
            "docs_count",
            "created_at",
            "updated_at",
        ]
