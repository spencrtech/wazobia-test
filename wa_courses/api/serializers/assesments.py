from rest_framework import serializers
from wa_courses import models as courses_models


class StudentAssessmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = courses_models.StudentAssessment
        fields = "__all__"
