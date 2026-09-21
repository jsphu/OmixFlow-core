"""API Views for OmixFlow Pipelines, Discover Registry, and DAG Inspection."""

from rest_framework import viewsets, permissions, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from apps.pipelines.models import Workflow, WorkflowVersion, Component
from apps.pipelines.serializers import (
    WorkflowListSerializer,
    WorkflowDetailSerializer,
    ComponentDetailSerializer,
    WorkflowVersionSerializer,
)


class WorkflowViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for exploring, filtering, and retrieving bioinformatics pipelines.

    Powers the OmixFlow Hub Discover registry grid and Discover:Item views.
    """

    queryset = Workflow.objects.select_related("author_user", "author_org").prefetch_related("versions").all()
    permission_classes = [permissions.AllowAny]
    lookup_field = "slug"

    def get_serializer_class(self):
        if self.action == "retrieve":
            return WorkflowDetailSerializer
        return WorkflowListSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        
        # Search query (by name, description, or topics)
        search_query = self.request.query_params.get("q")
        if search_query:
            qs = qs.filter(
                Q(name__icontains=search_query)
                | Q(description__icontains=search_query)
                | Q(slug__icontains=search_query)
            )

        # Topic filter (e.g. ?topic=RNA-seq)
        topic = self.request.query_params.get("topic")
        if topic:
            qs = qs.filter(topics__icontains=topic)

        # Workflow engine format filter (?format=nextflow)
        fmt = self.request.query_params.get("format")
        if fmt:
            qs = qs.filter(workflow_format=fmt)

        # Ordering (?ordering=stars or ?ordering=recent)
        order = self.request.query_params.get("ordering", "-stars_count")
        if order in ["stars_count", "-stars_count", "created_at", "-created_at"]:
            qs = qs.order_by(order)

        return qs

    @action(detail=True, methods=["post"], permission_classes=[permissions.AllowAny])
    def star(self, request, slug=None):
        """Star / endorse a workflow in the Hub registry."""
        workflow = self.get_object()
        workflow.stars_count += 1
        workflow.save(update_fields=["stars_count"])
        return Response({"stars_count": workflow.stars_count, "starred": True})

    @action(detail=True, methods=["get"], permission_classes=[permissions.AllowAny])
    def dag(self, request, slug=None):
        """Retrieve the serialized ReactFlow DAG canvas layout for Studio & Hub visualizers."""
        workflow = self.get_object()
        version_tag = request.query_params.get("version")
        if version_tag:
            version = workflow.versions.filter(version_tag=version_tag).first()
        else:
            version = workflow.versions.filter(is_latest=True).first() or workflow.versions.first()

        if not version:
            return Response(
                {"error": "No workflow versions found."}, status=status.HTTP_404_NOT_FOUND
            )

        return Response({
            "workflow_name": workflow.name,
            "version_tag": version.version_tag,
            "canvas_layout": version.canvas_layout,
            "components": [
                {
                    "id": str(c.id),
                    "name": c.name,
                    "tool": c.tool_name,
                    "container": c.container_image,
                    "order": c.order_index,
                }
                for c in version.components.all()
            ],
        })


class ComponentViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for deep inspection of individual processes/components (Discover:Item:Item)."""

    queryset = Component.objects.prefetch_related("subcomponents", "ports").all()
    serializer_class = ComponentDetailSerializer
    permission_classes = [permissions.AllowAny]
