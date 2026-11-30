from django_filters import rest_framework as filters

from . import models


class PaymentFilter(filters.FilterSet):
    amount_gte = filters.NumberFilter(field_name="amount", lookup_expr="gte")
    amount_lte = filters.NumberFilter(field_name="amount", lookup_expr="lte")
    student_name = filters.CharFilter(field_name="student__name", lookup_expr="exact")

    class Meta:
        model = models.Payment
        fields = [
            "amount",
            "course",
            "status",
            "student",
            "amount_gte",
            "reference",
            "ip_address",
            "amount_lte",
            "course_registration",
            "student_name",
        ]
