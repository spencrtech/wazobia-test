from django.test import TestCase
from django.utils import timezone
from wa_auth.models import VerificationCode


class VerificationCodeModelTest(TestCase):
    def test_generate_code(self):
        # Test generating a new verification code
        code = VerificationCode.generate_code()
        self.assertEqual(len(code.code), 6)
        self.assertTrue(code.code.isdigit())
        self.assertIsNotNone(code.created_at)

    def test_is_valid_code(self):
        # Create a code and test its validity
        code = VerificationCode.generate_code()
        self.assertTrue(code.is_valid())

        # Simulate a code created more than an hour ago
        code.created_at -= timezone.timedelta(hours=2)
        code.save()
        self.assertFalse(code.is_valid())
