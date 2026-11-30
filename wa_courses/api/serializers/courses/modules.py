from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from wa_courses import models as courses_models
from ..quizzes import QuizSerializer


class CourseModuleContentSerializer(serializers.ModelSerializer):
    image_filename = serializers.SerializerMethodField()

    class Meta:
        model = courses_models.ModuleContent
        fields = [
            "id",
            "image_content",
            "order",
            "video",
            "text",
            "module",
            "image_filename",
            "video_transcript",
        ]
        extra_kwargs = {
            "text": {
                "required": False
            }
        }
        read_only_fields = ["id", "video_transcript"]

    @extend_schema_field(OpenApiTypes.STR)
    def get_image_filename(self, obj):
        return obj.image_content.name


class CourseModuleSerializer(serializers.ModelSerializer):
    contents = CourseModuleContentSerializer(read_only=True, many=True)
    quizzes = QuizSerializer(many=True, read_only=True)
    has_quiz = serializers.BooleanField(read_only=True)

    id = serializers.IntegerField(read_only=True)

    class Meta:
        model = courses_models.Module
        fields = ["id", "title", "course", "contents", "quizzes", "has_quiz"]
        read_only_fields = ["has_quiz"]
