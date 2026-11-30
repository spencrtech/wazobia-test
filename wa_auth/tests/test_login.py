from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.test import TestCase
from django.contrib.auth import get_user_model

User = get_user_model()


class TestLogin(TestCase):
    def setUp(self):
        # Setup a test user for login tests
        self.user_data = {"email": "loginuser@example.com", "password": "password123"}
        self.user = User.objects.create_user(**self.user_data)

    def tearDown(self):
        # Clean up any created data
        self.user.delete()

    def test_user_login_success(self):
        # Test that a user can log in with valid credentials
        login_successful = self.client.login(email=self.user_data["email"], password=self.user_data["password"])
        self.assertTrue(login_successful)

    def test_user_login_invalid_password(self):
        # Test that a user cannot log in with an invalid password
        login_successful = self.client.login(email=self.user_data["email"], password="wrongpassword")
        self.assertFalse(login_successful)

    def test_user_login_nonexistent_user(self):
        # Test that a login attempt for a non-existent user fails
        login_successful = self.client.login(email="nonexistent@example.com", password="password123")
        self.assertFalse(login_successful)


class LoginViewTest(APITestCase):
    def setUp(self):
        self.url = reverse("login")  # Update this to your actual login URL name
        self.user = User.objects.create_user(
            email="testuser@example.com", password="password123", first_name="John", last_name="Doe", role="Student"
        )
        self.valid_data = {"email": "testuser@example.com", "password": "password123"}

    def test_successful_login(self):
        response = self.client.post(self.url, self.valid_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertIn("access_token", response.data["data"])
        self.assertIn("refresh_token", response.data["data"])
        self.assertEqual(response.data["data"]["email"], self.user.email)

    def test_login_with_invalid_credentials(self):
        invalid_data = {"email": "testuser@example.com", "password": "wrongpassword"}
        response = self.client.post(self.url, invalid_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data["message"], "No Active Account Found With The Given Credentials")

    def test_login_with_missing_fields(self):
        response = self.client.post(self.url, {}, format="json")  # Sending an empty body
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Check that the correct error message is returned
        self.assertEqual(response.data["message"], "Invalid User Credentials")

        # Check for errors in the response
        self.assertIn("errors", response.data)  # Check for 'errors' key
        self.assertIn("email", response.data["errors"])  # Check for 'email' in 'errors'
        self.assertIn("password", response.data["errors"])  # Check for 'password' in 'errors'
        self.assertEqual(response.data["errors"]["email"][0].code, "required")  # Check for the required error code
        self.assertEqual(response.data["errors"]["password"][0].code, "required")  # Check for the required error code

    def test_login_raises_exception(self):
        response = self.client.post(
            self.url, {"email": "nonexistent@example.com", "password": "somepassword"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data["message"], "No Active Account Found With The Given Credentials")

    def tearDown(self):
        User.objects.all().delete()
