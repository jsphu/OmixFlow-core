"""Integration tests for OmixFlow Hub REST API endpoints.

Tests end-to-end functionality for Feed, Discover Registry, DAG endpoints,
process-level discussions, workspaces, reviews, and conferences.
"""

from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth.models import User
from apps.accounts.models import Organization, UserProfile
from apps.pipelines.models import (
    Workflow,
    WorkflowVersion,
    Component,
    Subcomponent,
    ChannelPort,
    PortType,
    PortDataType,
    WorkflowFormat,
)
from apps.social.models import Post, DiscussionThread, Conference
from apps.workspaces.models import Workspace, DatasetFormat


class OmixFlowHubAPITests(APITestCase):
    """End-to-end test suite for OmixFlow Hub REST API."""

    def setUp(self) -> None:
        self.user = User.objects.create_user(
            username="dr_bioinfo", email="bioinfo@harvard.edu", password="password123"
        )
        self.profile = UserProfile.objects.create(
            user=self.user,
            orcid_id="0000-0003-9876-5432",
            institution="Harvard Medical School",
            research_topics=["Epigenomics", "ChIP-seq"],
        )
        self.org = Organization.objects.create(
            name="Broad Institute",
            slug="broad-institute",
            website_url="https://www.broadinstitute.org",
            is_verified=True,
        )

        # Setup sample workflow
        self.workflow = Workflow.objects.create(
            name="ChIP-seq Peak Caller",
            slug="chipseq-peak-caller",
            description="MACS3 and Bowtie2 pipeline for transcription factor ChIP-seq",
            workflow_format=WorkflowFormat.NEXTFLOW,
            author_user=self.user,
            author_org=self.org,
            repository_url="https://github.com/omixflow/chipseq",
            topics=["ChIP-seq", "Epigenomics", "MACS3"],
            stars_count=15,
        )
        self.version = WorkflowVersion.objects.create(
            workflow=self.workflow,
            version_tag="v1.0.0",
            canvas_layout={"nodes": [{"id": "1", "data": {"label": "Bowtie2"}}], "edges": []},
            is_latest=True,
        )
        self.component = Component.objects.create(
            workflow_version=self.version,
            name="MACS3_CALLPEAK",
            slug="macs3-callpeak",
            tool_name="macs3",
            tool_version="3.0.1",
            container_image="quay.io/biocontainers/macs3:3.0.1--py310h0db86a2_0",
            script_template="macs3 callpeak -t ${treatment} -c ${control} -n ${sample}",
            directives={"cpus": 4, "memory": "16.GB"},
        )
        ChannelPort.objects.create(
            name="peaks_bed",
            port_type=PortType.OUTPUT,
            data_type=PortDataType.FILE,
            file_pattern="*.narrowPeak",
            component=self.component,
        )

    # --------------------------------------------------------------------------
    # 1. DISCOVER & PIPELINE REGISTRY ENDPOINTS
    # --------------------------------------------------------------------------

    def test_list_workflows(self) -> None:
        """GET /api/v1/workflows/ lists pipelines with search and filters."""
        res = self.client.get("/api/v1/workflows/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 1)
        self.assertEqual(res.data["results"][0]["name"], "ChIP-seq Peak Caller")
        self.assertEqual(res.data["results"][0]["latest_version_tag"], "v1.0.0")

    def test_filter_workflows_by_topic_and_search(self) -> None:
        """Tests ?topic= and ?q= query filtering."""
        # Match
        res = self.client.get("/api/v1/workflows/?topic=ChIP-seq")
        self.assertEqual(res.data["count"], 1)

        # No match
        res2 = self.client.get("/api/v1/workflows/?topic=Metabolomics")
        self.assertEqual(res2.data["count"], 0)

        # Search query
        res3 = self.client.get("/api/v1/workflows/?q=Bowtie2")
        self.assertEqual(res3.data["count"], 1)

    def test_get_workflow_detail(self) -> None:
        """GET /api/v1/workflows/<slug>/ returns comprehensive workflow details."""
        res = self.client.get(f"/api/v1/workflows/{self.workflow.slug}/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["slug"], "chipseq-peak-caller")
        self.assertEqual(res.data["author_org"]["name"], "Broad Institute")
        self.assertIsNotNone(res.data["latest_version"])

    def test_star_workflow(self) -> None:
        """POST /api/v1/workflows/<slug>/star/ increments star count."""
        res = self.client.post(f"/api/v1/workflows/{self.workflow.slug}/star/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["stars_count"], 16)

    def test_get_workflow_dag_layout(self) -> None:
        """GET /api/v1/workflows/<slug>/dag/ returns ReactFlow graph data."""
        res = self.client.get(f"/api/v1/workflows/{self.workflow.slug}/dag/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["workflow_name"], "ChIP-seq Peak Caller")
        self.assertIn("canvas_layout", res.data)
        self.assertEqual(len(res.data["components"]), 1)
        self.assertEqual(res.data["components"][0]["name"], "MACS3_CALLPEAK")

    def test_get_component_deep_dive(self) -> None:
        """GET /api/v1/components/<id>/ returns detailed process data (Discover:Item:Item)."""
        res = self.client.get(f"/api/v1/components/{self.component.id}/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["tool_name"], "macs3")
        self.assertEqual(len(res.data["ports"]), 1)
        self.assertEqual(res.data["ports"][0]["name"], "peaks_bed")

    # --------------------------------------------------------------------------
    # 2. SCIENTIFIC FEED & DISCUSSIONS ENDPOINTS
    # --------------------------------------------------------------------------

    def test_create_and_list_feed_posts(self) -> None:
        """Tests publishing scientific posts and viewing the feed."""
        post_data = {
            "title": "Benchmarking MACS3 vs Genrich",
            "body_markdown": "We evaluated peak calling reproducibility across 50 replicates.",
            "linked_workflow": str(self.workflow.id),
            "paper_doi": "10.1038/s41587-020-0439-x",
            "tags": ["benchmarking", "ChIP-seq"],
        }
        create_res = self.client.post("/api/v1/posts/", post_data, format="json")
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        post_id = create_res.data["id"]

        # Like the post
        like_res = self.client.post(f"/api/v1/posts/{post_id}/like/")
        self.assertEqual(like_res.status_code, status.HTTP_200_OK)
        self.assertTrue(like_res.data["liked"])

        # Comment on the post
        comment_res = self.client.post(
            f"/api/v1/posts/{post_id}/comments/",
            {"content_markdown": "Did you test with ATAC-seq data as well?"},
            format="json",
        )
        self.assertEqual(comment_res.status_code, status.HTTP_201_CREATED)

        # List comments
        list_comments = self.client.get(f"/api/v1/posts/{post_id}/comments/")
        self.assertEqual(len(list_comments.data), 1)

    def test_process_level_discussion_thread(self) -> None:
        """Tests process-level peer review thread for an individual Component."""
        # 1. Get/create thread for Component
        thread_res = self.client.post(
            "/api/v1/discussions/for_component/",
            {"component_id": str(self.component.id)},
            format="json",
        )
        self.assertEqual(thread_res.status_code, status.HTTP_200_OK)
        thread_id = thread_res.data["id"]

        # 2. Add peer review comment to process
        add_comment_res = self.client.post(
            f"/api/v1/discussions/{thread_id}/add_comment/",
            {"content_markdown": "Note: MACS3 requires minimum p-value threshold 0.05 for narrow peaks."},
            format="json",
        )
        self.assertEqual(add_comment_res.status_code, status.HTTP_201_CREATED)

        # 3. Retrieve thread details
        get_thread = self.client.get(f"/api/v1/discussions/{thread_id}/")
        self.assertEqual(get_thread.data["total_comments"], 1)

    def test_submit_pipeline_review(self) -> None:
        """Tests submitting quantitative reproducibility review."""
        review_data = {
            "workflow": str(self.workflow.id),
            "rating": 5,
            "reproducibility_score": 5,
            "documentation_score": 4,
            "tested_environment": "Ubuntu 24.04, Docker 27.0",
            "review_text": "Successfully reproduced all test peak calls on human chromosome 21.",
        }
        res = self.client.post("/api/v1/reviews/", review_data, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    # --------------------------------------------------------------------------
    # 3. CONFERENCES ENDPOINT
    # --------------------------------------------------------------------------

    def test_conferences_radar(self) -> None:
        """GET /api/v1/conferences/ returns upcoming bioinformatics conferences."""
        Conference.objects.create(
            title="Bioinformatics Open Source Conference",
            acronym="BOSC 2027",
            website_url="https://www.open-bio.org/events/bosc-2027/",
            location="Montreal, Canada",
            start_date="2027-07-20",
            end_date="2027-07-24",
            abstract_deadline="2027-04-15",
            topics=["Workflows", "Open Source", "Nextflow"],
        )
        res = self.client.get("/api/v1/conferences/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 1)
        self.assertEqual(res.data["results"][0]["acronym"], "BOSC 2027")

    # --------------------------------------------------------------------------
    # 4. WORKSPACE ENDPOINTS
    # --------------------------------------------------------------------------

    def test_workspace_and_datasets_lifecycle(self) -> None:
        """Tests creating research workspace, datasets, and code snippets."""
        ws_res = self.client.post(
            "/api/v1/workspaces/",
            {"name": "Immunology Project", "slug": "immunology-project", "description": "T-cell receptor analysis"},
            format="json",
        )
        self.assertEqual(ws_res.status_code, status.HTTP_201_CREATED)

        # Register dataset in workspace
        dataset_res = self.client.post(
            "/api/v1/workspaces/immunology-project/datasets/",
            {
                "name": "Patient_01_TCR.bam",
                "format": DatasetFormat.BAM,
                "storage_uri": "s3://omixflow-data/immuno/01.bam",
                "file_size_bytes": 524288000,
            },
            format="json",
        )
        self.assertEqual(dataset_res.status_code, status.HTTP_201_CREATED)

        # Add code snippet to workspace
        snippet_res = self.client.post(
            "/api/v1/workspaces/immunology-project/snippets/",
            {
                "title": "Count Read Alignments",
                "language": "bash",
                "code": "samtools view -c -F 4 input.bam",
            },
            format="json",
        )
        self.assertEqual(snippet_res.status_code, status.HTTP_201_CREATED)

        # Verify workspace summary counts
        get_ws = self.client.get("/api/v1/workspaces/immunology-project/")
        self.assertEqual(get_ws.data["datasets_count"], 1)
        self.assertEqual(get_ws.data["snippets_count"], 1)

    # --------------------------------------------------------------------------
    # 5. USER PROFILE ENDPOINT
    # --------------------------------------------------------------------------

    def test_profile_me(self) -> None:
        """GET /api/v1/profiles/me/ returns current user profile or guest representation."""
        res = self.client.get("/api/v1/profiles/me/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("guest", res.data)
