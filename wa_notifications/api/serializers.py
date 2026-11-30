from django.contrib.auth import get_user_model
from rest_framework import serializers
from wa_gateway.tasks import send_mail_c_async
from .. import models as notifications_models, constants


class PushNotificationSerializer(serializers.ModelSerializer):
    device_type = serializers.ChoiceField(
        default=constants.ALL, choices=constants.DEVICE_TYPES
    )
    created_by = serializers.StringRelatedField()

    class Meta:
        model = notifications_models.PushNotification
        fields = "__all__"
        read_only_fields = ["created_by", "created_at", "updated_at", "user"]

    def create(self, validated_data):
        validated_data["created_by"] = self.context["request"].user
        instance = super().create(validated_data)

        instance.send_c_async_notification()

        return instance


class UserNotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = notifications_models.UserNotification
        fields = "__all__"
        read_only_fields = [
            "created_at",
            "updated_at",
            "user",
            "title",
            "message",
        ]


class SendFileToEmailSerializer(serializers.Serializer):
    users = serializers.ListField(
        child=serializers.PrimaryKeyRelatedField(
            queryset=get_user_model().objects.all()
        )
    )
    files = serializers.ListField(child=serializers.FileField())
    mimetype = serializers.CharField(required=False)

    def create(self, validated_data):
        return self.send(validated_data)

    def send(self, validated_data):
        files = validated_data["files"]
        users = validated_data["users"]
        mimetype = validated_data.get("mimetype")
        files_data = []
        for file in files:
            file_data = {
                "filename": file.name,
                "mimetype": mimetype or file.content_type,
                "data": file.read(),
            }
            files_data.append(file_data)
        emails = [user.email for user in users]
        send_mail_c_async.apply_async(
            args=(
                emails,
                "Wazobia Academy Document",
            ),
            kwargs=dict(
                files_data=files_data,
                template="documents.html",
                context={
                    "data": {
                        "name": get_name(email=emails[0], users=users),
                        "documents": ",".join(
                            [file["filename"] for file in files_data]
                        ),
                    }
                },
            ),
            serializer="pickle",
        )
        return self.data


def get_name(email, users):
    for user in users:
        if user.email == email:
            print(user.first_name)
            return user.first_name
    return email
