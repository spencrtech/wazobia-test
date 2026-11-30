import sentry_sdk
from datetime import timedelta
from django.utils import timezone
from celery import shared_task
from django.db import transaction
from wa_gateway.tasks import send_mail_c_async

from . import constants


@shared_task
def decline_pending_payments():
    from .models import Payment, FAILED, PENDING

    payments = Payment.objects.filter(
        created_at__date__lte=timezone.now() - timedelta(days=1), status=PENDING
    )
    to_sends = list(payments)
    payments.update(status=FAILED)
    for payment in to_sends:
        kwds = dict(
            title="FAILED PAYMENT FOR COURSE",
            to=payment.student.email,
            payment=payment,
            body="Failed payments",
            template="payments/course-failed.html",
        )
        send_mail_c_async.apply_async(
            kwargs=kwds,
            serializer="pickle",
        )


@shared_task
def verify_pending_payments():
    """
    Verifies Pending Payments
    """
    from .models import Payment

    payments = Payment.objects.pending()
    for payment in payments:
        try:
            status = payment.paystack_status
            if status and status.get("status"):
                data = status["data"]
                from .utils import enroll_student_for_payment, paystack_data_matches_payment

                if paystack_data_matches_payment(payment, data):
                    fields = {
                        "status": constants.SUCCESS,
                        "amount": (data["amount"] / 100),
                        "ip_address": data.get("ip_address"),
                        "fees": (data["fees"] / 100),
                        "customer_id": str(data["customer"].get("id")),
                        "customer_code": data["customer"].get("customer_code"),
                        "channel": data["channel"],
                        "currency": data["currency"],
                        "bank": data["authorization"].get("bank"),
                    }
                    with transaction.atomic():
                        for field, value in fields.items():
                            setattr(payment, field, value)
                        payment.save()
                        enroll_student_for_payment(payment)
                    payment.push_notification()
        except Exception as e:
            sentry_sdk.capture_exception(e)
            pass


@shared_task
def send_payment_link(
    to,
    payment_link,
    course=None,
    title="PAYMENT LINK FOR COURSE",
    body="Payment link",
    **context,
):
    kwds = dict(
        title=title,
        to=to,
        body=body,
        payment_link=payment_link,
        course=course,
        template="payments/course-payment-link.html",
        **context,
    )
    send_mail_c_async.apply_async(
        kwargs=kwds,
        serializer="pickle",
    )
