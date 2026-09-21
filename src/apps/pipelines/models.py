"""OmixFlow Pipelines & DAG Component Architecture.

Implements the multi-tiered bioinformatics pipeline hierarchy:
Workflow -> Subworkflow -> Component (Process) -> Subcomponent (Step),
along with ChannelPorts (inputs/outputs), ChannelConnections (DAG edges),
and WorkflowParameters.
"""

from django.db import models
from django.contrib.auth.models import User
import uuid


class WorkflowFormat(models.TextChoices):
    NEXTFLOW = "nextflow", "Nextflow DSL2"
    SNAKEMAKE = "snakemake", "Snakemake"
    CWL = "cwl", "Common Workflow Language (CWL)"
    WDL = "wdl", "Workflow Description Language (WDL)"
    GALAXY = "galaxy", "Galaxy Workflow (.ga)"
    GENERIC = "generic", "Generic Script / Container"


class PortType(models.TextChoices):
    INPUT = "INPUT", "Input Port"
    OUTPUT = "OUTPUT", "Output Port"


class PortDataType(models.TextChoices):
    FILE = "FILE", "File"
    DIRECTORY = "DIRECTORY", "Directory"
    VALUE = "VALUE", "Scalar Value (string, int, float)"
    TUPLE = "TUPLE", "Channel Tuple (e.g. meta, reads)"
    ENV = "ENV", "Environment Variable"


class StepType(models.TextChoices):
    PRE_HOOK = "PRE_HOOK", "Pre-execution Hook / Validation"
    MAIN_COMMAND = "MAIN_COMMAND", "Primary Tool Invocation"
    POST_HOOK = "POST_HOOK", "Post-execution Processing / Indexing"
    QC_METRIC = "QC_METRIC", "Quality Control & Metrics Gathering"
    CLEANUP = "CLEANUP", "Scratch Space Cleanup"


# ==============================================================================
# 1. TOP-LEVEL WORKFLOW
# ==============================================================================

class Workflow(models.Model):
    """The overarching bioinformatics pipeline project."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, help_text="e.g. 'Bulk RNA-seq Differential Expression'")
    slug = models.SlugField(max_length=255, unique=True, help_text="URL slug")
    description = models.TextField(blank=True, help_text="Scientific purpose, methodologies, and biological context")
    
    # Ownership
    author_user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="authored_workflows"
    )
    author_org = models.ForeignKey(
        "accounts.Organization", on_delete=models.SET_NULL, null=True, blank=True, related_name="workflows"
    )
    
    # Decentralized git repository tracking
    repository_url = models.URLField(max_length=512, help_text="GitHub, GitLab, or Zenodo URL")
    default_branch = models.CharField(max_length=100, default="main")
    workflow_format = models.CharField(
        max_length=30, choices=WorkflowFormat.choices, default=WorkflowFormat.NEXTFLOW
    )
    is_external = models.BooleanField(
        default=True, help_text="True if hosted on external Git/Zenodo, False if authored natively in Studio"
    )
    license = models.CharField(max_length=100, default="MIT", help_text="SPDX License identifier")
    zenodo_doi = models.CharField(max_length=128, blank=True, null=True, help_text="Zenodo DOI badge")
    
    # Categorization and search
    topics = models.JSONField(
        default=list, blank=True, help_text="Scientific tags, e.g. ['RNA-seq', 'Differential Expression']"
    )
    is_public = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    
    # Community metrics
    stars_count = models.PositiveIntegerField(default=0)
    forks_count = models.PositiveIntegerField(default=0)
    forked_from = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="forks"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "omixflow_workflows"
        ordering = ["-stars_count", "-updated_at"]
        verbose_name = "Workflow"
        verbose_name_plural = "Workflows"

    def __str__(self) -> str:
        return f"{self.name} [{self.get_workflow_format_display()}]"


# ==============================================================================
# 2. WORKFLOW VERSION
# ==============================================================================

class WorkflowVersion(models.Model):
    """An immutable release or git commit snapshot of a Workflow."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workflow = models.ForeignKey(
        Workflow, on_delete=models.CASCADE, related_name="versions"
    )
    version_tag = models.CharField(max_length=100, help_text="e.g. 'v1.0.0' or 'latest'")
    commit_sha = models.CharField(max_length=64, blank=True, help_text="Git commit SHA-1 or SHA-256")
    changelog = models.TextField(blank=True)
    
    # Top-level visual layout serialized for OmixFlow Studio ReactFlow
    canvas_layout = models.JSONField(
        default=dict, blank=True, help_text="ReactFlow positions, viewport, and visual styling"
    )
    readme_markdown = models.TextField(blank=True, help_text="Rendered README documentation")
    is_latest = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "omixflow_workflow_versions"
        unique_together = ("workflow", "version_tag")
        ordering = ["-created_at"]
        verbose_name = "Workflow Version"
        verbose_name_plural = "Workflow Versions"

    def __str__(self) -> str:
        return f"{self.workflow.name} @ {self.version_tag}"


