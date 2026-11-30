from typing import TypedDict, Any
from django.db import transaction

from rest_framework import serializers, generics as rest_generics, request as rest_request

UPDATE_METHODS = ["PUT", "PATCH"]


class SerializerContextType(TypedDict):
    request: rest_request.Request
    view: rest_generics.GenericAPIView
    format: Any


class ObjectInstance:
    def __init__(self, model):
        self.model = model

    def __call__(self, *args, **kwargs):
        return CustomListSerializer(model=self.model, *args, **kwargs)


class CustomListSerializer(serializers.ListSerializer):
    def __init__(self, *args, **kwargs):
        if kwargs.get("model"):
            setattr(self, "model", kwargs.pop("model"))

        super().__init__(*args, **kwargs)

    @transaction.atomic
    def create(self, validated_data):
        model = self.model
        datas = [model(**data) for data in validated_data]
        return model.objects.bulk_create(datas)
