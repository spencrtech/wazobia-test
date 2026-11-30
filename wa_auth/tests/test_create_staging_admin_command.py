import os
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase


class CreateStagingAdminCommandTest(TestCase):
    @patch.dict(os.environ, {"STAGING": "1"})
    @patch("wa_auth.management.commands.create_staging_admin.getpass.getpass")
    def test_creates_admin_with_app_and_django_permissions(self, prompt):
        prompt.side_effect = ["StagingAdmin!2026", "StagingAdmin!2026"]

        call_command("create_staging_admin", email="admin@example.com")

        user = get_user_model().objects.get(email="admin@example.com")
        self.assertTrue(user.check_password("StagingAdmin!2026"))
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_admin)
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_student)
        self.assertEqual(user.role, "admin")
        self.assertTrue(user.user_roles.filter(name="admin").exists())

    @patch.dict(os.environ, {"STAGING": "0"})
    def test_refuses_to_run_outside_staging(self):
        with self.assertRaises(CommandError):
            call_command("create_staging_admin", email="admin@example.com")
        self.assertFalse(get_user_model().objects.filter(email="admin@example.com").exists())
