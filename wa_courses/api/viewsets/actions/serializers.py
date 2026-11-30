import secrets
from django.db import transaction
from rest_framework import serializers
from wa_courses import models as courses_models
from wa_courses.api import serializer_validators


class BulkActionCellListSerializer(serializers.ListSerializer):
    @transaction.atomic
    def update(self, instance, validated_data):
        return super().update(instance, validated_data)

    @transaction.atomic
    def create(self, validated_data):
        return super().create(validated_data)

    def validate(self, attrs):
        crossword = self.context["crossword"]
        expected_count = crossword.row_count * crossword.col_count
        remaining_space = expected_count - crossword.cells.count()
        if remaining_space - len(attrs) < 0:
            raise serializers.ValidationError(f"Total space remaning is: {remaining_space}")
        return super().validate(attrs)


class ActionCreateCellSerializer(serializer_validators.CrosswordCellValidationMixin, serializers.ModelSerializer):
    can_match_with = serializers.PrimaryKeyRelatedField(
        queryset=courses_models.QuizCrosswordPuzzleCell.objects.all(), many=True
    )

    class Meta:
        fields = "__all__"
        model = courses_models.QuizCrosswordPuzzleCell
        read_only_fields = ["crossword"]
        list_serializer_class = BulkActionCellListSerializer

    def create(self, validated_data):
        validated_data["crossword"] = self.context["crossword"]
        return super().create(validated_data)


class ActionWordAndHintSerializer(serializer_validators.WordAndHintValidationMixin, serializers.ModelSerializer):
    class Meta:
        fields = "__all__"
        model = courses_models.QuizWordAndHint
        read_only_fields = ["puzzle"]
        extra_kwargs = {"starting_cell": {"required": True}, "cells": {"read_only": True}}

    def create(self, validated_data):
        validated_data["puzzle"] = self.context["crossword"]
        return super().create(validated_data)


class BulkWordGroupListSerializer(serializers.ListSerializer):
    @transaction.atomic
    def update(self, instance, validated_data):
        instances_mapping = {ins.pk: ins for ins in instance}
        data_mapping = {data.pop("id", secrets.token_hex()): data for data in validated_data}
        ret = []
        print(data_mapping)
        for pk, data in data_mapping.items():
            ins = instances_mapping.get(pk)
            if ins:
                ret.append(self.child.update(ins, data))
        return ret

    @transaction.atomic
    def create(self, validated_data):
        return super().create(validated_data)


class AQWordGroupSerializer(serializers.ModelSerializer):
    class Meta:
        list_serializer_class = BulkWordGroupListSerializer
        model = courses_models.QWordGroup
        exclude = ["memory_match"]

    def create(self, validated_data):
        validated_data["memory_match"] = self.context["memory_match"]
        return super().create(validated_data)


class AQWordGroupUpdateSerializer(serializers.ModelSerializer):
    memory_match = serializers.PrimaryKeyRelatedField(read_only=True)
    class Meta:
        list_serializer_class = BulkWordGroupListSerializer
        model = courses_models.QWordGroup
        fields = "__all__"
        extra_kwargs = {"id": {"required": True, "read_only": False}}
