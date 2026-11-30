from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model

User = get_user_model()


class AdminUserManageTest(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="admin@example.com", password="AdminPwd!123"
        )
        self.target = User.objects.create_user(
            email="target@example.com", password="TargetPwd!1", is_active=True
        )
        self.non_admin = User.objects.create_user(
            email="plain@example.com", password="PlainPwd!1", is_active=True
        )

    def test_admin_can_suspend_user(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse("admin_manage_user", kwargs={"user_id": self.target.id})
        resp = self.client.patch(url, {"is_active": False}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.target.refresh_from_db()
        self.assertFalse(self.target.is_active)

    def test_non_admin_forbidden(self):
        self.client.force_authenticate(user=self.non_admin)
        url = reverse("admin_manage_user", kwargs={"user_id": self.target.id})
        resp = self.client.patch(url, {"is_active": False}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
        self.target.refresh_from_db()
        self.assertTrue(self.target.is_active)


class RevokeAdminTest(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="superadmin@example.com", password="AdminPwd!123"
        )
        self.other_admin = User.objects.create_user(
            email="otheradmin@example.com",
            password="OtherPwd!1",
            is_active=True,
            is_admin=True,
            is_staff=True,
        )

    def test_revoke_admin_keeps_account(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse("admin_revoke_admin", kwargs={"user_id": self.other_admin.id})
        resp = self.client.post(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.other_admin.refresh_from_db()
        self.assertFalse(self.other_admin.is_admin)
        self.assertFalse(self.other_admin.is_staff)
        # account still exists / active
        self.assertTrue(self.other_admin.is_active)

    def test_revoke_admin_requires_admin(self):
        self.client.force_authenticate(user=self.other_admin)
        # downgrade so the caller is a plain user
        self.other_admin.is_admin = False
        self.other_admin.is_staff = False
        self.other_admin.save()
        url = reverse("admin_revoke_admin", kwargs={"user_id": self.admin.id})
        resp = self.client.post(url)
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
