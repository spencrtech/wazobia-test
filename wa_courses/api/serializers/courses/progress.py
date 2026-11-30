from rest_framework import serializers, exceptions
from wa_courses import models as courses_models


class CourseModuleContentProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = courses_models.ModuleContentProgress
        fields = "__all__"
        read_only_fields = ["course_registration", "student"]

    def validate(self, attrs):
        student = self.context["request"].user
        module_content = attrs["module_content"]
        course = attrs["course"]
        test_data = self.Meta.model.objects.filter(
            student=student, module_content=module_content, course=course
        )

        if test_data.exists():
            raise exceptions.ValidationError(
                "Progress With The Passed In Data Already Existed"
            )
        return super().validate(attrs)

    def validate_course(self, value):
        student = self.context["request"].user
        if not courses_models.CourseRegistration.objects.filter(
            course=value, student=student
        ).exists():
            raise serializers.ValidationError(
                "A registration for this course does not exists for student."
            )
        return value

    def create(self, validated_data):
        student = self.context["request"].user
        course = validated_data["course"]
        course_registration = courses_models.CourseRegistration.objects.filter(
            course=course, student=student
        ).first()
        validated_data["course_registration"] = course_registration
        validated_data["student"] = student
        instance = super().create(validated_data)
        return instance


class ModifyCourseModuleContentProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = courses_models.ModuleContentProgress
        fields = "__all__"
        read_only_fields = ["id", "module_content", "course_registration", "student"]


class CourseProgressSerializer(serializers.ModelSerializer):
    contents_progress = CourseModuleContentProgressSerializer(many=True, read_only=True)

    class Meta:
        model = courses_models.CourseProgress
        fields = "__all__"
        read_only_fields = ["course_registration", "student"]

    def create(self, validated_data):
        user = self.context["request"].user
        course = validated_data["course"]
        course_registration = courses_models.CourseRegistration.objects.get(
            course=course, student=user
        )
        validated_data["student"] = user
        validated_data["course_registration"] = course_registration
        instance = super().create(validated_data)
        return instance

    def validate_course(self, value):
        user = self.context["request"].user
        if not courses_models.CourseRegistration.objects.filter(
            course=value, student=user
        ).exists():
            raise serializers.ValidationError(
                "A registration for this course does not exists for student."
            )
        model_instances = self.Meta.model.objects.filter(student=user, course=value)
        if model_instances.exists():
            raise serializers.ValidationError(
                "You already have a progress created for this course"
            )
        return value


class ModifyCourseProgressSerializer(serializers.ModelSerializer):
    contents_progress = CourseModuleContentProgressSerializer(many=True, read_only=True)
    total_contents = serializers.IntegerField(read_only=True)
    total_read_contents = serializers.IntegerField(read_only=True)
    progress_percentage = serializers.DecimalField(
        max_digits=5, decimal_places=2, read_only=True
    )

    class Meta:
        model = courses_models.CourseProgress
        fields = [
            "id",
            "course",
            "student",
            "checked",
            "exam_completed",
            "contents_progress",
            "exam_attempt_count",
            "total_contents",
            "progress_percentage",
            "total_read_contents",
        ]
        read_only_fields = ["student", "course", "id", "course_registration"]

    def update(self, instance, validated_data):
        if validated_data.get("course"):
            user = self.context["request"].user
            course = validated_data["course"]
            course_registration = courses_models.CourseRegistration.objects.get(
                course=course, student=user
            )
            validated_data["course_registration"] = course_registration
        instance = super().update(instance, validated_data)
        return instance

    def validate_course(self, value):
        user = self.context["request"].user
        if not courses_models.CourseRegistration.objects.filter(
            course=value, student=user
        ).exists():
            raise serializers.ValidationError(
                "A registration for this course does not exists for student."
            )
        return value
