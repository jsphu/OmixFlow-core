"""OmixFlow Workspaces & Datasets Data Models.

Provides bioinformaticians with organized project spaces for datasets,
code snippets, collaborative papers, and lab group sharing.
"""

from django.db import models
from django.contrib.auth.models import User
import uuid


class DatasetFormat(models.TextChoices):
    FASTQ = "FASTQ", "FASTQ Sequencing Reads"
    FASTA = "FASTA", "FASTA Reference / Sequences"
    BAM = "BAM", "BAM / CRAM Alignments"
    VCF = "VCF", "VCF / BCF Variant Calls"
    BED = "BED", "BED Genomic Features"
    GFF = "GFF", "GFF3 / GTF Annotations"
    H5AD = "H5AD", "H5AD / Loom Single-cell Matrix"
    TSV = "TSV", "TSV / CSV Tabular Data"
    GENERIC = "GENERIC", "Generic File"


class Workspace(models.Model):
    """A collaborative workspace container for research projects."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, help_text="e.g. 'Single-Cell Glioblastoma Analysis'")
    slug = models.SlugField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    
    # Ownership
    owner_user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="owned_workspaces"
    )
    owner_org = models.ForeignKey(
        "accounts.Organization", on_delete=models.SET_NULL, null=True, blank=True, related_name="workspaces"
    )
    is_private = models.BooleanField(default=True)
    
    # Collaborators
    members = models.ManyToManyField(
        User, through="WorkspaceMember", related_name="accessible_workspaces"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "omixflow_workspaces"
        ordering = ["-updated_at"]
        verbose_name = "Workspace"
        verbose_name_plural = "Workspaces"

    def __str__(self) -> str:
        return self.name


class WorkspaceMember(models.Model):
    """Membership and permissions within a research workspace."""

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Administrator"
        EDITOR = "EDITOR", "Editor / Researcher"
        VIEWER = "VIEWER", "Viewer (Read Only)"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.EDITOR)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "omixflow_workspace_members"
        unique_together = ("workspace", "user")


class WorkspaceDataset(models.Model):
    """A managed biological dataset registered or uploaded to a workspace."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(
        Workspace, on_delete=models.CASCADE, related_name="datasets"
    )
    name = models.CharField(max_length=255, help_text="e.g. 'HG002_PacBio_HiFi.bam'")
    description = models.TextField(blank=True)
    format = models.CharField(max_length=20, choices=DatasetFormat.choices, default=DatasetFormat.GENERIC)
    storage_uri = models.CharField(max_length=512, help_text="s3:// bucket URI or local path")
    file_size_bytes = models.BigIntegerField(default=0)
    checksum_sha256 = models.CharField(max_length=64, blank=True)
    sample_metadata = models.JSONField(
        default=dict, blank=True, help_text="Metadata: organism, tissue, sequencing_platform, library_layout"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "omixflow_workspace_datasets"
        ordering = ["-created_at"]
        verbose_name = "Workspace Dataset"
        verbose_name_plural = "Workspace Datasets"

    def __str__(self) -> str:
        return f"{self.name} ({self.format})"


class WorkspaceSnippet(models.Model):
    """A standalone code snippet or command template stored in a workspace."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(
        Workspace, on_delete=models.CASCADE, related_name="snippets"
    )
    title = models.CharField(max_length=255, help_text="e.g. 'Extract Unmapped Reads with Samtools'")
    language = models.CharField(max_length=50, default="bash")
    code = models.TextField()
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "omixflow_workspace_snippets"
        ordering = ["-created_at"]
        verbose_name = "Workspace Snippet"
        verbose_name_plural = "Workspace Snippets"

    def __str__(self) -> str:
        return self.title


class CollaborationDoc(models.Model):
    """A collaborative markdown document or paper draft within a workspace."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(
        Workspace, on_delete=models.CASCADE, related_name="documents"
    )
    title = models.CharField(max_length=255, help_text="e.g. 'Methods: Pan-Cancer Variant Calling'")
    content_markdown = models.TextField(blank=True)
    doi_citations = models.JSONField(default=list, blank=True)
    last_edited_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "omixflow_collaboration_docs"
        ordering = ["-updated_at"]
        verbose_name = "Collaboration Document"
        verbose_name_plural = "Collaboration Documents"

    def __str__(self) -> str:
        return self.title
