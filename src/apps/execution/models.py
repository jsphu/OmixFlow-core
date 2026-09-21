"""OmixFlow Workflow Execution & Runtime Telemetry Data Models.

Tracks live execution instances of Workflows, Subworkflows, Components,
and atomic Subcomponents, capturing resource usage (CPU/RAM) and container logs.
"""

from django.db import models
from django.contrib.auth.models import User
import uuid


class RunStatus(models.TextChoices):
    PENDING = "PENDING", "Pending in Queue"
    INITIALIZING = "INITIALIZING", "Initializing Containers & Environment"
    RUNNING = "RUNNING", "Actively Computing"
    COMPLETED = "COMPLETED", "Completed Successfully"
    FAILED = "FAILED", "Execution Failed"
    CANCELLED = "CANCELLED", "Cancelled by User"


class RunnerBackend(models.TextChoices):
    LOCAL_DOCKER = "LOCAL_DOCKER", "Local Docker / Podman Sandbox"
    LOCAL_SINGULARITY = "LOCAL_SINGULARITY", "Local Singularity / Apptainer"
    SLURM_HPC = "SLURM_HPC", "Slurm HPC Cluster"
    KUBERNETES = "KUBERNETES", "Kubernetes Batch"
    CELERY_WORKER = "CELERY_WORKER", "Celery Async Worker"
    AWS_BATCH = "AWS_BATCH", "AWS Batch"


# ==============================================================================
# 1. TOP-LEVEL WORKFLOW RUN
# ==============================================================================

class WorkflowRun(models.Model):
    """An execution instance of a WorkflowVersion."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workflow_version = models.ForeignKey(
        "pipelines.WorkflowVersion", on_delete=models.PROTECT, related_name="runs"
    )
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="workflow_runs"
    )
    workspace = models.ForeignKey(
        "workspaces.Workspace", on_delete=models.SET_NULL, null=True, blank=True, related_name="runs"
    )
    run_name = models.CharField(max_length=255, blank=True, help_text="e.g. 'Patient_104_RNASeq_Run'")
    status = models.CharField(max_length=25, choices=RunStatus.choices, default=RunStatus.PENDING)
    runner_backend = models.CharField(
        max_length=30, choices=RunnerBackend.choices, default=RunnerBackend.LOCAL_DOCKER
    )
    backend_job_id = models.CharField(
        max_length=255, blank=True, null=True, help_text="Native Slurm job ID or container PID"
    )
    
    # Invocations & Parameters
    submitted_parameters = models.JSONField(
        default=dict, help_text="Map of actual parameter values supplied for this run"
    )
    environment_variables = models.JSONField(default=dict, blank=True)
    
    # Timing & Metrics
    queued_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.FloatField(default=0.0)
    
    # Storage & Outputs
    work_directory_path = models.CharField(max_length=512, blank=True)
    results_s3_uri = models.CharField(max_length=512, blank=True)
    exit_code = models.IntegerField(null=True, blank=True)
    error_summary = models.TextField(blank=True)

    class Meta:
        db_table = "omixflow_workflow_runs"
        ordering = ["-queued_at"]
        verbose_name = "Workflow Run"
        verbose_name_plural = "Workflow Runs"

    def __str__(self) -> str:
        return f"Run {self.id} [{self.workflow_version.workflow.name} - {self.status}]"


# ==============================================================================
# 2. SUBWORKFLOW RUN
# ==============================================================================

class SubworkflowRun(models.Model):
    """Runtime tracking of a Subworkflow within a WorkflowRun."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workflow_run = models.ForeignKey(
        WorkflowRun, on_delete=models.CASCADE, related_name="subworkflow_runs"
    )
    subworkflow = models.ForeignKey(
        "pipelines.Subworkflow", on_delete=models.PROTECT, related_name="runs"
    )
    status = models.CharField(max_length=25, choices=RunStatus.choices, default=RunStatus.PENDING)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "omixflow_subworkflow_runs"
        verbose_name = "Subworkflow Run"
        verbose_name_plural = "Subworkflow Runs"

    def __str__(self) -> str:
        return f"{self.subworkflow.name} in Run {self.workflow_run.id}"


# ==============================================================================
# 3. COMPONENT RUN (PROCESS INSTANCE)
# ==============================================================================

class ComponentRun(models.Model):
    """Runtime execution tracking of an individual process/component."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workflow_run = models.ForeignKey(
        WorkflowRun, on_delete=models.CASCADE, related_name="component_runs"
    )
    subworkflow_run = models.ForeignKey(
        SubworkflowRun, on_delete=models.CASCADE, null=True, blank=True, related_name="component_runs"
    )
    component = models.ForeignKey(
        "pipelines.Component", on_delete=models.PROTECT, related_name="runs"
    )
    task_identifier = models.CharField(
        max_length=150, blank=True, help_text="Native task tag, e.g. Nextflow task hash '4b/9a12c8'"
    )
    status = models.CharField(max_length=25, choices=RunStatus.choices, default=RunStatus.PENDING)
    
    # Resource metrics
    peak_cpu_percent = models.FloatField(default=0.0)
    peak_memory_mb = models.FloatField(default=0.0)
    read_bytes = models.BigIntegerField(default=0)
    write_bytes = models.BigIntegerField(default=0)
    
    # Logs and outputs
    log_stdout = models.TextField(blank=True)
    log_stderr = models.TextField(blank=True)
    exit_code = models.IntegerField(null=True, blank=True)
    
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.FloatField(default=0.0)

    class Meta:
        db_table = "omixflow_component_runs"
        ordering = ["started_at"]
        verbose_name = "Component Run"
        verbose_name_plural = "Component Runs"

    def __str__(self) -> str:
        return f"{self.component.name} [{self.status}]"


# ==============================================================================
# 4. SUBCOMPONENT RUN (ATOMIC STEP EXECUTION)
# ==============================================================================

class SubcomponentRun(models.Model):
    """Runtime tracking of an atomic subcomponent step within a ComponentRun."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    component_run = models.ForeignKey(
        ComponentRun, on_delete=models.CASCADE, related_name="subcomponent_runs"
    )
    subcomponent = models.ForeignKey(
        "pipelines.Subcomponent", on_delete=models.PROTECT, related_name="runs"
    )
    status = models.CharField(max_length=25, choices=RunStatus.choices, default=RunStatus.PENDING)
    exit_code = models.IntegerField(null=True, blank=True)
    stdout_preview = models.TextField(blank=True)
    stderr_preview = models.TextField(blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "omixflow_subcomponent_runs"
        verbose_name = "Subcomponent Run"
        verbose_name_plural = "Subcomponent Runs"

    def __str__(self) -> str:
        return f"{self.subcomponent.name} [{self.status}]"
