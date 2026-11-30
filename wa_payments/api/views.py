import decimal
from django.db import transaction

from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import (
    generics as rest_generics,
    views as rest_views,
    permissions as rest_permissions,
    filters as rest_filters,
    response,
    status,
)

from wa_gateway.utils import send_threaded_mail

from . import serializers, pagination
from .. import models, payments_filters, utils, constants
from ..tasks import send_payment_link


class CreateDummyPaymentView(rest_generics.CreateAPIView):
    """A dummy payment endpoint view"""

    serializer_class = serializers.CreateDummyPaymentSerializer
    queryset = models.Payment.objects.all()


class CreateCustomPaymentView(rest_generics.CreateAPIView):
    """A custom payment endpoint view"""

    serializer_class = serializers.CustomPaymentSerializer
    queryset = models.Payment.objects.all()


class RetrieveUpdateDummyPaymentView(rest_generics.RetrieveUpdateAPIView):
    serializer_class = serializers.CreateDummyPaymentSerializer
    queryset = models.Payment.objects.all()


class ListPaymentAPIView(pagination.HandleDefaultPagination, rest_generics.ListAPIView):
    serializer_class = serializers.PaymentSerializer
    queryset = models.Payment.objects.all()
    filterset_class = payments_filters.PaymentFilter
    filter_backends = [DjangoFilterBackend, rest_filters.SearchFilter]
    search_fields = ["reference", "student__email", "student__first_name", "student__last_name"]
    pagination_class = pagination.StandardResultsSetPagination
    permission_classes = (rest_permissions.IsAuthenticated,)

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.is_admin or user.is_superuser:
            return queryset
        return queryset.filter(student=user)


@method_decorator(csrf_exempt, name="post")
class WebhookEndpointAPIView(rest_views.APIView):
    serializer_class = None
    permission_classes = (rest_permissions.AllowAny,)

    def post(self, request, *args, **kwargs):
        if not request.body:
            return response.Response(status=status.HTTP_200_OK)

        hashed = utils.generate_hmac_hex_hash(
            bytes(settings.PAYSTACK_SECRET_KEY.encode("utf-8")), request.body
        )
        if utils.verify_hmac_hex_hash(
            request.headers.get("X-Paystack-Signature"), hashed
        ):
            charge_success = self.handle_charge_success(request.data)  # noqa
            charge_failed = self.handle_charge_failed(request.data)  # noqa

        return response.Response(status=status.HTTP_201_CREATED)

    def handle_charge_success(self, event) -> bool:
        if event["event"] == "charge.success":
            data = event["data"]
            payments = models.Payment.objects.filter(
                reference=data["reference"], status=constants.PENDING
            )
            if payments.exists():
                payment = payments.first()
                amount_paid = decimal.Decimal(data["amount"]) / 100
                if not utils.paystack_data_matches_payment(payment, data):
                    return True
                fields = {
                    "status": constants.SUCCESS,
                    "amount": amount_paid,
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
                    utils.enroll_student_for_payment(payment)
                payment.push_notification()
            return True

    def handle_charge_failed(self, event):
        if event["event"] == "charge.failed":
            data = event["data"]
            payments = models.Payment.objects.filter(
                reference=data["reference"], status=constants.PENDING
            )
            if payments.exists():
                payment = payments.first()
                payment.status = constants.FAILED
                payment.save()
                send_threaded_mail(
                    title="FAILED PAYMENT FOR COURSE",
                    to=payment.student.email,
                    payment=payment,
                    body="Failed",
                    template="payments/course-failed.html",
                )
                payment.push_notification()
            return True


class PaymentForCourseAPIView(rest_views.APIView):
    """Pay for a course API Endpoint"""

    serializer_class = serializers.PaymentForCourseSerializer

    def post(self, request, *args, **kwargs):
        req_ctx = {
            "request": request,
            "format": request.query_params.get("format"),
            "view": self.post,
            "is_ios": False,
        }
        serializer = serializers.PaymentForCourseSerializer(
            data=request.data, context=req_ctx
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        serializer_data = serializer.data
        serializer_data["checkout_url"] = serializer.checkout_url
        return response.Response(data=serializer_data, status=status.HTTP_200_OK)


class IOSPaymentForCourseAPIView(rest_views.APIView):
    """Pay for a course endpoint for iOS; checkout URL is emailed to the user."""

    serializer_class = serializers.PaymentForCourseSerializer

    def post(self, request, *args, **kwargs):
        req_ctx = {
            "request": request,
            "format": request.query_params.get("format"),
            "view": self.post,
            "is_ios": True,
        }
        serializer = serializers.PaymentForCourseSerializer(
            data=request.data, context=req_ctx
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        payment = serializer.instance
        course = payment.course
        send_payment_link.delay(
            to=payment.student.email,
            payment_link=serializer.checkout_url,
            course={
                "name": course.name,
                "code": course.code,
                "price": str(course.price),
            },
        )
        return response.Response(data=serializer.data, status=status.HTTP_200_OK)
