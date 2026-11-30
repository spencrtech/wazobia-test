from django.utils import timezone
from uuid import uuid4
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from wa_auth.models import CustomUser, VerificationCode


class ActivateUserTest(APITestCase):
    def setUp(self):
        self.url = reverse("activate_user")
        self.user = CustomUser.objects.create_user(
            email="testuser@example.com", password="password123", is_active=False
        )
        self.verification_code = VerificationCode.generate_code()
        self.verification_code.save()
        self.valid_code = self.verification_code.code
        self.invalid_code = "123456"

    def test_activate_user_valid_code(self):
        # Use a valid verification code and user_id
        response = self.client.get(self.url, {"code": self.valid_code, "user_id": self.user.id})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_active)

    def test_activate_user_invalid_code(self):
        """Test activation with an invalid verification code."""
        response = self.client.get(
            self.url, {"code": self.invalid_code, "user_id": str(self.user.id)}  # Invalid code  # Valid user ID
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["message"], "The code you entered is not valid")

    def test_activate_user_invalid_user(self):
        # Use a valid verification code but a non-existent user
        response = self.client.get(self.url, {"code": self.valid_code, "user_id": str(uuid4())})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_activate_user_expired_code(self):
        # Generate a valid verification code and then manually set it to be expired
        verification_code = VerificationCode.generate_code()
        verification_code.created_at = timezone.now() - timezone.timedelta(hours=2)  # Set to 2 hours ago
        verification_code.save()

        response = self.client.get(self.url, {"code": verification_code.code, "user_id": self.user.id})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)
