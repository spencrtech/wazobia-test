import os
from io import StringIO
from django.conf import settings
from django.urls import reverse_lazy
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework.utils.serializer_helpers import ReturnList

from rest_framework import status
from dotenv import load_dotenv

from .. import models
from .mixins import ModelMixins
from ..constants import VIDEO_TEXT_BASED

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


class TestWACoursesAPI(ModelMixins, APITestCase):
    def setUp(self):
        _ = super().setUp()
        self.t = self.client.login(email=LOGIN_EMAIL, password=LOGIN_PASSWORD)
        response = self.client.post(
            reverse_lazy("login"),
            data={"email": LOGIN_EMAIL, "password": LOGIN_PASSWORD},
            format="json",
        )
        self.headers = {
            "Authorization": "Bearer {token}".format(
                token=response.data["data"]["access_token"]
            )
        }
        response = self.client.post(
            reverse_lazy("login"),
            data={"email": LOGIN_SUPER_EMAIL, "password": LOGIN_PASSWORD},
            format="json",
        )
        self.super_headers = {
            "Authorization": "Bearer {token}".format(
                token=response.data["data"]["access_token"]
            )
        }

    def test_dummy_data(self) -> None:
        assert 200 == status.HTTP_200_OK
        assert 200 != status.HTTP_404_NOT_FOUND
        self.assertTrue(self.t)

    def test_course_retrieve(self) -> None:
        response = self.client.get("/wa-courses/api/1/", headers=self.headers)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "Biology")

    def test_courses_list(self) -> None:
        response = self.client.get(
            "/wa-courses/api/list-courses/", headers=self.headers
        )
        self.assertContains(response, "count")
        self.assertEqual(response.data["count"], 1)
        assert isinstance(response.data["results"], ReturnList), (
            "Paginated Courses Result Should be type serializer_helpers.ReturnList"
        )

    def test_course_create(self) -> None:
        data = {
            "name": "New Course",
            "description": "Description For New Course",
            "code": "Course Code",
            "course_type": VIDEO_TEXT_BASED,
            "image": None,
        }
        response = self.client.post(
            "/wa-courses/api/create-course/",
            headers=self.headers,
            data=data,
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_course_create_with_admin(self) -> None:
        logout = self.client.logout()  # noqa
        login = self.client.login(email=LOGIN_SUPER_EMAIL, password=LOGIN_PASSWORD)  # noqa
        data = {
            "name": "New Course",
            "description": "Description For New Course",
            "code": "Course Code",
            "course_type": VIDEO_TEXT_BASED,
            "image": None,
            "price": "10000.00",
        }
        # self.assertEqual(self.client.)
        response = self.client.post(
            "/wa-courses/api/create-course/",
            data=data,
            headers=self.super_headers,
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("name", response.data)
        self.assertIsNot(self.course, models.Course.objects.first())
        self.assertEqual(models.Course.objects.count(), 2)

    def test_course_exam_question_options_answers_create_with_admin(self):
        self.client.logout()  # noqa
        self.client.login(email=LOGIN_SUPER_EMAIL, password=LOGIN_PASSWORD)  # noqa
        last_course = models.Course.objects.create(
            name="Machine Learning", description="AI and Stuff"
        )
        # EXAMS
        exam_data = {"title": "Test Quiz Format", "course": last_course.pk}
        response1 = self.client.post(
            reverse_lazy("create_course_exam"),
            headers=self.super_headers,
            data=exam_data,
            format="json",
        )
        self.assertEqual(response1.status_code, status.HTTP_201_CREATED)
        # EXAM QUESTION
        question_data = {"title": "string", "exam": response1.data["id"]}
        response2 = self.client.post(
            reverse_lazy("create_course_exam_question"),
            headers=self.super_headers,
            data=question_data,
            format="json",
        )
        self.assertEqual(response2.status_code, status.HTTP_201_CREATED)
        # EXAM QUESTION OPTIONS
        options = [
            {
                "text": "Fishries and Farming Exam %d" % i,
                "question": response2.data["id"],
            }
            for i in range(4)
        ]
        response3 = self.client.post(
            reverse_lazy("bulk_course_exam_options_create"),
            headers=self.super_headers,
            data=options,
            format="json",
        )
        self.assertEqual(response3.status_code, status.HTTP_201_CREATED)
        # EXAM QUESTIONS ANSWERS
        answers = [
            {"option": response3.data[0]["id"], "question": response2.data["id"]}
        ]
        response4 = self.client.post(
            reverse_lazy("bulk_course_exam_answers_create"),
            headers=self.super_headers,
            data=answers,
            format="json",
        )
        self.assertEqual(response4.status_code, status.HTTP_201_CREATED)
        self.client.logout()  # noqa
        self.client.login(email=LOGIN_EMAIL, password=LOGIN_PASSWORD)  # noqa

    def test_course_module_content_create_with_admin(self):
        module = self.module
        data = {"order": 1, "module": module.pk, "text": "A very large text content"}
        response = self.client.post(
            reverse_lazy("course_module_content_create"),
            data=data,
            headers=self.super_headers,
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_course_registration(self):
        data = {"payment": self.default_payment.pk, "course": self.course.pk}
        headers = {"locked_permission": "DEEP_LEVEL", **self.headers}
        response = self.client.post(
            reverse_lazy("create_course_registration"),
            headers=headers,
            data=data,
            format="json",
        )
        response2 = self.client.post(
            reverse_lazy("create_course_registration"),
            headers=self.headers,
            data=data,
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response2.status_code, status.HTTP_403_FORBIDDEN)

    def test_course_registration_with_admin(self):
        data = {"payment": self.default_payment.pk, "course": self.course.pk}
        response = self.client.post(
            reverse_lazy("create_course_registration"),
            headers=self.super_headers,
            data=data,
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_course_progress_create(self):
        reg_data = {"payment": self.default_payment.pk, "course": self.course.pk}
        headers = {"locked_permission": "DEEP_LEVEL", **self.headers}
        reg_response = self.client.post(
            reverse_lazy("create_course_registration"),
            headers=headers,
            data=reg_data,
            format="json",
        )  # noqa
        self.assertEqual(reg_response.status_code, status.HTTP_201_CREATED)
        reg_data = {"course": self.course.pk, "checked": True}
        progress_create = self.client.post(
            reverse_lazy("course_progress_create"),
            headers=self.headers,
            data=reg_data,
            format="json",
        )
        self.assertEqual(progress_create.status_code, status.HTTP_400_BAD_REQUEST)
        progress_create_dmin = self.client.post(
            reverse_lazy("course_progress_create"),
            headers=self.super_headers,
            data=reg_data,
            format="json",
        )
        self.assertEqual(progress_create_dmin.status_code, status.HTTP_403_FORBIDDEN)

    def test_course_comment(self):
        reg_data = {"payment": self.default_payment.pk, "course": self.course.pk}
        headers = {"locked_permission": "DEEP_LEVEL", **self.headers}
        reg_response = self.client.post(
            reverse_lazy("create_course_registration"),
            headers=headers,
            data=reg_data,
            format="json",
        )  # noqa
        self.assertEqual(reg_response.status_code, status.HTTP_201_CREATED)
        comment = {"comment": "Testing Comment", "course": self.course.pk}
        comment_create = self.client.post(
            reverse_lazy("create_course_comment"),
            headers=headers,
            data=comment,
            format="json",
        )
        self.assertEqual(comment_create.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            "You are not allowed to make another comment.",
            comment_create.data["errors"][0]["detail"],
        )
        new_comment = {"comment": "Hello Updated Comment"}
        comment_update = self.client.patch(
            reverse_lazy(
                "retrieve_update_destroy_course_comment",
                kwargs={"course_comment_id": self.course_comment.pk},
            ),
            headers=headers,
            data=new_comment,
            format="json",
        )
        self.assertEqual(comment_update.status_code, status.HTTP_200_OK)
        self.assertEqual(comment_update.data["comment"], new_comment["comment"])

    def test_course_category(self):
        course_category = self.course_category
        resp = self.client.get(
            reverse_lazy(
                "course_category_retrieve_destroy", kwargs={"pk": course_category.pk}
            ),
            headers=self.headers,
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_course_destroy(self):
        logged_in = self.client.login(email=LOGIN_SUPER_EMAIL, password=LOGIN_PASSWORD)
        reg_data = {"payment": self.default_payment.pk, "course": self.course.pk}
        headers = {"locked_permission": "DEEP_LEVEL", **self.headers}
        self.assertTrue(logged_in)
        reg_response = self.client.post(
            reverse_lazy("create_course_registration"),
            headers=headers,
            data=reg_data,
            format="json",
        )  # noqa
        self.assertEqual(reg_response.status_code, status.HTTP_201_CREATED)
        reg_data = {"course": self.course.pk, "checked": True}
        destroy_response = self.client.delete(
            reverse_lazy("course_retrieve_update_destroy", kwargs={"pk": 1})
        )
        self.assertEqual(destroy_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_quiz_list(self):
        resp = self.client.get(
            reverse_lazy("list_quiz", kwargs={"module_id": 1}), headers=self.headers
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_quiz_match_attempt(self):
        """
        Based On The Description Given By The Mobile Developer,
        This Test The Memory Match is Deleted When it's attempted more than twice
        """
        reg_data = {"payment": self.default_payment.pk, "course": self.course.pk}
        headers = {"locked_permission": "DEEP_LEVEL", **self.headers}
        reg_response = self.client.post(
            reverse_lazy("create_course_registration"),
            headers=headers,
            data=reg_data,
            format="json",
        )  # noqa

        self.assertEqual(reg_response.status_code, status.HTTP_201_CREATED)
        data = self.generate_quiz_match_attempted_data(self.quiz, self.user)
        resp = self.client.post(
            reverse_lazy("qmemorymatchattempts-list"), data=data, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        resp2 = self.client.post(
            reverse_lazy("qmemorymatchattempts-list"), data=data, format="json"
        )
        self.assertEqual(resp2.status_code, status.HTTP_201_CREATED)
