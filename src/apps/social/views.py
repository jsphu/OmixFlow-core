"""API Views for OmixFlow Social Feed, Discussions, and Conference Radar."""

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.contrib.auth.models import User
from apps.social.models import (
    Post,
    DiscussionThread,
    DiscussionComment,
    PipelineReview,
    Conference,
)
from apps.social.serializers import (
    PostSerializer,
    DiscussionThreadSerializer,
    DiscussionCommentSerializer,
    PipelineReviewSerializer,
    ConferenceSerializer,
)


class PostViewSet(viewsets.ModelViewSet):
    """ViewSet for the OmixFlow Hub scientific feed."""

    queryset = Post.objects.select_related("author", "linked_workflow").prefetch_related("likes").all()
    serializer_class = PostSerializer
    permission_classes = [permissions.AllowAny]

    def perform_create(self, serializer):
        # Assign author if authenticated, or use an active scientist/guest user
        author = self.request.user if self.request.user.is_authenticated else User.objects.first()
        serializer.save(author=author)

    def get_queryset(self):
        qs = super().get_queryset()
        tag = self.request.query_params.get("tag")
        if tag:
            qs = qs.filter(tags__icontains=tag)
        workflow_id = self.request.query_params.get("workflow")
        if workflow_id:
            qs = qs.filter(linked_workflow_id=workflow_id)
        return qs

    @action(detail=True, methods=["post"], permission_classes=[permissions.AllowAny])
    def like(self, request, pk=None):
        """Toggle like for a scientific post."""
        post = self.get_object()
        user = request.user if request.user.is_authenticated else User.objects.first()
        if user:
            if post.likes.filter(id=user.id).exists():
                post.likes.remove(user)
                liked = False
            else:
                post.likes.add(user)
                liked = True
            return Response({"liked": liked, "likes_count": post.likes.count()})
        return Response({"error": "User required"}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=["get", "post"], permission_classes=[permissions.AllowAny])
    def comments(self, request, pk=None):
        """List or add comments to a post."""
        post = self.get_object()
        thread, _ = DiscussionThread.objects.get_or_create(post=post, defaults={"title": f"Post {post.id} Comments"})
        
        if request.method == "POST":
            content = request.data.get("content_markdown")
            if not content:
                return Response({"error": "content_markdown is required"}, status=status.HTTP_400_BAD_REQUEST)
            author = request.user if request.user.is_authenticated else User.objects.first()
            parent_id = request.data.get("parent_id")
            comment = DiscussionComment.objects.create(
                thread=thread,
                author=author,
                content_markdown=content,
                parent_id=parent_id,
            )
            return Response(DiscussionCommentSerializer(comment).data, status=status.HTTP_201_CREATED)
        
        comments = thread.comments.select_related("author").all()
        return Response(DiscussionCommentSerializer(comments, many=True).data)


class DiscussionThreadViewSet(viewsets.ModelViewSet):
    """ViewSet for process-level and workflow-level discussion threads."""

    queryset = DiscussionThread.objects.prefetch_related("comments__author").all()
    serializer_class = DiscussionThreadSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = super().get_queryset()
        comp_id = self.request.query_params.get("component")
        if comp_id:
            qs = qs.filter(component_id=comp_id)
        wf_id = self.request.query_params.get("workflow")
        if wf_id:
            qs = qs.filter(workflow_id=wf_id)
        return qs

    @action(detail=True, methods=["post"], permission_classes=[permissions.AllowAny])
    def add_comment(self, request, pk=None):
        """Add a comment or reply to an existing discussion thread."""
        thread = self.get_object()
        content = request.data.get("content_markdown")
        if not content:
            return Response({"error": "content_markdown is required"}, status=status.HTTP_400_BAD_REQUEST)
        
        author = request.user if request.user.is_authenticated else User.objects.first()
        parent_id = request.data.get("parent_id")
        comment = DiscussionComment.objects.create(
            thread=thread,
            author=author,
            content_markdown=content,
            parent_id=parent_id,
        )
        return Response(DiscussionCommentSerializer(comment).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], permission_classes=[permissions.AllowAny])
    def for_component(self, request):
        """Get or create discussion thread for a specific Component (process-level peer review)."""
        component_id = request.data.get("component_id")
        if not component_id:
            return Response({"error": "component_id required"}, status=status.HTTP_400_BAD_REQUEST)
        
        thread, _ = DiscussionThread.objects.get_or_create(
            component_id=component_id,
            defaults={"title": f"Process Commentary: {component_id}"}
        )
        return Response(DiscussionThreadSerializer(thread).data)


class PipelineReviewViewSet(viewsets.ModelViewSet):
    """ViewSet for peer reviews of bioinformatics pipelines."""

    queryset = PipelineReview.objects.select_related("reviewer", "workflow").all()
    serializer_class = PipelineReviewSerializer
    permission_classes = [permissions.AllowAny]

    def perform_create(self, serializer):
        reviewer = self.request.user if self.request.user.is_authenticated else User.objects.first()
        serializer.save(reviewer=reviewer)

    def get_queryset(self):
        qs = super().get_queryset()
        workflow_id = self.request.query_params.get("workflow")
        if workflow_id:
            qs = qs.filter(workflow_id=workflow_id)
        return qs


class ConferenceViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for exploring computational biology conferences and deadlines."""

    queryset = Conference.objects.all()
    serializer_class = ConferenceSerializer
    permission_classes = [permissions.AllowAny]
