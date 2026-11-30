import decimal
from django.db import IntegrityError, transaction

from wa_gateway.utils import send_threaded_mail
from rest_framework import serializers, exceptions
from .. import models as payments_models, constants, utils


class PaymentValidatorMixin:
    """Validator mixin for payment that requires course"""

    def validate_course(self, value):
        if value.student_registrations.filter(
            student=self.context["request"].user
        ).exists():
            raise exceptions.ValidationError(
                "You've already registered for this course", "registration_not_allowed"
            )
        if not value.is_available:
            raise exceptions.ValidationError("Course Is Not Available For Purchase.")
        return value


class CreateDummyPaymentSerializer(serializers.ModelSerializer):
    status = serializers.CharField(
        max_length=20, read_only=True, default=constants.PENDING
    )

    class Meta:
        model = payments_models.Payment
        fields = ["status", "amount", "course"]

    def create(self, validated_data):
        validated_data.update({"student": self.context["request"].user})
        return super().create(validated_data)


class ModifyDummyPaymentSerializer(serializers.ModelSerializer):
    status = serializers.CharField(
        max_length=20, read_only=True, default=constants.PENDING
    )

    class Meta:
        model = payments_models.Payment
        fields = ["status"]


class PaymentSerializer(serializers.ModelSerializer):
    course = serializers.StringRelatedField()
    student = serializers.StringRelatedField()

    class Meta:
        model = payments_models.Payment
        fields = "__all__"


class CustomPaymentSerializer(PaymentValidatorMixin, serializers.ModelSerializer):
    """The Manual Implementation For UI Payments.

    A client submits a Paystack transaction ``reference`` (and amount). Before
    access is granted the transaction is verified directly with Paystack and
    the amount, currency, payer and course are validated against the real
    transaction, so a client cannot fabricate a payment.
    """

    class Meta:
        model = payments_models.Payment
        fields = ["amount", "course", "reference"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        student = self.context["request"].user
        course = attrs["course"]
        reference = attrs["reference"]

        # A reference may only ever grant access once.
        if payments_models.Payment.objects.filter(reference=reference, status=constants.SUCCESS).exists():
            raise exceptions.ValidationError(
                "This transaction reference has already been used.", "reference_already_used"
            )

        verification = utils.verify_paystack_transaction(reference)
        data = verification.get("data") or {}

        if not verification.get("status") or data.get("status") != constants.PAYSTACK_SUCCESS_STATUS:
            raise exceptions.ValidationError(
                "The transaction could not be verified.", "transaction_not_verified"
            )

        # Validate amount: the amount actually paid must cover the course price.
        amount_paid = decimal.Decimal(str(data.get("amount", 0))) / 100
        if amount_paid < course.price:
            raise exceptions.ValidationError(
                "Amount paid ({amount}) does not match the course price ({price}).".format(
                    amount=amount_paid, price=course.price
                ),
                "amount_mismatch",
            )

        # Validate currency.
        if (data.get("currency") or "").upper() != constants.EXPECTED_CURRENCY:
            raise exceptions.ValidationError("The transaction currency is not supported.", "currency_mismatch")

        # Validate payer: the person who paid must be the authenticated student.
        payer_email = (data.get("customer") or {}).get("email") or ""
        if payer_email.lower() != student.email.lower():
            raise exceptions.ValidationError(
                "The payer does not match the authenticated user.", "payer_mismatch"
            )

        self._verified_data = data
        attrs["amount"] = amount_paid
        return attrs

    def create(self, validated_data):
        student = self.context["request"].user
        data = self._verified_data
        validated_data["student"] = student
        validated_data["status"] = constants.SUCCESS
        validated_data["currency"] = data.get("currency")
        validated_data["channel"] = data.get("channel")
        validated_data["ip_address"] = data.get("ip_address")
        if data.get("fees") is not None:
            validated_data["fees"] = decimal.Decimal(str(data["fees"])) / 100
        customer = data.get("customer") or {}
        validated_data["customer_id"] = str(customer.get("id")) if customer.get("id") is not None else None
        validated_data["customer_code"] = customer.get("customer_code")
        try:
            with transaction.atomic():
                instance = super().create(validated_data)
                utils.enroll_student_for_payment(instance)
        except IntegrityError as exc:
            raise exceptions.ValidationError(
                "This transaction reference or course payment has already been used.",
                "payment_already_used",
            ) from exc
        return instance


class PaymentForCourseSerializer(PaymentValidatorMixin, serializers.ModelSerializer):
    callback_url = serializers.CharField(required=False)

    class Meta:
        model = payments_models.Payment
        fields = [
            "course",
            "student",
            "reference",
            "access_code",
            "amount",
            "callback_url",
        ]
        read_only_fields = ["student", "reference", "access_code", "amount"]

    def create(self, validated_data):
        student = self.context["request"].user
        course = validated_data["course"]
        checkout = self._create_checkout(
            student.email,
            (course.price * 100),
            course_name=course.name,
            callback=(
                validated_data.pop("callback_url")
                if validated_data.get("callback_url", None)
                else None
            ),
        )
        self.checkout_url = checkout["data"]["authorization_url"]
        validated_data["reference"] = checkout["data"]["reference"]
        validated_data["access_code"] = checkout["data"]["access_code"]
        validated_data["student"] = student
        validated_data["amount"] = course.price
        instance = self.Meta.model.objects.create(**validated_data)
        instance.push_notification()
        send_threaded_mail(
            title="PENDING PAYMENT FOR COURSE",
            to=student.email,
            payment=instance,
            body="Pending",
            template="payments/course-pending.html",
        )
        return instance

    def _create_checkout(self, email, amount, course_name="Course Name", callback=None):
        from django.conf import settings
        import requests
        import json

        data = {
            "email": email,
            "amount": int(amount) + percentage(int(amount)),
            "description": "Payment for %s" % course_name,
        }
        if callback:
            data["callback_url"] = callback
        checkout_resp = requests.post(
            "https://api.paystack.co/transaction/initialize",
            data=json.dumps(data, ensure_ascii=False),
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer %s" % settings.PAYSTACK_SECRET_KEY,
            },
        )
        return checkout_resp.json()


def percentage(amount: int | float | decimal.Decimal, percent=decimal.Decimal("1.5")):
    """
    calculates the percentage and returns the amount
    """
    if percent > 100:
        raise ValueError("percentage Cannot Be Greater Than 100")
    if percent <= 0:
        raise ValueError("percentage should not be less than 1")
    amount = int(amount)
    return int((percent / 100) * amount)
