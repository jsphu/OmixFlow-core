"""OmixFlow Social Forum, Peer Reviews & Conferences Data Models.

Implements the scientific social timeline, process-level discussions
(enabling peer review of individual tools/modules), workflow ratings,
and conference calendars.
"""

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid


class Post(models.Model):
    """A scientific post shared on the OmixFlow Hub feed."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    author = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="social_posts"
    )
    title = models.CharField(max_length=255, blank=True)
    body_markdown = models.TextField(help_text="Supports Markdown and LaTeX math syntax")
    
    # Optional embeds
    linked_workflow = models.ForeignKey(
        "pipelines.Workflow", on_delete=models.SET_NULL, null=True, blank=True, related_name="feed_posts"
    )
    linked_run = models.ForeignKey(
        "execution.WorkflowRun", on_delete=models.SET_NULL, null=True, blank=True, related_name="feed_posts"
    )
    paper_doi = models.CharField(
        max_length=128, blank=True, null=True, help_text="e.g. '10.1038/s41587-020-0439-x'"
    )
    media_url = models.URLField(max_length=512, blank=True, null=True)
    
    # Social metrics
    likes = models.ManyToManyField(User, related_name="liked_omixflow_posts", blank=True)
    reposts_count = models.PositiveIntegerField(default=0)
    tags = models.JSONField(default=list, blank=True, help_text="e.g. ['benchmarking', 'bwa-mem2']")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "omixflow_social_posts"
        ordering = ["-created_at"]
        verbose_name = "Social Post"
        verbose_name_plural = "Social Posts"

    def __str__(self) -> str:
        prefix = f"{self.title}: " if self.title else ""
        return f"{prefix}{self.body_markdown[:50]} by @{self.author.username}"


class DiscussionThread(models.Model):
    """Discussion thread attached to a Workflow, Subworkflow, Component, or Post."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255, blank=True)
    
    # Target entity (polymorphic FKs)
    workflow = models.ForeignKey(
        "pipelines.Workflow", on_delete=models.CASCADE, null=True, blank=True, related_name="discussion_threads"
    )
    subworkflow = models.ForeignKey(
        "pipelines.Subworkflow", on_delete=models.CASCADE, null=True, blank=True, related_name="discussion_threads"
    )
    component = models.ForeignKey(
        "pipelines.Component", on_delete=models.CASCADE, null=True, blank=True, related_name="discussion_threads"
    )
    post = models.ForeignKey(
        Post, on_delete=models.CASCADE, null=True, blank=True, related_name="discussion_threads"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "omixflow_discussion_threads"
        verbose_name = "Discussion Thread"
        verbose_name_plural = "Discussion Threads"

    def __str__(self) -> str:
        if self.component:
            return f"Thread on Component: {self.component.name}"
        if self.workflow:
            return f"Thread on Workflow: {self.workflow.name}"
        if self.post:
            return f"Thread on Post {self.post.id}"
        return f"Thread {self.id}"


class DiscussionComment(models.Model):
    """A comment or reply within a DiscussionThread."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    thread = models.ForeignKey(
        DiscussionThread, on_delete=models.CASCADE, related_name="comments"
    )
    author = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="omixflow_comments"
    )
    content_markdown = models.TextField()
    
    # Nested replies
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE, null=True, blank=True, related_name="replies"
    )
    highlighted_by_author = models.BooleanField(
        default=False, help_text="Pinned expert / author highlighted response"
    )
    likes = models.ManyToManyField(User, related_name="liked_omixflow_comments", blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "omixflow_discussion_comments"
        ordering = ["created_at"]
        verbose_name = "Discussion Comment"
        verbose_name_plural = "Discussion Comments"

    def __str__(self) -> str:
        return f"Comment by {self.author.username}: {self.content_markdown[:40]}"


class PipelineReview(models.Model):
    """Structured scientific peer review and reproducibility assessment of a Workflow."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workflow = models.ForeignKey(
        "pipelines.Workflow", on_delete=models.CASCADE, related_name="reviews"
    )
    reviewer = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="pipeline_reviews"
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Overall rating (1-5 stars)"
    )
    reproducibility_score = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Ease of replication / container stability (1-5)"
    )
    documentation_score = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Clarity of parameters and input specifications (1-5)"
    )
    tested_environment = models.CharField(
        max_length=150, blank=True, help_text="e.g. 'Ubuntu 24.04, Nextflow 24.04, Singularity 3.9'"
    )
    review_text = models.TextField(help_text="Detailed scientific critique and benchmark evaluation")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "omixflow_pipeline_reviews"
        unique_together = ("workflow", "reviewer")
        ordering = ["-created_at"]
        verbose_name = "Pipeline Review"
        verbose_name_plural = "Pipeline Reviews"

    def __str__(self) -> str:
        return f"Review for {self.workflow.name} by {self.reviewer.username} ({self.rating}★)"


class Conference(models.Model):
    """Bioinformatics and computational biology conference radar."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255, help_text="e.g. 'Intelligent Systems for Molecular Biology'")
    acronym = models.CharField(max_length=50, help_text="e.g. 'ISMB 2027'")
    website_url = models.URLField(max_length=512)
    location = models.CharField(max_length=255, help_text="e.g. 'Glasgow, Scotland' or 'Virtual'")
    start_date = models.DateField()
    end_date = models.DateField()
    abstract_deadline = models.DateField(null=True, blank=True)
    early_registration_deadline = models.DateField(null=True, blank=True)
    topics = models.JSONField(default=list, blank=True, help_text="e.g. ['Workflows', 'Machine Learning', 'Genomics']")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "omixflow_conferences"
        ordering = ["start_date"]
        verbose_name = "Conference"
        verbose_name_plural = "Conferences"

    def __str__(self) -> str:
        return f"{self.acronym}: {self.title}"
