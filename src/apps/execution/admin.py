from django.contrib import admin
from .models import WorkflowRun, SubworkflowRun, ComponentRun, SubcomponentRun

@admin.register(WorkflowRun)
class WorkflowRunAdmin(admin.ModelAdmin):
    list_display = ("id", "workflow_version", "user", "status", "runner_backend", "queued_at", "duration_seconds")
    list_filter = ("status", "runner_backend")
    search_fields = ("run_name", "id", "backend_job_id")

@admin.register(SubworkflowRun)
class SubworkflowRunAdmin(admin.ModelAdmin):
    list_display = ("subworkflow", "workflow_run", "status", "started_at", "finished_at")
    list_filter = ("status",)

@admin.register(ComponentRun)
class ComponentRunAdmin(admin.ModelAdmin):
    list_display = ("component", "workflow_run", "status", "peak_cpu_percent", "peak_memory_mb", "exit_code")
    list_filter = ("status", "exit_code")

@admin.register(SubcomponentRun)
class SubcomponentRunAdmin(admin.ModelAdmin):
    list_display = ("subcomponent", "component_run", "status", "exit_code")
    list_filter = ("status",)
