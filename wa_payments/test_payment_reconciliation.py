from unittest import mock

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from wa_courses.models import Course, CourseProgress, CourseRegistration
from wa_payments import constants
from wa_payments.api.views import WebhookEndpointAPIView
from wa_payments.models import Payment
from wa_payments.tasks import verify_pending_payments


class PaymentReconciliationTest(TestCase):
    def setUp(self):
        self.student = get_user_model().objects.create_user(
            email="student@example.com", password="test-password", is_student=True
        )
        self.course = Course.objects.create(
            name="Staging course", description="Test course", code="STAGE001"
        )
        self.payment = Payment.objects.create(
            student=self.student,
            course=self.course,
            status=constants.PENDING,
            reference="unique-paystack-reference",
        )
        self.paystack_data = {
            "status": "success",
            "reference": self.payment.reference,
            "amount": 2000000,
            "currency": "NGN",
            "customer": {"id": 12, "email": self.student.email, "customer_code": "CUS_12"},
            "authorization": {"bank": "Test Bank"},
            "channel": "card",
            "fees": 100,
        }

    @mock.patch("wa_gateway.utils.send_threaded_mail")
    @mock.patch.object(Payment, "push_notification")
    def test_verifier_enrolls_once_even_if_webhook_arrives_later(self, _push, _mail):
        with mock.patch.object(
            Payment,
            "paystack_status",
            new_callable=mock.PropertyMock,
            return_value={"status": True, "data": self.paystack_data},
        ):
            verify_pending_payments()

        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, constants.SUCCESS)
        self.assertEqual(CourseRegistration.objects.filter(payment=self.payment).count(), 1)
        self.assertEqual(CourseProgress.objects.filter(course_registration__payment=self.payment).count(), 1)

        WebhookEndpointAPIView().handle_charge_success(
            {"event": "charge.success", "data": self.paystack_data}
        )
        self.assertEqual(CourseRegistration.objects.filter(payment=self.payment).count(), 1)

    def test_nonempty_reference_cannot_be_reused(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Payment.objects.create(
                student=self.student,
                course=self.course,
                status=constants.PENDING,
                reference=self.payment.reference,
            )

    @mock.patch.object(Payment, "push_notification")
    def test_verifier_does_not_enroll_an_underpayment(self, _push):
        underpayment = {**self.paystack_data, "amount": 100}
        with mock.patch.object(
            Payment,
            "paystack_status",
            new_callable=mock.PropertyMock,
            return_value={"status": True, "data": underpayment},
        ):
            verify_pending_payments()

        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, constants.PENDING)
        self.assertFalse(CourseRegistration.objects.filter(payment=self.payment).exists())
