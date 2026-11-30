from unittest import mock

from django.test import TestCase
from django.contrib.auth import get_user_model

from wa_payments import models, constants
from wa_payments.api.views import WebhookEndpointAPIView

User = get_user_model()


class ChargeFailedHandlerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="payfail@example.com", password="Pwd!12345", is_active=True, is_student=True
        )
        self.payment = models.Payment.objects.create(
            student=self.user, status=constants.PENDING, reference="ref-fail-1"
        )

    @mock.patch("wa_payments.api.views.send_threaded_mail")
    def test_charge_failed_marks_payment_failed_and_persists(self, _mail):
        with mock.patch.object(models.Payment, "push_notification", return_value=None):
            view = WebhookEndpointAPIView()
            result = view.handle_charge_failed(
                {"event": "charge.failed", "data": {"reference": "ref-fail-1"}}
            )
        self.assertTrue(result)
        self.payment.refresh_from_db()
        # Regression: used to (wrongly) set SUCCESS and never save.
        self.assertEqual(self.payment.status, constants.FAILED)
