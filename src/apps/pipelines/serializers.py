"""Serializers for OmixFlow Pipelines, DAG Hierarchy, and Process Deep Dives."""

from rest_framework import serializers
from apps.accounts.serializers import UserSummarySerializer, OrganizationSerializer
from apps.pipelines.models import (
    Workflow,
    WorkflowVersion,
    Subworkflow,
    Component,
    Subcomponent,
    ChannelPort,
    ChannelConnection,
    WorkflowParameter,
)


class SubcomponentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subcomponent
        fields = [
            "id",
            "name",
            "step_type",
            "command_snippet",
            "order_index",
            "is_optional",
            "metadata",
        ]


class ChannelPortSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChannelPort
        fields = [
            "id",
            "name",
            "port_type",
            "data_type",
            "qualifier",
            "file_pattern",
            "is_optional",
            "default_value",
        ]


class ComponentSummarySerializer(serializers.ModelSerializer):
    """Compact summary of a component for DAG listings."""

    class Meta:
        model = Component
        fields = [
            "id",
            "name",
            "slug",
            "tool_name",
            "tool_version",
            "container_image",
            "order_index",
        ]


class ComponentDetailSerializer(serializers.ModelSerializer):
    """Detailed view for Discover:Item:Item process inspector."""

    subcomponents = SubcomponentSerializer(many=True, read_only=True)
    ports = ChannelPortSerializer(many=True, read_only=True)
    discussion_threads_count = serializers.IntegerField(
        source="discussion_threads.count", read_only=True
    )

    class Meta:
        model = Component
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "tool_name",
            "tool_version",
            "container_image",
            "conda_environment",
            "directives",
            "script_interpreter",
            "script_template",
            "order_index",
            "subcomponents",
            "ports",
            "discussion_threads_count",
            "created_at",
        ]


class SubworkflowSerializer(serializers.ModelSerializer):
    components = ComponentSummarySerializer(many=True, read_only=True)
    child_subworkflows = serializers.SerializerMethodField()

    class Meta:
        model = Subworkflow
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "parent_subworkflow",
            "order_index",
            "components",
            "child_subworkflows",
        ]

    def get_child_subworkflows(self, obj):
        children = obj.child_subworkflows.all()
        return SubworkflowSerializer(children, many=True).data


class WorkflowParameterSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkflowParameter
        fields = [
            "id",
            "name",
            "display_label",
            "param_type",
            "default_value",
            "description",
            "is_required",
            "allowed_choices",
            "group_category",
        ]


class WorkflowVersionSerializer(serializers.ModelSerializer):
    parameters = WorkflowParameterSerializer(many=True, read_only=True)
    components = ComponentSummarySerializer(many=True, read_only=True)
    subworkflows = SubworkflowSerializer(many=True, read_only=True)

    class Meta:
        model = WorkflowVersion
        fields = [
            "id",
            "version_tag",
            "commit_sha",
            "changelog",
            "canvas_layout",
            "readme_markdown",
            "is_latest",
            "parameters",
            "components",
            "subworkflows",
            "created_at",
        ]


class WorkflowListSerializer(serializers.ModelSerializer):
    """Card item serializer for Hub Discover grid."""

    author_user = UserSummarySerializer(read_only=True)
    author_org = OrganizationSerializer(read_only=True)
    latest_version_tag = serializers.SerializerMethodField()

    class Meta:
        model = Workflow
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "workflow_format",
            "license",
            "repository_url",
            "zenodo_doi",
            "is_external",
            "is_featured",
            "topics",
            "stars_count",
            "forks_count",
            "author_user",
            "author_org",
            "latest_version_tag",
            "created_at",
            "updated_at",
        ]

    def get_latest_version_tag(self, obj):
        latest = obj.versions.filter(is_latest=True).first() or obj.versions.first()
        return latest.version_tag if latest else None


class WorkflowDetailSerializer(serializers.ModelSerializer):
    """Full detail view for Hub Discover:Item popup and Studio viewer."""

    author_user = UserSummarySerializer(read_only=True)
    author_org = OrganizationSerializer(read_only=True)
    versions = WorkflowVersionSerializer(many=True, read_only=True)
    latest_version = serializers.SerializerMethodField()
    reviews_count = serializers.IntegerField(source="reviews.count", read_only=True)
    discussion_threads_count = serializers.IntegerField(
        source="discussion_threads.count", read_only=True
    )

    class Meta:
        model = Workflow
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "workflow_format",
            "license",
            "repository_url",
            "default_branch",
            "zenodo_doi",
            "is_external",
            "is_featured",
            "topics",
            "stars_count",
            "forks_count",
            "author_user",
            "author_org",
            "latest_version",
            "versions",
            "reviews_count",
            "discussion_threads_count",
            "created_at",
            "updated_at",
        ]

    def get_latest_version(self, obj):
        latest = obj.versions.filter(is_latest=True).first() or obj.versions.first()
        if latest:
            return WorkflowVersionSerializer(latest).data
        return None