# ==============================================================================
# 3. SUBWORKFLOW (HIERARCHICAL / NESTED MODULE GROUPS)
# ==============================================================================

class Subworkflow(models.Model):
    """A modular sub-pipeline combining multiple components or nested subworkflows."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workflow_version = models.ForeignKey(
        WorkflowVersion, on_delete=models.CASCADE, related_name="subworkflows"
    )
    # Allows recursive nested subworkflows (e.g. Subworkflow inside Subworkflow)
    parent_subworkflow = models.ForeignKey(
        "self", on_delete=models.CASCADE, null=True, blank=True, related_name="child_subworkflows"
    )
    name = models.CharField(max_length=200, help_text="e.g. 'FASTQ_QC_AND_TRIM' or 'ALIGN_AND_SORT'")
    slug = models.SlugField(max_length=200)
    description = models.TextField(blank=True)
    order_index = models.PositiveIntegerField(default=0, help_text="Execution sequence hint")
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "omixflow_subworkflows"
        ordering = ["order_index", "name"]
        verbose_name = "Subworkflow"
        verbose_name_plural = "Subworkflows"

    def __str__(self) -> str:
        prefix = f"{self.parent_subworkflow.name} -> " if self.parent_subworkflow else ""
        return f"{prefix}{self.name}"


# ==============================================================================
# 4. COMPONENT (PROCESS / MODULE)
# ==============================================================================

class Component(models.Model):
    """An individual process or module (e.g. FASTQC, SAMTOOLS_SORT, GATK_HAPLOTYPECALLER)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workflow_version = models.ForeignKey(
        WorkflowVersion, on_delete=models.CASCADE, related_name="components"
    )
    # Optional parent subworkflow; if null, component lives directly at top-level workflow
    subworkflow = models.ForeignKey(
        Subworkflow, on_delete=models.CASCADE, null=True, blank=True, related_name="components"
    )
    name = models.CharField(max_length=200, help_text="Process name, e.g. 'BWA_MEM2'")
    slug = models.SlugField(max_length=200)
    description = models.TextField(blank=True)
    
    # Scientific tool & environment specification
    tool_name = models.CharField(max_length=150, help_text="Primary binary name, e.g. 'samtools'")
    tool_version = models.CharField(max_length=50, blank=True, help_text="e.g. '1.20'")
    container_image = models.CharField(
        max_length=500, blank=True,
        help_text="OCI container, e.g. 'quay.io/biocontainers/samtools:1.20--h50ea8bc_0'"
    )
    conda_environment = models.CharField(
        max_length=500, blank=True, help_text="e.g. 'bioconda::samtools=1.20'"
    )
    
    # Runtime execution directives (CPU, RAM, Time, Queue)
    directives = models.JSONField(
        default=dict, blank=True,
        help_text="Resource directives e.g. {'cpus': 4, 'memory': '16.GB', 'time': '4.h'}"
    )
    
    # Script execution template
    script_interpreter = models.CharField(
        max_length=50, default="bash", help_text="'bash', 'python', 'r', 'nextflow'"
    )
    script_template = models.TextField(
        help_text="Shell command or script template with channel variable substitutions"
    )
    
    order_index = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "omixflow_components"
        ordering = ["order_index", "name"]
        verbose_name = "Component"
        verbose_name_plural = "Components"

    def __str__(self) -> str:
        return f"Component: {self.name} ({self.tool_name})"


# ==============================================================================
# 5. SUBCOMPONENT (ATOMIC STEP / TASK INSIDE COMPONENT)
# ==============================================================================

