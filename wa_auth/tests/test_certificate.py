from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from wa_auth.models import Certificate
from wa_courses.models import Course

User = get_user_model()


class CertificateModelTest(TestCase):
    def setUp(self):
        # Create a test user
        self.user = User.objects.create_user(email="testuser@example.com", password="password123")
        self.course = Course.objects.create(name="Title", description="...", code="...")
        self.certificate_data = {
            "user": self.user,
            "name": "Django Certification",
            "issued_by": "Django Software Foundation",
            "issue_date": timezone.now().date(),
            "expiration_date": None,
            "certificate_file": None,
            "course": self.course,
        }

    def tearDown(self):
        # Cleanup test user and certificates
        self.user.delete()
        super().tearDown()

    def test_create_certificate(self):
        certificate = Certificate.objects.create(**self.certificate_data)
        self.assertEqual(certificate.name, "Django Certification")
        self.assertEqual(certificate.user, self.user)
        self.assertIsNone(certificate.expiration_date)
        self.assertEqual(str(certificate), f"Django Certification - {self.user.email}")

    def test_certificate_with_expiration_date(self):
        self.certificate_data["expiration_date"] = timezone.now().date()
        certificate = Certificate.objects.create(**self.certificate_data)
        self.assertIsNotNone(certificate.expiration_date)
        self.assertEqual(certificate.expiration_date, self.certificate_data["expiration_date"])
