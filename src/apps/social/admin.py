from django.contrib import admin
from .models import Post, DiscussionThread, DiscussionComment, PipelineReview, Conference

class DiscussionCommentInline(admin.TabularInline):
    model = DiscussionComment
    extra = 1

@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "linked_workflow", "paper_doi", "created_at")
    search_fields = ("title", "body_markdown", "author__username")

@admin.register(DiscussionThread)
class DiscussionThreadAdmin(admin.ModelAdmin):
    list_display = ("__str__", "workflow", "component", "post", "created_at")
    inlines = [DiscussionCommentInline]

@admin.register(PipelineReview)
class PipelineReviewAdmin(admin.ModelAdmin):
    list_display = ("workflow", "reviewer", "rating", "reproducibility_score", "tested_environment", "created_at")
    list_filter = ("rating", "reproducibility_score")

@admin.register(Conference)
class ConferenceAdmin(admin.ModelAdmin):
    list_display = ("acronym", "title", "start_date", "end_date", "location", "abstract_deadline")
    search_fields = ("acronym", "title", "location")
