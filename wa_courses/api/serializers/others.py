from django.contrib.auth import get_user_model
from rest_framework import serializers
from wa_auth import models as auth_models

User = get_user_model()
UPDATE_METHODS = ["PUT", "PATCH"]


class ReadOnlyUserRolesSerializer(serializers.ModelSerializer):
    class Meta:
        model = auth_models.UserRole
        fields = "__all__"


class ReadOnlyUserSerializer(serializers.ModelSerializer):
    user_roles = ReadOnlyUserRolesSerializer(many=True, read_only=True)

    class Meta:
        model = User
        exclude = ["password", "user_permissions", "groups"]
