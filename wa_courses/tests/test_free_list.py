from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model

from .. import models

User = get_user_model()


class FreeListClearTest(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="fladmin@example.com", password="AdminPwd!1"
        )
        self.client.force_authenticate(user=self.admin)
        self.category = models.CourseCategory.objects.create(name="FL Cat")
        self.course = models.Course.objects.create(
            name="FL Course", description="d", code="FL1", category=self.category
        )
        self.u1 = User.objects.create_user(
            email="fl1@example.com", password="Pwd!12345", is_active=True
        )
        self.u2 = User.objects.create_user(
            email="fl2@example.com", password="Pwd!12345", is_active=True
        )
        self.course.free_list.set([self.u1, self.u2])
        self.url = reverse(
            "course_retrieve_update_destroy", kwargs={"pk": self.course.pk}
        )

    def test_omitting_free_list_leaves_it_unchanged(self):
        resp = self.client.patch(self.url, {"name": "Renamed"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(self.course.free_list.count(), 2)

    def test_json_empty_list_clears(self):
        resp = self.client.patch(self.url, {"free_list": []}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(self.course.free_list.count(), 0)

    def test_multipart_empty_string_sentinel_clears(self):
        resp = self.client.patch(self.url, {"free_list": ""}, format="multipart")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(self.course.free_list.count(), 0)

    def test_setting_free_list(self):
        resp = self.client.patch(
            self.url, {"free_list": [str(self.u1.id)]}, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(self.course.free_list.count(), 1)

    def test_zero_price_is_accepted(self):
        resp = self.client.patch(self.url, {"price": 0}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.course.refresh_from_db()
        self.assertEqual(self.course.price, 0)
