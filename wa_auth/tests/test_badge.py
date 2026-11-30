from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from wa_auth.models import Badge

User = get_user_model()


class BadgeModelTest(TestCase):
    def setUp(self):
        # Create a test user
        self.user = User.objects.create_user(email="testuser@example.com", password="password123")
        self.badge_data = {
            "user": self.user,
            "name": "Top Performer",
            "description": "Awarded for outstanding performance",
            "awarded_date": timezone.now().date(),
        }

    def tearDown(self):
        # Cleanup test user and badges
        self.user.delete()

    def test_create_badge(self):
        badge = Badge.objects.create(**self.badge_data)
        self.assertEqual(badge.name, "Top Performer")
        self.assertEqual(badge.user, self.user)
        self.assertEqual(badge.description, "Awarded for outstanding performance")
        self.assertEqual(str(badge), f"Top Performer - {self.user.email}")
