from django_filters import rest_framework as filters
from wa_courses.models import CourseRegistration


class EnrollmentOverviewFilter(filters.FilterSet):
    category_name = filters.CharFilter(
        field_name="course__category__name", lookup_expr="iexact", label="Matches The Passed Name"
    )

    class Meta:
        model = CourseRegistration
        fields = ["category_name"]
