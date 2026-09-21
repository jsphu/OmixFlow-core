"""Unit tests verifying the OmixFlow pipeline hierarchy and business models.

Tests the full DAG composition:
Workflow -> Subworkflow -> Component -> Subcomponent,
input/output ChannelPorts, DAG edges, and execution instances.
"""

from django.test import TestCase
from django.contrib.auth.models import User
from apps.accounts.models import Organization, OrganizationMembership, UserProfile
from apps.pipelines.models import (
    Workflow,
    WorkflowVersion,
    Subworkflow,
    Component,
    Subcomponent,
    ChannelPort,
    ChannelConnection,
    WorkflowFormat,
    PortType,
    PortDataType,
    StepType,
)
from apps.execution.models import (
    WorkflowRun,
    SubworkflowRun,
    ComponentRun,
    SubcomponentRun,
    RunStatus,
    RunnerBackend,
)
from apps.workspaces.models import Workspace, WorkspaceDataset, DatasetFormat
from apps.social.models import Post, DiscussionThread, DiscussionComment, PipelineReview


class OmixFlowPipelineHierarchyTests(TestCase):
    """Tests for complete pipeline component structure and execution models."""

    def setUp(self) -> None:
        self.user = User.objects.create_user(
            username="bio_scientist", email="scientist@embl.org", password="securepassword"
        )
        self.profile = UserProfile.objects.create(
            user=self.user,
            orcid_id="0000-0002-1825-0097",
            github_username="bioscientist",
            institution="EMBL Heidelberg",
            research_topics=["RNA-seq", "Metagenomics"],
        )
        self.org = Organization.objects.create(
            name="European Molecular Biology Laboratory",
            slug="embl",
            website_url="https://www.embl.org",
            is_verified=True,
        )
        OrganizationMembership.objects.create(
            organization=self.org,
            user=self.user,
            role=OrganizationMembership.Role.MAINTAINER,
        )

    def test_complete_pipeline_dag_hierarchy(self) -> None:
        """Verifies creating a full multi-tier DAG hierarchy."""
        # 1. Create Top-level Workflow
        workflow = Workflow.objects.create(
            name="RNA-seq Differential Expression",
            slug="rnaseq-de",
            description="End-to-end RNA-seq quantification and analysis",
            author_user=self.user,
            author_org=self.org,
            repository_url="https://github.com/omixflow/rnaseq-de",
            workflow_format=WorkflowFormat.NEXTFLOW,
            license="MIT",
            topics=["RNA-seq", "Transcriptomics"],
        )
        self.assertEqual(str(workflow), "RNA-seq Differential Expression [Nextflow DSL2]")

        # 2. Create Workflow Version
        version = WorkflowVersion.objects.create(
            workflow=workflow,
            version_tag="v1.0.0",
            commit_sha="a1b2c3d4e5f67890",
            is_latest=True,
        )

        # 3. Create Parent Subworkflow (e.g. READ_PREPROCESSING)
        subworkflow_qc = Subworkflow.objects.create(
            workflow_version=version,
            name="READ_PREPROCESSING",
            slug="read-preprocessing",
            description="Quality control and trimming",
            order_index=1,
        )

        # 4. Create Nested Child Subworkflow (e.g. ADAPTER_TRIMMING inside QC)
        subworkflow_trimming = Subworkflow.objects.create(
            workflow_version=version,
            parent_subworkflow=subworkflow_qc,
            name="ADAPTER_TRIMMING",
            slug="adapter-trimming",
            description="Nested trimming subworkflow",
            order_index=2,
        )
        self.assertEqual(
            str(subworkflow_trimming), "READ_PREPROCESSING -> ADAPTER_TRIMMING"
        )

        # 5. Create Component (FASTQC Process inside READ_PREPROCESSING)
        fastqc_comp = Component.objects.create(
            workflow_version=version,
            subworkflow=subworkflow_qc,
            name="FASTQC",
            slug="fastqc",
            tool_name="fastqc",
            tool_version="0.12.1",
            container_image="quay.io/biocontainers/fastqc:0.12.1--hdfd78af_0",
            directives={"cpus": 2, "memory": "4.GB", "time": "1.h"},
            script_interpreter="bash",
            script_template="fastqc -q -t ${task.cpus} ${reads}",
            order_index=1,
        )

        # 6. Create Component (BWA_MEM2 Process directly at Workflow level)
        align_comp = Component.objects.create(
            workflow_version=version,
            subworkflow=None,  # top-level component
            name="BWA_MEM2_ALIGN",
            slug="bwa-mem2-align",
            tool_name="bwa-mem2",
            tool_version="2.2.1",
            container_image="quay.io/biocontainers/bwa-mem2:2.2.1--hd03093a_5",
            directives={"cpus": 8, "memory": "32.GB", "time": "6.h"},
            script_interpreter="bash",
            script_template="bwa-mem2 mem -t ${task.cpus} ${ref_fa} ${reads} | samtools sort -o sorted.bam",
            order_index=2,
        )

        # 7. Create Atomic Subcomponents for Alignment (Pre-hook, Main Invocation, Post-index)
        sub_pre = Subcomponent.objects.create(
            component=align_comp,
            name="Validate Reference Index",
            step_type=StepType.PRE_HOOK,
            command_snippet="test -f ${ref_fa}.bwt.2bit.64 || bwa-mem2 index ${ref_fa}",
            order_index=1,
        )
        sub_main = Subcomponent.objects.create(
            component=align_comp,
            name="Run Alignment & Sort",
            step_type=StepType.MAIN_COMMAND,
            command_snippet="bwa-mem2 mem -t ${task.cpus} ${ref_fa} ${reads} | samtools sort -o sorted.bam",
            order_index=2,
        )
        sub_post = Subcomponent.objects.create(
            component=align_comp,
            name="Index Sorted BAM",
            step_type=StepType.POST_HOOK,
            command_snippet="samtools index sorted.bam",
            order_index=3,
        )
        self.assertEqual(align_comp.subcomponents.count(), 3)

        # 8. Create Ports and Connections (DAG Edges)
        out_port_qc = ChannelPort.objects.create(
            name="trimmed_reads",
            port_type=PortType.OUTPUT,
            data_type=PortDataType.FILE,
            file_pattern="*_trimmed.fastq.gz",
            component=fastqc_comp,
        )
        in_port_align = ChannelPort.objects.create(
            name="reads_in",
            port_type=PortType.INPUT,
            data_type=PortDataType.FILE,
            component=align_comp,
        )
        edge = ChannelConnection.objects.create(
            source_port=out_port_qc,
            target_port=in_port_align,
            transformation_expression=".collect()",
        )
        self.assertEqual(str(edge), "trimmed_reads -> reads_in")

        # 9. Test Execution Layer (WorkflowRun -> SubworkflowRun -> ComponentRun -> SubcomponentRun)
        workspace = Workspace.objects.create(
            name="Colon Cancer Cohort",
            slug="colon-cancer-cohort",
            owner_user=self.user,
        )
        dataset = WorkspaceDataset.objects.create(
            workspace=workspace,
            name="Sample_01_R1.fastq.gz",
            format=DatasetFormat.FASTQ,
            storage_uri="s3://omixflow-datasets/samples/01_R1.fastq.gz",
            file_size_bytes=104857600,
        )

        run = WorkflowRun.objects.create(
            workflow_version=version,
            user=self.user,
            workspace=workspace,
            run_name="Cohort_Patient10_Run",
            status=RunStatus.RUNNING,
            runner_backend=RunnerBackend.LOCAL_DOCKER,
            submitted_parameters={"reads": dataset.storage_uri, "genome": "GRCh38"},
        )

        sub_run = SubworkflowRun.objects.create(
            workflow_run=run,
            subworkflow=subworkflow_qc,
            status=RunStatus.RUNNING,
        )

        comp_run = ComponentRun.objects.create(
            workflow_run=run,
            subworkflow_run=sub_run,
            component=fastqc_comp,
            status=RunStatus.RUNNING,
            peak_cpu_percent=195.4,
            peak_memory_mb=1024.0,
        )

        step_run = SubcomponentRun.objects.create(
            component_run=comp_run,
            subcomponent=sub_main,
            status=RunStatus.RUNNING,
        )

        self.assertEqual(run.subworkflow_runs.count(), 1)
        self.assertEqual(run.component_runs.count(), 1)
        self.assertEqual(comp_run.subcomponent_runs.count(), 1)

        # 10. Social & Process-Level Discussions
        thread = DiscussionThread.objects.create(
            component=fastqc_comp,
            title="Optimal memory settings for FastQC in containerized runs",
        )
        comment = DiscussionComment.objects.create(
            thread=thread,
            author=self.user,
            content_markdown="Recommend allocating at least 4GB RAM when processing high-depth paired-end reads.",
            highlighted_by_author=True,
        )
        self.assertTrue(comment.highlighted_by_author)

        # 11. Peer Review
        review = PipelineReview.objects.create(
            workflow=workflow,
            reviewer=self.user,
            rating=5,
            reproducibility_score=5,
            documentation_score=4,
            tested_environment="Docker 27.0, Nextflow 24.04",
            review_text="Excellent reproducibility and clear channel architecture.",
        )
        self.assertEqual(workflow.reviews.count(), 1)
