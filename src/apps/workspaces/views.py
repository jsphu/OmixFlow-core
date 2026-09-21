"""API Views for OmixFlow Workspaces, Datasets, and Snippets."""

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.contrib.auth.models import User
from apps.workspaces.models import (
    Workspace,
    WorkspaceDataset,
    WorkspaceSnippet,
    CollaborationDoc,
)
from apps.workspaces.serializers import (
    WorkspaceSerializer,
    WorkspaceDatasetSerializer,
    WorkspaceSnippetSerializer,
    CollaborationDocSerializer,
)


class WorkspaceViewSet(viewsets.ModelViewSet):
    """ViewSet for managing research workspaces."""

    queryset = Workspace.objects.select_related("owner_user", "owner_org").prefetch_related("datasets", "snippets").all()
    serializer_class = WorkspaceSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = "slug"

    def perform_create(self, serializer):
        owner = self.request.user if self.request.user.is_authenticated else User.objects.first()
        serializer.save(owner_user=owner)

    @action(detail=True, methods=["get", "post"], permission_classes=[permissions.AllowAny])
    def datasets(self, request, slug=None):
        """List or register datasets within this workspace."""
        workspace = self.get_object()
        if request.method == "POST":
            serializer = WorkspaceDatasetSerializer(data={**request.data, "workspace": workspace.id})
            serializer.is_valid(raise_exception=True)
            serializer.save(workspace=workspace)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        
        datasets = workspace.datasets.all()
        return Response(WorkspaceDatasetSerializer(datasets, many=True).data)

    @action(detail=True, methods=["get", "post"], permission_classes=[permissions.AllowAny])
    def snippets(self, request, slug=None):
        """List or add code snippets to this workspace."""
        workspace = self.get_object()
        if request.method == "POST":
            serializer = WorkspaceSnippetSerializer(data={**request.data, "workspace": workspace.id})
            serializer.is_valid(raise_exception=True)
            serializer.save(workspace=workspace)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        
        snippets = workspace.snippets.all()
        return Response(WorkspaceSnippetSerializer(snippets, many=True).data)


class WorkspaceDatasetViewSet(viewsets.ModelViewSet):
    """ViewSet for biological datasets (FASTQ, BAM, VCF, etc.)."""

    queryset = WorkspaceDataset.objects.all()
    serializer_class = WorkspaceDatasetSerializer
    permission_classes = [permissions.AllowAny]


class WorkspaceSnippetViewSet(viewsets.ModelViewSet):
    """ViewSet for workspace code snippets."""

    queryset = WorkspaceSnippet.objects.all()
    serializer_class = WorkspaceSnippetSerializer
    permission_classes = [permissions.AllowAny]
