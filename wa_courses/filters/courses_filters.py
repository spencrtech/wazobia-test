import django_filters.rest_framework as filters
from django.contrib.auth import get_user_model
from django.db.models import Q

from .. import models, constants


class StudentExamFilters(filters.FilterSet):
    class Meta:
        model = get_user_model()
        fields = ["email"]


class ExamQuestionAttemptFilter(filters.FilterSet):
    student_email = filters.CharFilter(
        field_name="student__email", lookup_expr="exact", label="Exact Email"
    )
    student_email__in = filters.CharFilter(
        field_name="student__email", lookup_expr="icontains", label="In Student Email"
    )

    class Meta:
        model = models.CourseExamQuestionAttempt
        fields = ["student", "student_email", "student_email__in", "exam"]


class CourseFilter(filters.FilterSet):
    available = filters.BooleanFilter(
        field_name="is_available", label="Is Course Available?"
    )
    # Alias matching the model field name / frontend contract.
    is_available = filters.BooleanFilter(field_name="is_available", label="Is Course Available?")
    name = filters.CharFilter(field_name="name", label="Exact Course name")
    name__in = filters.CharFilter(
        field_name="name", lookup_expr="icontains", label="chars or words in name"
    )
    category_name = filters.CharFilter(
        field_name="category__name",
        lookup_expr="icontains",
        label="Word or Chars In Category Name",
    )
    drafted = filters.BooleanFilter(
        field_name="is_drafted", label="Is Course Drafted ?"
    )
    # Alias matching the model field name / frontend contract.
    is_drafted = filters.BooleanFilter(field_name="is_drafted", label="Is Course Drafted ?")
    quiz_type = filters.ChoiceFilter(
        field_name="quizzes__classification",
        label="My Quiz Type",
        choices=constants.MODEL_QUIZ_CLASSIFICATIONS,
    )
    search = filters.CharFilter(method="search_method")

    class Meta:
        model = models.Course
        fields = [
            "available",
            "is_available",
            "name",
            "name__in",
            "category",
            "drafted",
            "is_drafted",
            "quiz_type",
            "search",
        ]

    def search_method(self, queryset, name, value):
        if not value:
            return queryset
        return queryset.filter(
            Q(name__icontains=value)
            | Q(description__icontains=value)
            | Q(code__icontains=value)
        )


class CourseExamFilter(filters.FilterSet):
    class Meta:
        model = models.CourseExam
        fields = {"title": ["exact", "icontains"]}


class CourseCategoryFilter(filters.FilterSet):
    search = filters.CharFilter(
        field_name="name",
        lookup_expr="icontains",
        label="Search By Course Category Name",
    )

    class Meta:
        model = models.CourseCategory
        fields = ["search"]