class Subcomponent(models.Model):
    """An atomic operational step inside a Component (e.g. pre-check, main binary, post-index)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    component = models.ForeignKey(
        Component, on_delete=models.CASCADE, related_name="subcomponents"
    )
    name = models.CharField(max_length=200, help_text="e.g. 'Index Sorted BAM' or 'Validate Headers'")
    step_type = models.CharField(
        max_length=30, choices=StepType.choices, default=StepType.MAIN_COMMAND
    )
    command_snippet = models.TextField(
        help_text="Command line snippet executed during this step"
    )
    order_index = models.PositiveIntegerField(default=0, help_text="Order of execution within component")
    is_optional = models.BooleanField(
        default=False, help_text="If true, failure of this subcomponent step will not fail the whole process"
    )
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "omixflow_subcomponents"
        ordering = ["order_index", "name"]
        verbose_name = "Subcomponent"
        verbose_name_plural = "Subcomponents"

    def __str__(self) -> str:
        return f"{self.component.name} -> {self.name} [{self.get_step_type_display()}]"


# ==============================================================================
# 6. CHANNEL PORTS (INPUTS & OUTPUTS)
# ==============================================================================

class ChannelPort(models.Model):
    """Input or output port for Workflow, Subworkflow, Component, or Subcomponent."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=150, help_text="e.g. 'reads', 'bam', 'fasta_ref', 'ch_out'")
    port_type = models.CharField(max_length=10, choices=PortType.choices)
    data_type = models.CharField(
        max_length=20, choices=PortDataType.choices, default=PortDataType.FILE
    )
    qualifier = models.CharField(
        max_length=100, blank=True, help_text="e.g. 'val(meta)', 'path(reads)', 'env(THREADS)'"
    )
    file_pattern = models.CharField(
        max_length=255, blank=True, help_text="Glob pattern, e.g. '*.sorted.bam' or '*.vcf.gz'"
    )
    is_optional = models.BooleanField(default=False)
    default_value = models.CharField(max_length=512, blank=True, null=True)

    # Polymorphic-style associations (only one is set)
    workflow_version = models.ForeignKey(
        WorkflowVersion, on_delete=models.CASCADE, null=True, blank=True, related_name="ports"
    )
    subworkflow = models.ForeignKey(
        Subworkflow, on_delete=models.CASCADE, null=True, blank=True, related_name="ports"
    )
    component = models.ForeignKey(
        Component, on_delete=models.CASCADE, null=True, blank=True, related_name="ports"
    )
    subcomponent = models.ForeignKey(
        Subcomponent, on_delete=models.CASCADE, null=True, blank=True, related_name="ports"
    )

    class Meta:
        db_table = "omixflow_channel_ports"
        verbose_name = "Channel Port"
        verbose_name_plural = "Channel Ports"

    def __str__(self) -> str:
        return f"{self.port_type} Port: {self.name} ({self.data_type})"


# ==============================================================================
# 7. CHANNEL CONNECTIONS (DAG DIRECTED EDGES)
# ==============================================================================

class ChannelConnection(models.Model):
    """Directed connection (edge) flowing data from an output port to an input port."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source_port = models.ForeignKey(
        ChannelPort, on_delete=models.CASCADE, related_name="outgoing_connections"
    )
    target_port = models.ForeignKey(
        ChannelPort, on_delete=models.CASCADE, related_name="incoming_connections"
    )
    transformation_expression = models.CharField(
        max_length=500, blank=True,
        help_text="Optional channel operator, e.g. '.map { it -> [ it[0], it[1] ] }' or '.collect()'"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "omixflow_channel_connections"
        unique_together = ("source_port", "target_port")
        verbose_name = "Channel Connection"
        verbose_name_plural = "Channel Connections"

    def __str__(self) -> str:
        return f"{self.source_port.name} -> {self.target_port.name}"


# ==============================================================================
# 8. WORKFLOW RUN-TIME PARAMETERS
# ==============================================================================

class WorkflowParameter(models.Model):
    """Configurable pipeline argument (e.g. --input, --genome, --outdir)."""

    class ParamType(models.TextChoices):
        STRING = "STRING", "String"
        INTEGER = "INTEGER", "Integer"
        FLOAT = "FLOAT", "Float"
        BOOLEAN = "BOOLEAN", "Boolean Flag"
        FILE_PATH = "FILE_PATH", "File Path"
        DIRECTORY_PATH = "DIRECTORY_PATH", "Directory Path"
        CHOICE = "CHOICE", "Enumerated Choice"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workflow_version = models.ForeignKey(
        WorkflowVersion, on_delete=models.CASCADE, related_name="parameters"
    )
    name = models.CharField(max_length=150, help_text="e.g. 'reads', 'outdir', 'aligner'")
    display_label = models.CharField(max_length=200, blank=True)
    param_type = models.CharField(max_length=20, choices=ParamType.choices, default=ParamType.STRING)
    default_value = models.CharField(max_length=512, blank=True, null=True)
    description = models.TextField(blank=True)
    is_required = models.BooleanField(default=False)
    allowed_choices = models.JSONField(
        default=list, blank=True, help_text="Allowed choices for CHOICE type, e.g. ['bwa', 'bowtie2', 'star']"
    )
    group_category = models.CharField(
        max_length=100, default="General", help_text="UI grouping tab e.g. 'Input/Output Options', 'Reference Genome'"
    )

    class Meta:
        db_table = "omixflow_workflow_parameters"
        ordering = ["group_category", "name"]
        verbose_name = "Workflow Parameter"
        verbose_name_plural = "Workflow Parameters"

    def __str__(self) -> str:
        return f"--{self.name} ({self.param_type})"
