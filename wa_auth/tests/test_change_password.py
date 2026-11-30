from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model

User = get_user_model()


class ChangePasswordTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="cp@example.com", password="OldPwd!2345", is_active=True
        )
        self.client.force_authenticate(user=self.user)
        self.url = reverse("change_password")

    def test_change_password_success(self):
        resp = self.client.post(
            self.url,
            {"current_password": "OldPwd!2345", "new_password": "NewPwd!6789"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewPwd!6789"))

    def test_change_password_wrong_current(self):
        resp = self.client.post(
            self.url,
            {"current_password": "WrongPwd!1", "new_password": "NewPwd!6789"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("OldPwd!2345"))

    def test_change_password_requires_auth(self):
        self.client.force_authenticate(user=None)
        resp = self.client.post(
            self.url,
            {"current_password": "OldPwd!2345", "new_password": "NewPwd!6789"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_no_token_in_query_string_needed(self):
        # Regression guard: the authenticated flow uses the Bearer header only,
        # never a ?token= access token in the URL.
        resp = self.client.post(
            self.url,
            {"current_password": "OldPwd!2345", "new_password": "NewPwd!6789"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
