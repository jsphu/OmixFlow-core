"""Serializers for OmixFlow Social Feed, Process-Level Comments, Reviews & Conferences."""

from rest_framework import serializers
from apps.accounts.serializers import UserSummarySerializer
from apps.pipelines.serializers import WorkflowListSerializer
from apps.social.models import (
    Post,
    DiscussionThread,
    DiscussionComment,
    PipelineReview,
    Conference,
)


class DiscussionCommentSerializer(serializers.ModelSerializer):
    author = UserSummarySerializer(read_only=True)
    replies_count = serializers.IntegerField(source="replies.count", read_only=True)
    likes_count = serializers.IntegerField(source="likes.count", read_only=True)

    class Meta:
        model = DiscussionComment
        fields = [
            "id",
            "thread",
            "author",
            "content_markdown",
            "parent",
            "highlighted_by_author",
            "likes_count",
            "replies_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["author", "highlighted_by_author", "likes_count", "replies_count"]


class DiscussionThreadSerializer(serializers.ModelSerializer):
    comments = DiscussionCommentSerializer(many=True, read_only=True)
    total_comments = serializers.IntegerField(source="comments.count", read_only=True)

    class Meta:
        model = DiscussionThread
        fields = [
            "id",
            "title",
            "workflow",
            "component",
            "post",
            "total_comments",
            "comments",
            "created_at",
        ]


class PostSerializer(serializers.ModelSerializer):
    """Serializer for scientific feed posts."""

    author = UserSummarySerializer(read_only=True)
    linked_workflow_details = WorkflowListSerializer(source="linked_workflow", read_only=True)
    likes_count = serializers.IntegerField(source="likes.count", read_only=True)
    comments_count = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = [
            "id",
            "author",
            "title",
            "body_markdown",
            "linked_workflow",
            "linked_workflow_details",
            "linked_run",
            "paper_doi",
            "media_url",
            "tags",
            "likes_count",
            "reposts_count",
            "comments_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["author", "likes_count", "reposts_count", "comments_count"]

    def get_comments_count(self, obj):
        thread = obj.discussion_threads.first()
        return thread.comments.count() if thread else 0


class PipelineReviewSerializer(serializers.ModelSerializer):
    reviewer = UserSummarySerializer(read_only=True)

    class Meta:
        model = PipelineReview
        fields = [
            "id",
            "workflow",
            "reviewer",
            "rating",
            "reproducibility_score",
            "documentation_score",
            "tested_environment",
            "review_text",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["reviewer"]


class ConferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Conference
        fields = [
            "id",
            "title",
            "acronym",
            "website_url",
            "location",
            "start_date",
            "end_date",
            "abstract_deadline",
            "early_registration_deadline",
            "topics",
            "created_at",
        ]
