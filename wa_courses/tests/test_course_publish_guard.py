from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model

from .. import models

User = get_user_model()


class CoursePublishGuardTest(APITestCase):
    """The progressive (step-by-step) creation flow must not be able to publish
    a course that has no content, even if the request bypasses the UI."""

    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="publishguard@example.com", password="AdminPwd!1"
        )
        self.client.force_authenticate(user=self.admin)
        self.category = models.CourseCategory.objects.create(name="Guard Cat")
        self.course = models.Course.objects.create(
            name="Draft Course",
            description="d",
            code="PG1",
            category=self.category,
            is_available=False,
            is_drafted=True,
        )
        self.url = reverse(
            "course_retrieve_update_destroy", kwargs={"pk": self.course.pk}
        )

    def test_cannot_publish_course_without_a_module(self):
        resp = self.client.patch(
            self.url, {"is_available": True, "is_drafted": False}, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.course.refresh_from_db()
        self.assertTrue(self.course.is_drafted)

    def test_can_publish_course_with_a_module(self):
        models.Module.objects.create(course=self.course, title="M1")
        resp = self.client.patch(
            self.url, {"is_available": True, "is_drafted": False}, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.course.refresh_from_db()
        self.assertFalse(self.course.is_drafted)

    def test_can_still_save_an_incomplete_draft(self):
        # Saving as a draft (not publishing) stays allowed for incomplete courses.
        resp = self.client.patch(
            self.url, {"is_available": False, "is_drafted": True}, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
