from rest_framework import serializers, exceptions
from wa_courses import models as courses_models
from ..utils import SerializerContextType


class CourseCommentSerializer(serializers.ModelSerializer):
    context: SerializerContextType
    user = serializers.PrimaryKeyRelatedField(read_only=True)
    user_ratings = serializers.FloatField(read_only=True)

    class Meta:
        model = courses_models.CourseComment
        fields = "__all__"
        read_only_fields = ["user_ratings"]

    def validate(self, attrs):
        course = attrs["course"]
        req = self.context["request"]
        user = self.context["request"].user
        course_comments = self.Meta.model.objects.filter(course=course, user=user)
        if req.method == "POST":
            if course_comments.exists():
                raise serializers.ValidationError("You are not allowed to make another comment.")
        if not (user.is_admin or user.is_staff or user.is_superuser):
            registration_exists = course.student_registrations.filter(student=user).exists()
            if not registration_exists:
                raise exceptions.PermissionDenied(
                    "You need to register for this course before you can comment", code="no_course_registration"
                )
        return super().validate(attrs)

    def create(self, validated_data):
        if validated_data.get("user", None) is None:
            validated_data["user"] = self.context["request"].user
        return super().create(validated_data)
