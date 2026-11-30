import os
from io import StringIO
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase  # noqa
from django.urls import reverse_lazy
from rest_framework import status
from rest_framework.test import APITestCase
from dotenv import load_dotenv

# Create your tests here.

if ".env" in os.listdir(settings.BASE_DIR):
    with open(f"{settings.BASE_DIR}/.env", "r+") as env:
        load_dotenv(stream=StringIO(env.read()))

LOGIN_PASSWORD = os.getenv("LOGIN_PASSWORD", "password")
LOGIN_USERNAME = os.getenv("LOGIN_USERNAME", "username")
LOGIN_EMAIL = os.getenv("LOGIN_EMAIL", "test@yopmail.com")
LOGIN_SUPER_NAME = os.getenv("LOGIN_SUPER_NAME", "admin")
LOGIN_SUPER_EMAIL = os.getenv("LOGIN_SUPER_EMAIL", "testadmin@yopmail.com")

User = get_user_model()


class TestDashboard(APITestCase):
    def setUp(self):
        self.user = self.create_user()
        self.t = self.client.login(email=LOGIN_EMAIL, password=LOGIN_PASSWORD)
        response = self.client.post(
            reverse_lazy("login"), data={"email": LOGIN_EMAIL, "password": LOGIN_PASSWORD}, format="json"
        )
        self.headers = {"Authorization": "Bearer {token}".format(token=response.data["data"]["access_token"])}

    @staticmethod
    def create_user(**kwargs):
        return User.objects.create_superuser(email=LOGIN_EMAIL, password=LOGIN_PASSWORD, is_admin=True, **kwargs)

    def test_get_overview(self):
        response = self.client.get(reverse_lazy("overview_get"), headers=self.headers)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_get_learners_enrollment(self):
        response = self.client.get(reverse_lazy("learner_enrollment"), headers=self.headers)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
