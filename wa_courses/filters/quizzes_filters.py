import django_filters.rest_framework as filters
from .. import models


class QuizFilter(filters.FilterSet):
    drafted = filters.BooleanFilter(field_name="is_drafted", label="Is Quiz Drafted ?")

    class Meta:
        model = models.Quiz
        fields = ["classification", "drafted"]


class QuickFireQuestionAttemptFilter(filters.FilterSet):
    class Meta:
        model = models.QuickFireQuestionAttempt
        fields = ["quiz"]
