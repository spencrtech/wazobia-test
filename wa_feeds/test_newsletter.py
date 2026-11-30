from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from . import models


class NewsletterSubscribeTest(APITestCase):
    def setUp(self):
        self.url = reverse("newsletter_subscribe")

    def test_subscribe_new_email(self):
        resp = self.client.post(self.url, {"email": "sub@example.com"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            models.NewsletterSubscription.objects.filter(email="sub@example.com").exists()
        )

    def test_duplicate_subscription_is_idempotent(self):
        models.NewsletterSubscription.objects.create(email="dup@example.com")
        resp = self.client.post(self.url, {"email": "dup@example.com"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(
            models.NewsletterSubscription.objects.filter(email="dup@example.com").count(), 1
        )

    def test_invalid_email_rejected(self):
        resp = self.client.post(self.url, {"email": "not-an-email"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
