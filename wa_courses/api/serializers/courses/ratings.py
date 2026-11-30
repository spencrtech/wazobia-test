from rest_framework import serializers, exceptions
from wa_courses import models as courses_models


class RatingUserSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    first_name = serializers.CharField(read_only=True)
    last_name = serializers.CharField(read_only=True)
    profile_photo = serializers.ImageField(read_only=True)


class CourseRatingSerializer(serializers.ModelSerializer):
    user_details = RatingUserSerializer(source="user", read_only=True)

    class Meta:
        model = courses_models.CourseRating
        fields = "__all__"
        read_only_fields = ["id", "user"]

    def create(self, validated_data):
        course = validated_data["course"]
        user = self.context["request"].user
        validated_data["user"] = self.context["request"].user
        course_ratings = self.Meta.model.objects.filter(user=user, course=course)
        if course_ratings.exists():
            return self.update(course_ratings.first(), validated_data)
        return super().create(validated_data)

    def validate(self, attrs):
        validated_data = super().validate(attrs)
        course = validated_data["course"]
        user = self.context["request"].user
        registration_exists = course.student_registrations.filter(student=user).exists()
        if not registration_exists:
            raise exceptions.PermissionDenied(
                "You have not yet registered for this course",
                code="no_course_registration",
            )

        return validated_data


class ModifyCourseRatingSerializer(serializers.ModelSerializer):
    class Meta:
        model = courses_models.CourseRating
        fields = "__all__"
        read_only_fields = ["user", "course"]
