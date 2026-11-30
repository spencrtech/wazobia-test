import requests
import sentry_sdk
from django.utils import timezone
from django.db import models
from django.conf import settings

from dateutil.relativedelta import relativedelta

from .constants import PAYMENT_MODEL_STATUS_TYPES, PENDING, SUCCESS, FAILED
from .generics import GenericModel
from .managers import PaymentManager

import decimal

# Create your models here.


class Payment(GenericModel):
    status = models.CharField(
        max_length=20, choices=PAYMENT_MODEL_STATUS_TYPES, default=PENDING
    )
    amount = models.DecimalField(decimal_places=3, max_digits=10, default=0)
    course = models.ForeignKey(
        "wa_courses.Course",
        on_delete=models.SET_NULL,
        related_name="payments",
        null=True,
    )
    reference = models.CharField(max_length=255, default="")
    channel = models.TextField(null=True)
    access_code = models.TextField(null=True)
    currency = models.CharField(max_length=15, null=True)
    fees = models.DecimalField(
        decimal_places=3, max_digits=10, default=decimal.Decimal("0.00")
    )
    bank = models.CharField(max_length=120, null=True)
    customer_id = models.TextField(null=True)
    customer_code = models.TextField(null=True)
    ip_address = models.GenericIPAddressField(
        null=True, help_text="The IP Address of the where the payment was initiated"
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="payments",
        null=True,
    )

    objects = PaymentManager()

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["course", "student"],
                name="unique_student_course_PAYMENT",
                condition=models.Q(status=SUCCESS),
            ),
            models.UniqueConstraint(
                fields=["reference"],
                name="unique_nonempty_payment_reference",
                condition=~models.Q(reference=""),
            ),
        ]

    def __str__(self) -> str:
        return f"PAYMENT {self.status}"

    def clean(self):
        from django.core.exceptions import ValidationError

        if not self.student.is_student:
            raise ValidationError("User Is not a student.")
        return super().clean()

    @classmethod
    def get_overview(cls, **filters):
        this_month = timezone.now().date().replace(day=1)
        last_month = this_month + relativedelta(months=-1)

        agg = cls.objects.filter(**filters).aggregate(
            total_failed_amount=models.functions.Coalesce(
                models.Sum("amount", filter=models.Q(status=FAILED)),
                decimal.Decimal("0.00"),
            ),
            total_pending_amount=models.functions.Coalesce(
                models.Sum("amount", filter=models.Q(status=PENDING)),
                decimal.Decimal("0.00"),
            ),
            total_success_amount=models.functions.Coalesce(
                models.Sum("amount", filter=models.Q(status=SUCCESS)),
                decimal.Decimal("0.00"),
            ),
            total_amount=models.functions.Coalesce(
                models.Sum("amount"), decimal.Decimal("0.00")
            ),
            trsc_volume=models.functions.Coalesce(models.Count("id"), 0),
            pending_count=models.functions.Coalesce(
                models.Count("id", filter=models.Q(status=PENDING)), 0
            ),
            success_count=models.functions.Coalesce(
                models.Count("id", filter=models.Q(status=SUCCESS)), 0
            ),
            failed_count=models.functions.Coalesce(
                models.Count("id", filter=models.Q(status=FAILED)), 0
            ),
            total_amount_this_month=models.functions.Coalesce(
                models.Sum(
                    "amount",
                    filter=models.Q(status=SUCCESS),
                ),
                0,
                output_field=models.DecimalField(max_digits=18, decimal_places=2),
            ),
            total_amount_last_month=(
                models.functions.Coalesce(
                    models.Sum(
                        "amount",
                        filter=models.Q(
                            created_at__date__lt=models.Value(this_month),
                            status=SUCCESS,
                        ),
                    ),
                    0,
                    output_field=models.DecimalField(max_digits=18, decimal_places=2),
                )
            ),
        )
        total_amount_this_month = agg["total_amount_this_month"]
        total_amount_last_month = agg["total_amount_last_month"]

        agg["percentage_amt_inc_per_month"] = percentage_change(
            total_amount_last_month, total_amount_this_month
        )

        return agg

    def update_to_success(self):
        return self

    @property
    def paystack_status(self):
        """
        Returns paystack status if success else returns `None`.


        """
        if not self.reference:
            return

        url = f"https://api.paystack.co/transaction/verify/{self.reference}"

        resp = requests.get(
            url,
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer %s" % settings.PAYSTACK_SECRET_KEY,
            },
        )
        if resp.status_code != 200:
            return

        return resp.json()

    def push_notification(self):
        from wa_notifications.models import PushNotification, UserNotification

        description = (
            f"Your payment of ₦{self.amount:.2f} was successful. Thank you for your purchase."
            if self.status == "SUCCESS"
            else f"We're awaiting confirmation for your payment of ₦{self.amount:,.2f}. This may take a few minutes."
        )
        if self.status == "FAILED":
            description = "Your payment could not be completed. Please try again or use a different payment method."
        notification_title = (
            f"{self.status.title()} Payment {self.course.name}: #{self.id}"
        )
        p_notification = PushNotification(
            title=notification_title[:61],
            message=description,
            user=self.student,
            device_type="ALL",
        )
        if self.status == "SUCCESS":
            try:
                UserNotification.objects.create(
                    user=p_notification.user,
                    title=notification_title,
                    message=description,
                )
            except Exception as e:
                sentry_sdk.capture_exception(e)
        try:
            PushNotification.send_c_async_notification(p_notification)  # Monkey Patched
            return True
        except Exception as e:
            sentry_sdk.capture_exception(e)
            return False


def percentage_change(old, new):
    """
    Calculate percentage change from old to new safely.

    Args:
        old (int|float|None): Previous value
        new (int|float|None): Current value

    Returns:
        float: Percentage change rounded to 2 decimals
    """
    # Treat None as 0
    old_val = old if old is not None else 0
    new_val = new if new is not None else 0

    if old_val == 0:
        # Avoid division by zero
        return round(new_val * 100, 2) if new_val != 0 else 0.0
    else:
        return round(((new_val - old_val) / old_val) * 100, 2)
