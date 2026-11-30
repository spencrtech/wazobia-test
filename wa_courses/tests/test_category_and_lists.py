from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model

from .. import models

User = get_user_model()


class CategoryDeleteTest(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="catadmin@example.com", password="AdminPwd!1"
        )
        self.client.force_authenticate(user=self.admin)
        self.category = models.CourseCategory.objects.create(name="Cat A")

    def test_delete_empty_category_succeeds(self):
        url = reverse("course_category_retrieve_destroy", kwargs={"pk": self.category.pk})
        resp = self.client.delete(url)
        self.assertEqual(resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(models.CourseCategory.objects.filter(pk=self.category.pk).exists())

    def test_delete_category_with_courses_is_blocked(self):
        models.Course.objects.create(
            name="C1", description="d", code="C1", category=self.category
        )
        url = reverse("course_category_retrieve_destroy", kwargs={"pk": self.category.pk})
        resp = self.client.delete(url)
        self.assertEqual(resp.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(models.CourseCategory.objects.filter(pk=self.category.pk).exists())


class CategoryListPaginationTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="listuser@example.com", password="Pwd!12345", is_active=True
        )
        self.client.force_authenticate(user=self.user)
        for name in ["Alpha", "Beta", "Gamma"]:
            models.CourseCategory.objects.create(name=name)
        self.url = reverse("course_categories_list")

    def test_returns_count_and_results_envelope(self):
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("count", resp.data)
        self.assertIn("results", resp.data)
        self.assertEqual(resp.data["count"], 3)

    def test_search_filters_across_dataset(self):
        resp = self.client.get(self.url, {"search": "Alph"})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["count"], 1)
        self.assertEqual(resp.data["results"][0]["name"], "Alpha")

    def test_paginate_false_returns_bare_list(self):
        resp = self.client.get(self.url, {"paginate": "false"})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIsInstance(resp.data, list)
        self.assertEqual(len(resp.data), 3)
