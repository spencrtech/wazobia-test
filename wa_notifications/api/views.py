from rest_framework import (
    generics as rest_generics,
    parsers as rest_parsers,
    permissions as rest_permissions,
    response as rest_response,
)

from wa_courses.api import permissions as courses_permissions

from . import serializers
from .. import models, mixins, notification_filters


class ListCreatePushNotificationAPIView(
    mixins.RequestMessageMixins, rest_generics.ListCreateAPIView
):
    serializer_class = serializers.PushNotificationSerializer
    queryset = models.PushNotification.objects.all()
    permission_classes = (
        rest_permissions.IsAuthenticated,
        courses_permissions.IsAdminOrSuperUser,
    )
    parser_classes = (rest_parsers.MultiPartParser, rest_parsers.JSONParser)

    filterset_class = notification_filters.PushNotificationFilter


class ListUserNotificationsAPIView(rest_generics.ListAPIView):
    serializer_class = serializers.UserNotificationSerializer
    queryset = models.UserNotification.objects.all()
    filterset_class = notification_filters.UserNotificationFilter

    def get_queryset(self):
        return models.UserNotification.objects.filter(user=self.request.user).order_by(
            "-created_at"
        )

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        unread_count = self.get_queryset().filter(is_read=False).count()
        response.data = {"unread_count": unread_count, **response.data}
        return response


class UpdateUserNotificationAPIView(rest_generics.UpdateAPIView):
    serializer_class = serializers.UserNotificationSerializer
    queryset = models.UserNotification.objects.all()

    def get_queryset(self):
        return models.UserNotification.objects.filter(user=self.request.user)


class SendFileToEmailAPIView(rest_generics.GenericAPIView):
    serializer_class = serializers.SendFileToEmailSerializer
    queryset = list()
    parser_classes = (
        rest_parsers.MultiPartParser,
        rest_parsers.JSONParser,
        rest_parsers.FormParser,
    )

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return rest_response.Response(serializer.data)
