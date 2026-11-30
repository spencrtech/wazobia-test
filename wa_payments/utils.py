import hashlib
import hmac

import requests
from django.conf import settings


def generate_hmac_hex_hash(secret_or_key: bytes, message="{}".encode("utf-8"), alg=hashlib.sha512):
    return hmac.new(secret_or_key, message, digestmod=alg).hexdigest()


def verify_hmac_hex_hash(signature, hashed):
    return hmac.compare_digest(signature, hashed)


def verify_paystack_transaction(reference):
    """Verify a transaction with Paystack by its reference and return the parsed response."""
    resp = requests.get(
        "https://api.paystack.co/transaction/verify/%s" % reference,
        headers={"Authorization": "Bearer %s" % settings.PAYSTACK_SECRET_KEY},
    )
    return resp.json()


def enroll_student_for_payment(payment):
    """Grant a student access to a course for a successful payment.

    Creates the course registration and progress and notifies the student.
    Imported lazily to avoid a circular import with wa_courses/wa_gateway.
    """
    from wa_courses import models as courses_models
    from wa_gateway.utils import send_threaded_mail

    reg, created = courses_models.CourseRegistration.objects.get_or_create(
        course=payment.course,
        student=payment.student,
        defaults={"payment": payment},
    )
    courses_models.CourseProgress.objects.get_or_create(
        course_registration=reg,
        defaults={"student": reg.student, "course": reg.course},
    )
    if created:
        send_threaded_mail(
            title="SUCCESSFUL PAYMENT FOR COURSE",
            to=payment.student.email,
            payment=payment,
            body="Success",
            template="payments/course-success.html",
        )
    return reg


def paystack_data_matches_payment(payment, data):
    """Only accept a settled charge for this student's course in NGN."""
    from decimal import Decimal, InvalidOperation
    from .constants import EXPECTED_CURRENCY, PAYSTACK_SUCCESS_STATUS

    if payment.course is None or payment.student is None:
        return False
    try:
        amount_paid = Decimal(str(data.get("amount"))) / 100
    except (InvalidOperation, TypeError):
        return False
    customer_email = ((data.get("customer") or {}).get("email") or "").lower()
    return (
        data.get("status") == PAYSTACK_SUCCESS_STATUS
        and data.get("reference") == payment.reference
        and (data.get("currency") or "").upper() == EXPECTED_CURRENCY
        and customer_email == payment.student.email.lower()
        and amount_paid >= payment.course.price
    )
