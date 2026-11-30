from django_filters import rest_framework as filters
from . import models


class PushNotificationFilter(filters.FilterSet):
    class Meta:
        model = models.PushNotification
        fields = ["title"]

class UserNotificationFilter(filters.FilterSet):
    class Meta:
        model = models.UserNotification
        fields = ["is_read", "title"]