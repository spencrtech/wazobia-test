from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model

from .utils import generate_email_token

User = get_user_model()

EMAIL = "invitee@example.com"


def _token(**override):
    payload = dict(
        email=EMAIL,
        first_name="Chidi",
        last_name="Okoro",
        is_staff=True,
        is_admin=False,
        is_superuser=False,
        bypassed_existed_user=False,
    )
    payload.update(override)
    return generate_email_token(**payload)


class InviteSetPasswordFlowTest(APITestCase):
    def setUp(self):
        self.url = reverse("token_email_verify")

    def test_get_validates_without_creating_account(self):
        resp = self.client.get(self.url, {"token": _token()})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["data"]["email"], EMAIL)
        self.assertEqual(resp.data["data"]["first_name"], "Chidi")
        # No account is created just by validating the invite.
        self.assertFalse(User.objects.filter(email=EMAIL).exists())

    def test_post_sets_password_and_activates_with_invited_name(self):
        resp = self.client.post(
            self.url, {"token": _token(), "password": "ChidiPass123!"}, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email=EMAIL)
        self.assertTrue(user.is_active)
        self.assertEqual(user.first_name, "Chidi")
        self.assertEqual(user.last_name, "Okoro")
        self.assertTrue(user.check_password("ChidiPass123!"))

    def test_invite_cannot_be_reused(self):
        token = _token()
        self.client.post(self.url, {"token": token, "password": "ChidiPass123!"}, format="json")
        again = self.client.post(
            self.url, {"token": token, "password": "Another123!"}, format="json"
        )
        self.assertEqual(again.status_code, status.HTTP_400_BAD_REQUEST)

    def test_weak_password_rejected(self):
        resp = self.client.post(
            self.url, {"token": _token(), "password": "123"}, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(User.objects.filter(email=EMAIL).exists())

    def test_invalid_token_rejected(self):
        resp = self.client.get(self.url, {"token": "not-a-real-token"})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
