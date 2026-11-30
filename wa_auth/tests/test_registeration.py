from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from wa_auth.models import VerificationCode

from rest_framework import status
from rest_framework.test import APITestCase


User = get_user_model()


class TestRegistration(TestCase):
    def setUp(self):
        # Setup any initial data for tests
        self.user_data = {
            "email": "testuser@example.com",
            "password": "password123",
            "role": "Student",
            "gender": "Male",
            "is_student": True,
        }

    def tearDown(self):
        # Clean up any created data
        User.objects.filter(email=self.user_data["email"]).delete()

    def test_user_creation(self):
        # Test creating a user
        user = User.objects.create_user(**self.user_data)
        self.assertEqual(user.email, self.user_data["email"].lower())
        self.assertTrue(user.check_password(self.user_data["password"]))
        self.assertTrue(user.is_student)
        self.assertIsNotNone(user.student_id)  # Ensure student ID is generated

    def test_student_id_uniqueness(self):
        # Test that the student ID is unique
        user1 = User.objects.create_user(**self.user_data)
        user2_data = self.user_data.copy()
        user2_data["email"] = "testuser2@example.com"
        user2 = User.objects.create_user(**user2_data)
        self.assertNotEqual(user1.student_id, user2.student_id)

    def test_required_fields(self):

        with self.assertRaises(ValueError):
            User.objects.create_user(email=None, password="password123")


class RegisterViewTest(APITestCase):
    def setUp(self):
        self.url = reverse("register")  # Update this to your actual registration URL name
        self.valid_data = {
            "email": "newuser@example.com",
            "password": "password123",
            "first_name": "John",
            "last_name": "Doe",
            "gender": "male",
            "role": "student",
        }

    def test_successful_registration(self):
        response = self.client.post(self.url, self.valid_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        pk = response.data.get("id")
        self.assertIn("email", str(response.data))
        user = User.objects.get(pk=pk)
        self.assertTrue(user.user_roles.filter(name=response.data.get("role")).exists())

    def test_registration_with_invalid_data(self):
        invalid_data = self.valid_data.copy()
        invalid_data.pop("password")
        response = self.client.post(self.url, invalid_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_registration_integrity_error(self):
        self.client.post(self.url, self.valid_data, format="json")
        response = self.client.post(self.url, self.valid_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_verification_code_sent(self):
        response = self.client.post(self.url, self.valid_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        verification_code = VerificationCode.objects.first()
        self.assertIsNotNone(verification_code)
        self.assertTrue(verification_code.is_valid())

    def test_registration_failure_due_to_validation_error(self):
        invalid_data = self.valid_data.copy()
        invalid_data["email"] = "invalid-email"
        response = self.client.post(self.url, invalid_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", str(response.data))

    def tearDown(self):
        User.objects.all().delete()
        VerificationCode.objects.all().delete()
