from django_filters import rest_framework as filters
from django.contrib.auth import get_user_model
from django.db.models import Q, Value, F
from django.db.models.functions import Concat


class UserListFilters(filters.FilterSet):
    search = filters.CharFilter(method="search_method")

    class Meta:
        model = get_user_model()
        fields = [
            "is_admin",
            "is_student",
            "is_staff",
            "is_superuser",
            "is_active",
            "email",
            "is_deleted",
            "search",
        ]

    def search_method(self, queryset, name, value):
        if not value:
            return queryset
        return queryset.annotate(
            full_name=Concat(F("first_name"), Value(" "), F("last_name"))
        ).filter(
            Q(email__icontains=value)
            | Q(first_name__icontains=value)
            | Q(last_name__icontains=value)
            | Q(full_name__icontains=value)
        )
