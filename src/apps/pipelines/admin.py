from django.contrib import admin
from .models import (
    Workflow,
    WorkflowVersion,
    Subworkflow,
    Component,
    Subcomponent,
    ChannelPort,
    ChannelConnection,
    WorkflowParameter,
)


class SubcomponentInline(admin.TabularInline):
    model = Subcomponent
    extra = 1


class ChannelPortInline(admin.TabularInline):
    model = ChannelPort
    extra = 1
    fields = ("name", "port_type", "data_type", "qualifier", "file_pattern", "is_optional")


@admin.register(Workflow)
class WorkflowAdmin(admin.ModelAdmin):
    list_display = ("name", "workflow_format", "author_user", "license", "stars_count", "is_public", "updated_at")
    list_filter = ("workflow_format", "is_public", "is_featured", "license")
    search_fields = ("name", "slug", "description", "topics")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(WorkflowVersion)
class WorkflowVersionAdmin(admin.ModelAdmin):
    list_display = ("workflow", "version_tag", "commit_sha", "is_latest", "created_at")
    list_filter = ("is_latest",)
    search_fields = ("version_tag", "commit_sha", "workflow__name")


@admin.register(Subworkflow)
class SubworkflowAdmin(admin.ModelAdmin):
    list_display = ("name", "workflow_version", "parent_subworkflow", "order_index")
    list_filter = ("workflow_version",)
    search_fields = ("name", "description")


@admin.register(Component)
class ComponentAdmin(admin.ModelAdmin):
    list_display = ("name", "workflow_version", "subworkflow", "tool_name", "tool_version", "script_interpreter", "order_index")
    list_filter = ("tool_name", "script_interpreter")
    search_fields = ("name", "tool_name", "container_image")
    inlines = [SubcomponentInline, ChannelPortInline]


@admin.register(Subcomponent)
class SubcomponentAdmin(admin.ModelAdmin):
    list_display = ("name", "component", "step_type", "order_index", "is_optional")
    list_filter = ("step_type", "is_optional")
    search_fields = ("name", "component__name", "command_snippet")


@admin.register(ChannelPort)
class ChannelPortAdmin(admin.ModelAdmin):
    list_display = ("name", "port_type", "data_type", "qualifier", "file_pattern", "component", "subworkflow")
    list_filter = ("port_type", "data_type")
    search_fields = ("name", "file_pattern")


@admin.register(ChannelConnection)
class ChannelConnectionAdmin(admin.ModelAdmin):
    list_display = ("source_port", "target_port", "transformation_expression", "created_at")


@admin.register(WorkflowParameter)
class WorkflowParameterAdmin(admin.ModelAdmin):
    list_display = ("name", "workflow_version", "param_type", "default_value", "is_required", "group_category")
    list_filter = ("param_type", "is_required", "group_category")
    search_fields = ("name", "description")
