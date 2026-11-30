from django.contrib.auth import get_user_model
from django.test import TestCase

from wa_auth.models import ForgotPasswordOTP
from wa_auth.serializers import VerifyChangeForgotPasswordSerializer


class PasswordResetOTPTest(TestCase):
    def test_successful_reset_consumes_code(self):
        user = get_user_model().objects.create_user(
            email="otp@example.com", password="old-password"
        )
        code = ForgotPasswordOTP.objects.create(user=user, otp="123456")

        first = VerifyChangeForgotPasswordSerializer(
            data={"email": user.email, "otp": code.otp, "new_password": "new-password"}
        )
        self.assertTrue(first.is_valid(), first.errors)
        first.change_password()

        code.refresh_from_db()
        user.refresh_from_db()
        self.assertIsNotNone(code.consumed_at)
        self.assertTrue(user.check_password("new-password"))

        replay = VerifyChangeForgotPasswordSerializer(
            data={"email": user.email, "otp": code.otp, "new_password": "attacker-password"}
        )
        self.assertFalse(replay.is_valid())
        user.refresh_from_db()
        self.assertTrue(user.check_password("new-password"))
