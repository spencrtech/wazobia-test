from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model

from .. import models

User = get_user_model()


class AtomicCourseCreateTest(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="atomic@example.com", password="AdminPwd!1"
        )
        self.client.force_authenticate(user=self.admin)
        self.category = models.CourseCategory.objects.create(name="Atomic Cat")
        self.url = reverse("create_course_tree")

    def _payload(self, **override):
        data = {
            "name": "Atomic Course",
            "description": "desc",
            "code": "AT1",
            "category": self.category.id,
            "modules": [
                {"title": "M1", "contents": [{"topic": "T1", "order": 1, "text": "hi"}]}
            ],
            "exams": [
                {
                    "title": "Exam 1",
                    "duration": 30,
                    "questions": [
                        {
                            "title": "Q1",
                            "has_multiple_answers": False,
                            "options": [
                                {"text": "A", "is_correct": True},
                                {"text": "B", "is_correct": False},
                            ],
                        }
                    ],
                }
            ],
        }
        data.update(override)
        return data

    def test_creates_full_tree(self):
        resp = self.client.post(self.url, self._payload(), format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        course = models.Course.objects.get(name="Atomic Course")
        self.assertEqual(course.modules.count(), 1)
        self.assertEqual(course.modules.first().contents.count(), 1)
        self.assertEqual(course.exams.count(), 1)
        exam = course.exams.first()
        self.assertEqual(exam.questions.count(), 1)
        question = exam.questions.first()
        self.assertEqual(question.options.count(), 2)
        # exactly the one correct option became an answer
        self.assertEqual(question.answers.count(), 1)

    def test_published_course_requires_a_module(self):
        resp = self.client.post(self.url, self._payload(modules=[]), format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(models.Course.objects.count(), 0)

    def test_draft_course_may_be_incomplete(self):
        resp = self.client.post(
            self.url, self._payload(modules=[], exams=[], is_drafted=True), format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)

    def test_question_requires_a_correct_option(self):
        payload = self._payload()
        payload["exams"][0]["questions"][0]["options"] = [
            {"text": "A", "is_correct": False},
            {"text": "B", "is_correct": False},
        ]
        resp = self.client.post(self.url, payload, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(models.Course.objects.count(), 0)

    def test_rolls_back_on_midway_failure(self):
        # Two modules with the same title violate the (title, course) unique
        # constraint; the failure must roll the whole course back and surface
        # as a clean 400 (not a 500), with no partial data persisted.
        payload = self._payload(
            modules=[{"title": "DUP", "contents": []}, {"title": "DUP", "contents": []}]
        )
        resp = self.client.post(self.url, payload, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(models.Course.objects.count(), 0)

    def test_requires_admin(self):
        plain = User.objects.create_user(
            email="plainatomic@example.com", password="Pwd!12345", is_active=True
        )
        self.client.force_authenticate(user=plain)
        resp = self.client.post(self.url, self._payload(), format="json")
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
