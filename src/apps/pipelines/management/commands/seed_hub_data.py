"""Django management command to seed realistic bioinformatics data for OmixFlow Hub."""

from django.core.management.base import BaseCommand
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
    WorkflowParameter,
    WorkflowFormat,
    PortType,
    PortDataType,
    StepType,
)
from apps.social.models import Post, DiscussionThread, DiscussionComment, PipelineReview, Conference
from apps.workspaces.models import Workspace, WorkspaceDataset, WorkspaceSnippet, DatasetFormat


class Command(BaseCommand):
    help = "Populate OmixFlow database with realistic bioinformatics workflows, social feed, and conferences"

    def handle(self, *args, **options):
        self.stdout.write("Seeding OmixFlow Hub data...")

        # 1. Organizations
        broad, _ = Organization.objects.get_or_create(
            slug="broad-institute",
            defaults={
                "name": "Broad Institute of MIT and Harvard",
                "website_url": "https://www.broadinstitute.org",
                "description": "Genomic medicine and computational biology research institute.",
                "is_verified": True,
            },
        )
        sanger, _ = Organization.objects.get_or_create(
            slug="wellcome-sanger",
            defaults={
                "name": "Wellcome Sanger Institute",
                "website_url": "https://www.sanger.ac.uk",
                "description": "Leader in genome sequencing and biological research.",
                "is_verified": True,
            },
        )

        # 2. Scientists / Users
        taylor, created = User.objects.get_or_create(
            username="james_taylor",
            defaults={"email": "jtaylor@broadinstitute.org", "first_name": "James", "last_name": "Taylor"},
        )
        if created:
            taylor.set_password("science123")
            taylor.save()
            UserProfile.objects.create(
                user=taylor,
                orcid_id="0000-0002-1825-0097",
                github_username="jtaylor-broad",
                institution="Broad Institute",
                bio="Computational biologist focusing on high-throughput sequencing and variant discovery.",
                research_topics=["Genomics", "Variant Calling", "Nextflow"],
                is_verified_researcher=True,
            )
            OrganizationMembership.objects.create(
                organization=broad, user=taylor, role=OrganizationMembership.Role.MAINTAINER
            )

        maria, created = User.objects.get_or_create(
            username="maria_garcia",
            defaults={"email": "mgarcia@sanger.ac.uk", "first_name": "Maria", "last_name": "Garcia"},
        )
        if created:
            maria.set_password("science123")
            maria.save()
            UserProfile.objects.create(
                user=maria,
                orcid_id="0000-0001-6543-9876",
                github_username="mgarcia-sanger",
                institution="Wellcome Sanger Institute",
                bio="Single-cell transcriptomics and spatial biology pipeline developer.",
                research_topics=["scRNA-seq", "Spatial Transcriptomics", "Python"],
                is_verified_researcher=True,
            )
            OrganizationMembership.objects.create(
                organization=sanger, user=maria, role=OrganizationMembership.Role.MAINTAINER
            )

        # 3. Workflows
        rnaseq, _ = Workflow.objects.get_or_create(
            slug="nf-core-rnaseq",
            defaults={
                "name": "nf-core/rnaseq",
                "description": "RNA sequencing analysis pipeline using STAR, Salmon, FastQC, and DESeq2.",
                "workflow_format": WorkflowFormat.NEXTFLOW,
                "repository_url": "https://github.com/nf-core/rnaseq",
                "default_branch": "master",
                "license": "MIT",
                "zenodo_doi": "10.5281/zenodo.1400710",
                "topics": ["RNA-seq", "Gene Expression", "Salmon", "STAR", "Quality Control"],
                "stars_count": 248,
                "forks_count": 92,
                "is_featured": True,
                "author_user": maria,
                "author_org": sanger,
            },
        )
        v_rnaseq, _ = WorkflowVersion.objects.get_or_create(
            workflow=rnaseq,
            version_tag="3.14.0",
            defaults={
                "commit_sha": "f8a9e1d2c3b4",
                "is_latest": True,
                "canvas_layout": {
                    "nodes": [
                        {"id": "qc", "type": "process", "data": {"label": "FASTQC"}, "position": {"x": 50, "y": 100}},
                        {"id": "align", "type": "process", "data": {"label": "STAR_ALIGN"}, "position": {"x": 250, "y": 100}},
                        {"id": "quant", "type": "process", "data": {"label": "SALMON_QUANT"}, "position": {"x": 450, "y": 100}},
                    ],
                    "edges": [
                        {"id": "e1-2", "source": "qc", "target": "align"},
                        {"id": "e2-3", "source": "align", "target": "quant"},
                    ],
                },
                "readme_markdown": "# nf-core/rnaseq\n\nRNA-seq processing pipeline using STAR, Salmon and DESeq2.",
            },
        )

        gatk_wf, _ = Workflow.objects.get_or_create(
            slug="gatk4-germline-snps-indels",
            defaults={
                "name": "GATK4 Germline SNPs & Indels",
                "description": "Best Practices pipeline for germline short variant discovery from WGS/WES.",
                "workflow_format": WorkflowFormat.NEXTFLOW,
                "repository_url": "https://github.com/broadinstitute/gatk-workflows",
                "license": "BSD-3-Clause",
                "zenodo_doi": "10.5281/zenodo.4312044",
                "topics": ["WGS", "WES", "Variant Calling", "GATK4", "HaplotypeCaller"],
                "stars_count": 312,
                "forks_count": 140,
                "is_featured": True,
                "author_user": taylor,
                "author_org": broad,
            },
        )
        v_gatk, _ = WorkflowVersion.objects.get_or_create(
            workflow=gatk_wf,
            version_tag="4.5.0",
            defaults={
                "commit_sha": "bc431a29f801",
                "is_latest": True,
                "canvas_layout": {
                    "nodes": [
                        {"id": "bwa", "type": "process", "data": {"label": "BWA_MEM2"}, "position": {"x": 50, "y": 150}},
                        {"id": "sort", "type": "process", "data": {"label": "SAMTOOLS_SORT"}, "position": {"x": 250, "y": 150}},
                        {"id": "haplo", "type": "process", "data": {"label": "GATK_HAPLOTYPECALLER"}, "position": {"x": 450, "y": 150}},
                    ],
                    "edges": [
                        {"id": "e1", "source": "bwa", "target": "sort"},
                        {"id": "e2", "source": "sort", "target": "haplo"},
                    ],
                },
            },
        )

        # 4. Components & Subcomponents for GATK workflow
        haplo_comp, _ = Component.objects.get_or_create(
            workflow_version=v_gatk,
            name="GATK_HAPLOTYPECALLER",
            defaults={
                "slug": "gatk-haplotypecaller",
                "description": "Call germline SNPs and indels via local re-assembly of haplotypes.",
                "tool_name": "gatk4",
                "tool_version": "4.5.0.0",
                "container_image": "broadinstitute/gatk:4.5.0.0",
                "directives": {"cpus": 4, "memory": "16.GB", "time": "8.h"},
                "script_interpreter": "bash",
                "script_template": "gatk --java-options \"-Xmx14g\" HaplotypeCaller -R ${ref} -I ${bam} -O ${sample}.vcf.gz",
                "order_index": 3,
            },
        )
        Subcomponent.objects.get_or_create(
            component=haplo_comp,
            name="Verify BAM Index",
            defaults={
                "step_type": StepType.PRE_HOOK,
                "command_snippet": "test -f ${bam}.bai || samtools index ${bam}",
                "order_index": 1,
            },
        )
        Subcomponent.objects.get_or_create(
            component=haplo_comp,
            name="Invoke HaplotypeCaller",
            defaults={
                "step_type": StepType.MAIN_COMMAND,
                "command_snippet": "gatk HaplotypeCaller -R ${ref} -I ${bam} -O output.vcf.gz",
                "order_index": 2,
            },
        )

        # 5. Social Feed Posts
        post1, _ = Post.objects.get_or_create(
            title="Nextflow 24.04 + GATK 4.5.0 Benchmark on 1,000 WGS Samples",
            defaults={
                "author": taylor,
                "body_markdown": (
                    "We completed a 1,000 deep-coverage WGS benchmark using our updated GATK4 pipeline. "
                    "By replacing BWA-MEM with BWA-MEM2 and leveraging AWS Graviton3 instances, we achieved a "
                    "**34% reduction in compute cost** with zero discordance in variant calls ($$ R^2 > 0.999 $$)."
                ),
                "linked_workflow": gatk_wf,
                "paper_doi": "10.1038/s41587-020-0439-x",
                "tags": ["benchmarking", "GATK4", "WGS", "Nextflow"],
            },
        )
        post1.likes.add(maria)

        # 6. Process-Level Peer Review Discussion
        thread, _ = DiscussionThread.objects.get_or_create(
            component=haplo_comp,
            defaults={"title": "HaplotypeCaller Xmx memory tuning for exome vs WGS"},
        )
        DiscussionComment.objects.get_or_create(
            thread=thread,
            author=maria,
            defaults={
                "content_markdown": "In our experience, reserving 2GB overhead for JVM off-heap native memory prevents container exit code 137.",
                "highlighted_by_author": True,
            },
        )

        # 7. Pipeline Reviews
        PipelineReview.objects.get_or_create(
            workflow=gatk_wf,
            reviewer=maria,
            defaults={
                "rating": 5,
                "reproducibility_score": 5,
                "documentation_score": 5,
                "tested_environment": "Singularity 3.8.7 on Slurm HPC",
                "review_text": "Rock-solid container definitions and well-tested Nextflow DSL2 modules.",
            },
        )

        # 8. Upcoming Conferences
        Conference.objects.get_or_create(
            acronym="ISMB 2027",
            defaults={
                "title": "35th Conference on Intelligent Systems for Molecular Biology",
                "website_url": "https://www.iscb.org/ismb2027",
                "location": "Geneva, Switzerland",
                "start_date": "2027-07-11",
                "end_date": "2027-07-15",
                "abstract_deadline": "2027-01-28",
                "topics": ["Bioinformatics", "Machine Learning", "Workflows", "Genomics"],
            },
        )
        Conference.objects.get_or_create(
            acronym="BOSC 2027",
            defaults={
                "title": "Bioinformatics Open Source Conference",
                "website_url": "https://www.open-bio.org/events/bosc/",
                "location": "Geneva, Switzerland",
                "start_date": "2027-07-16",
                "end_date": "2027-07-17",
                "abstract_deadline": "2027-03-01",
                "topics": ["Open Source", "Nextflow", "Galaxy", "Snakemake", "Standards"],
            },
        )

        # 9. Workspace & Datasets
        ws, _ = Workspace.objects.get_or_create(
            slug="pan-cancer-wes-cohort",
            defaults={
                "name": "Pan-Cancer WES Cohort",
                "description": "Shared project workspace for somatic mutation detection across 200 tumor-normal pairs.",
                "owner_user": taylor,
                "owner_org": broad,
                "is_private": False,
            },
        )
        WorkspaceDataset.objects.get_or_create(
            workspace=ws,
            name="NA12878_NIST_GIAB_WES.bam",
            defaults={
                "description": "Genome in a Bottle reference standard sample",
                "format": DatasetFormat.BAM,
                "storage_uri": "s3://omixflow-public-benchmarks/giab/NA12878_WES.bam",
                "file_size_bytes": 4831838208,
            },
        )
        WorkspaceSnippet.objects.get_or_create(
            workspace=ws,
            title="Check VCF Ts/Tv Ratio",
            defaults={
                "language": "bash",
                "code": "bcftools stats input.vcf.gz | grep 'TSTV' | awk '{print $NF}'",
                "description": "Quickly verify transition/transversion ratio for whole exome quality assessment.",
            },
        )

        self.stdout.write(self.style.SUCCESS("Successfully seeded OmixFlow Hub data!"))
