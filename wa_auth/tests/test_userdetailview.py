from django.urls import reverse, reverse_lazy
from uuid import uuid4
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model

User = get_user_model()


class UserDetailViewTest(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(email="testuser@example.com", password="testpassword123", is_active=True)
        self.client.force_authenticate(user=self.user)
        self.url = reverse("user_detail")  # Adjust this to the actual URL name for UserDetailView

    def test_get_user_detail(self):
        """Test retrieving user details with authenticated user."""
        response = self.client.get(self.url, {"user_id": str(self.user.id)})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("data", response.data)
        self.assertEqual(response.data["message"], "User Profile Detail")
        self.assertEqual(response.data["data"]["email"], self.user.email)

    def test_get_user_detail_no_user_id(self):
        """Test retrieving user details without providing user_id (default to logged-in user)."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("detail", str(response.data))
        self.assertIn("Not found", str(response.data))

    def test_get_user_detail_not_found(self):
        """Test retrieving user details with an invalid user_id."""
        response = self.client.get(self.url, {"user_id": str(uuid4())})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("Not found", str(response.data))

    def test_update_user_profile(self):
        """Test updating the authenticated user's profile."""
        update_data = {"first_name": "NewName"}
        response = self.client.put(self.url, update_data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["message"], "profile has been updated")
        self.assertEqual(response.data["data"]["first_name"], "NewName")

    def test_update_user_detail_partial(self):
        """Test updating the authenticated user's profile."""
        update_data = {"first_name": "NewName"}
        response = self.client.patch(reverse_lazy("user_detail_update", kwargs={"user_id": self.user.pk}), update_data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["message"], "USER DETAIL UPDATED SUCCESSFULLY")
        self.assertEqual(response.data["data"]["first_name"], "NewName")

    def test_update_user_update(self):
        """Test updating the authenticated user's profile."""
        update_data = {"first_name": "NewName"}
        response = self.client.put(reverse_lazy("user_detail_update", kwargs={"user_id": self.user.pk}), update_data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["message"], "USER UPDATED")
        self.assertEqual(response.data["data"]["first_name"], "NewName")

    def test_update_user_profile_unauthorized(self):
        """Test updating a user profile when not authenticated."""
        self.client.logout()
        update_data = {"first_name": "AnotherName"}
        response = self.client.put(self.url, update_data)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_delete_user_account(self):
        """Test deleting the authenticated user's account."""
        response = self.client.delete(self.url, {"user_id": str(self.user.id)})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["message"], "User Account Deleted Successfully")
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_deleted)

    def test_delete_user_account_not_found(self):
        """Test an admin deleting a user account that does not exist."""
        admin = User.objects.create_superuser(email="admin@example.com", password="adminpass123")
        self.client.force_authenticate(user=admin)
        # Use a user_id that is not present in the database
        response = self.client.delete(self.url, {"user_id": str(uuid4())})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response.data["message"], "User not found")

    def test_delete_other_user_forbidden_for_non_admin(self):
        """A non-admin may only deactivate their own account, not someone else's."""
        other = User.objects.create_user(email="other@example.com", password="otherpass123", is_active=True)
        response = self.client.delete(self.url, {"user_id": str(other.id)})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        other.refresh_from_db()
        self.assertFalse(other.is_deleted)
