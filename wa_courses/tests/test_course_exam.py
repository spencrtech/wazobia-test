import os
from io import StringIO
from django.conf import settings
from django.urls import reverse_lazy
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from dotenv import load_dotenv

from .mixins import ModelMixins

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


class TestWaCourseExamAPI(ModelMixins, APITestCase):
    def setUp(self):
        _ = super().setUp()
        self.t = self.client.login(email=LOGIN_EMAIL, password=LOGIN_PASSWORD)
        response = self.client.post(
            reverse_lazy("login"), data={"email": LOGIN_EMAIL, "password": LOGIN_PASSWORD}, format="json"
        )
        self.headers = {"Authorization": "Bearer {token}".format(token=response.data["data"]["access_token"])}
        response = self.client.post(
            reverse_lazy("login"), data={"email": LOGIN_SUPER_EMAIL, "password": LOGIN_PASSWORD}, format="json"
        )
        self.super_headers = {"Authorization": "Bearer {token}".format(token=response.data["data"]["access_token"])}

    def test_bulk_exam_attempt(self):
        exam_data = self.generate_exam_attempt_attempt_data(self.exam)
        data = {"payment": self.default_payment.pk, "course": self.course.pk}
        headers = {"locked_permission": "DEEP_LEVEL", **self.headers}
        response = self.client.post(
            reverse_lazy("create_course_registration"), headers=headers, data=data, format="json"
        )
        bulk_exam_attempt_resp = self.client.post(
            reverse_lazy("course_exam_question_attempt_create_bulk"),
            headers=self.headers,
            data=exam_data,
            format="json",
        )
        self.assertEqual(bulk_exam_attempt_resp.status_code, status.HTTP_201_CREATED)
        exam_score_retrieve = self.client.get(
            reverse_lazy("exam_score_overview_retrieve", kwargs={"exam_id": self.exam.pk}), headers=self.headers
        )
        self.assertEqual(exam_score_retrieve.status_code, status.HTTP_200_OK)
        count = 0
        for i in range(4):
            bulk_exam_attempt_update = self.client.patch(
                reverse_lazy("exam_attempt_bulk_update", kwargs={"exam_id": self.exam.pk}),
                headers=self.headers,
                data=self.get_student_attempted_exam_attempted_data(self.user, self.exam),
                format="json",
            )
            if count <= 2:
                self.assertEqual(bulk_exam_attempt_update.status_code, status.HTTP_200_OK)
            if count == 3:
                self.assertEqual(bulk_exam_attempt_update.status_code, status.HTTP_400_BAD_REQUEST)
            count += 1
        response2 = self.client.post(
            reverse_lazy("create_course_registration"), headers=self.headers, data=data, format="json"
        )
        self.assertEqual(float(exam_score_retrieve.data["data"]["score"]), float(100))
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response2.status_code, status.HTTP_403_FORBIDDEN)

    def test_bulk_exam_update(self):
        pass
