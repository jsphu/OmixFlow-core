"""Management command to create Admin and Standard Researcher test accounts for OmixFlowHub."""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from apps.accounts.models import Organization, OrganizationMembership, UserProfile


class Command(BaseCommand):
    help = "Creates admin and standard user accounts for testing OmixFlowHub."

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Initializing OmixFlowHub test accounts..."))

        # 1. Admin Account
        admin_username = "admin"
        admin_email = "admin@omixflow.org"
        admin_password = "AdminPass123!"

        admin_user, created_admin = User.objects.get_or_create(
            username=admin_username,
            defaults={
                "email": admin_email,
                "first_name": "OmixFlow",
                "last_name": "Administrator",
                "is_staff": True,
                "is_superuser": True,
                "is_active": True,
            },
        )
        admin_user.set_password(admin_password)
        admin_user.is_staff = True
        admin_user.is_superuser = True
        admin_user.is_active = True
        admin_user.save()

        admin_org, _ = Organization.objects.get_or_create(
            slug="omixflow-core",
            defaults={
                "name": "OmixFlow Core Consortium",
                "description": "The open core consortium orchestrating scientific pipeline federation.",
                "website_url": "https://omixflow.org",
                "is_verified": True,
            },
        )

        admin_profile, _ = UserProfile.objects.update_or_create(
            user=admin_user,
            defaults={
                "orcid_id": "0000-0001-9876-5432",
                "github_username": "omixflow-admin",
                "institution": "OmixFlow Core Consortium",
                "department": "Computational Biology & Platforms",
                "bio": "Lead Administrator & Platform Engineer for OmixFlow Hub. Oversees workflow federation and cloud execution pipelines.",
                "avatar_url": "https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=256&q=80",
                "website_url": "https://omixflow.org",
                "research_topics": [
                    "Pipeline Engineering",
                    "HPC Workflows",
                    "Multi-Omics",
                    "Reproducibility",
                ],
                "is_verified_researcher": True,
            },
        )

        OrganizationMembership.objects.update_or_create(
            organization=admin_org,
            user=admin_user,
            defaults={
                "role": OrganizationMembership.Role.OWNER,
                "title": "Principal Consortium Director",
            },
        )

        # 2. Standard Researcher Account
        user_username = "researcher"
        user_email = "researcher@omixflow.org"
        user_password = "SciencePass123!"

        norm_user, created_user = User.objects.get_or_create(
            username=user_username,
            defaults={
                "email": user_email,
                "first_name": "Elena",
                "last_name": "Rostova",
                "is_staff": False,
                "is_superuser": False,
                "is_active": True,
            },
        )
        norm_user.set_password(user_password)
        norm_user.is_staff = False
        norm_user.is_superuser = False
        norm_user.is_active = True
        norm_user.save()

        research_org, _ = Organization.objects.get_or_create(
            slug="broad-institute",
            defaults={
                "name": "Broad Institute of MIT and Harvard",
                "description": "Genomics and biomedical research community accelerating biological discovery.",
                "website_url": "https://www.broadinstitute.org",
                "is_verified": True,
            },
        )

        norm_profile, _ = UserProfile.objects.update_or_create(
            user=norm_user,
            defaults={
                "orcid_id": "0000-0003-4567-8910",
                "github_username": "elena-rostova",
                "gitlab_username": "erostova-bio",
                "institution": "Broad Institute of MIT and Harvard",
                "department": "Medical and Population Genetics",
                "bio": "Computational biologist focusing on single-cell RNA-seq and somatic variant calling pipelines.",
                "avatar_url": "https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?auto=format&fit=crop&w=256&q=80",
                "website_url": "https://broadinstitute.org/~erostova",
                "research_topics": [
                    "scRNA-seq",
                    "Variant Calling",
                    "Transcriptomics",
                    "Spatial Biology",
                ],
                "is_verified_researcher": True,
            },
        )

        OrganizationMembership.objects.update_or_create(
            organization=research_org,
            user=norm_user,
            defaults={
                "role": OrganizationMembership.Role.MEMBER,
                "title": "Senior Computational Biologist",
            },
        )

        self.stdout.write(self.style.SUCCESS("Successfully created/updated OmixFlow test accounts:"))
        self.stdout.write(self.style.SUCCESS("  [Admin]      username: admin      | password: AdminPass123!   (Superuser / Staff)"))
        self.stdout.write(self.style.SUCCESS("  [Researcher] username: researcher | password: SciencePass123! (Standard User)"))
