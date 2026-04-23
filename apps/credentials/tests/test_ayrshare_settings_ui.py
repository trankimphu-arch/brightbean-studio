from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.credentials.models import PlatformCredential
from apps.members.models import OrgMembership, WorkspaceMembership
from apps.organizations.models import Organization
from apps.social_accounts.views import _get_configured_platforms
from apps.workspaces.models import Workspace


class AyrshareSettingsViewTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name="BrightBean")
        self.workspace = Workspace.objects.create(organization=self.organization, name="Main Workspace")
        self.user = User.objects.create_user(
            email="admin@example.com",
            password="password123",
            name="Admin User",
            is_staff=True,
            tos_accepted_at=timezone.now(),
            last_workspace_id=self.workspace.id,
        )
        OrgMembership.objects.create(
            user=self.user,
            organization=self.organization,
            org_role=OrgMembership.OrgRole.ADMIN,
        )
        WorkspaceMembership.objects.create(
            user=self.user,
            workspace=self.workspace,
            workspace_role=WorkspaceMembership.WorkspaceRole.OWNER,
        )
        self.client.force_login(self.user)

    def test_credentials_page_renders_ayrshare_settings_section(self):
        response = self.client.get(reverse("credentials:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ayrshare Settings")
        self.assertContains(response, "Ayrshare API Key")

    def test_save_ayrshare_credentials_and_keep_existing_secrets_on_blank_update(self):
        save_url = reverse("credentials:list")

        create_response = self.client.post(
            save_url,
            {
                "save_ayrshare": "1",
                "ayrshare_api_key": "ayr-api-demo",
                "ayrshare_profile_key": "ayr-profile-demo",
            },
        )
        self.assertEqual(create_response.status_code, 302)

        credential = PlatformCredential.objects.get(platform=PlatformCredential.Platform.TIKTOK)
        self.assertEqual(credential.credentials["api_key"], "ayr-api-demo")
        self.assertEqual(credential.credentials["profile_key"], "ayr-profile-demo")
        self.assertTrue(credential.is_configured)

        update_response = self.client.post(
            save_url,
            {
                "save_ayrshare": "1",
                "ayrshare_api_key": "",
                "ayrshare_profile_key": "",
            },
        )
        self.assertEqual(update_response.status_code, 302)

        credential.refresh_from_db()
        self.assertEqual(credential.credentials["api_key"], "ayr-api-demo")
        self.assertEqual(credential.credentials["profile_key"], "ayr-profile-demo")
        self.assertTrue(credential.is_configured)

    def test_tiktok_becomes_configured_platform_after_saving_ayrshare_credentials(self):
        self.client.post(
            reverse("credentials:list"),
            {
                "save_ayrshare": "1",
                "ayrshare_api_key": "ayr-api-demo",
                "ayrshare_profile_key": "",
            },
        )

        configured_platforms = _get_configured_platforms(self.organization.id)
        self.assertIn(PlatformCredential.Platform.TIKTOK, configured_platforms)
