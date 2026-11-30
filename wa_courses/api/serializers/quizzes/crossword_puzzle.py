from rest_framework import serializers
from wa_courses import models as courses_models, constants as courses_constants
from wa_courses.api import serializer_validators
from drf_spectacular.utils import extend_schema_field


class CrosswordUserSerializer(serializers.Serializer):
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    profile_photo = serializers.ImageField(read_only=True)


class QuizCrosswordCellSerializer(serializer_validators.CrosswordCellValidationMixin, serializers.ModelSerializer):
    class Meta:
        fields = "__all__"
        model = courses_models.QuizCrosswordPuzzleCell


class QuizWordAndHintSerializer(serializer_validators.WordAndHintValidationMixin, serializers.ModelSerializer):
    class Meta:
        fields = "__all__"
        model = courses_models.QuizWordAndHint
        extra_kwargs = {"starting_cell": {"required": True}, "cells": {"read_only": True}}


class QuizCrosswordPuzzleSerializer(serializers.ModelSerializer):
    cells = QuizCrosswordCellSerializer(many=True, read_only=True)
    words_and_hints = QuizWordAndHintSerializer(many=True, read_only=True)

    class Meta:
        model = courses_models.QuizCrosswordPuzzle
        fields = "__all__"

    def validate_quiz(self, value: courses_models.Quiz):
        if value.classification != courses_constants.CROSSWORD_PUZZLE:
            raise serializers.ValidationError("Quiz Must Be Crossword Puzzle")
        return value


class QuizCrosswordPuzzleAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = courses_models.QuizCrosswordPuzzleAttempt
        fields = "__all__"


class QuizCrosswordPuzzleAttemptTemplateSerializer(
    serializer_validators.QuizCrosswordPuzzleAttemptTemplateValidationMixin, serializers.ModelSerializer
):
    student_details = serializers.SerializerMethodField()
    opponent_details = serializers.SerializerMethodField()

    class Meta:
        model = courses_models.QuizCrosswordPuzzleAttemptTemplate
        fields = "__all__"
        extra_kwargs = {"opponent": {"required": False}}

    def create(self, validated_data):
        request = self.context["request"]
        if request.method == "POST":
            attempted = self.Meta.model.objects.filter(
                student=request.user,
                crossword_puzzle=validated_data.get("crossword_puzzle"),
                opponent=validated_data.get("opponent"),
            )
            if attempted.exists():
                return super().update(attempted.first(), validated_data)
        return super().create(validated_data)

    @extend_schema_field(CrosswordUserSerializer)
    def get_student_details(self, obj):
        return CrosswordUserSerializer(obj.student).data if obj.student else None

    @extend_schema_field(CrosswordUserSerializer)
    def get_opponent_details(self, obj):
        return CrosswordUserSerializer(obj.opponent).data if obj.opponent else None
