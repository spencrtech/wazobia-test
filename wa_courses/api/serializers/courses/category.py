from rest_framework import serializers
from wa_courses import models as courses_models


class CourseCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = courses_models.CourseCategory
        fields = "__all__"
