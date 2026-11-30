from rest_framework import serializers
from wa_courses import models as courses_models
from wa_courses.api import serializer_validators


class QWordGroupSerialializer(serializers.ModelSerializer):
    class Meta:
        model = courses_models.QWordGroup
        fields = "__all__"


class QMemoryMatchSerializer(serializer_validators.QMemoryMatchValidationMixin, serializers.ModelSerializer):
    words_and_definitions = QWordGroupSerialializer(many=True, read_only=True)

    class Meta:
        model = courses_models.QMemoryMatch
        fields = "__all__"


class QMemoryMatchAttemptSerializer(
    serializer_validators.QMemoryMatchAttemptValidationMixin, serializers.ModelSerializer
):
    class Meta:
        model = courses_models.QMemoryMatchAttempt
        fields = "__all__"
