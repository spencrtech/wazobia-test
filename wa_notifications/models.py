from django.db import models
from django.contrib.auth import get_user_model

from fcm_django.models import FCMDevice
from firebase_admin.messaging import Notification, Message

from wa_gateway.utils import thumbnail_image

from .constants import DEVICE_TYPES, ALL, ANDRIOD, WEB, IOS
from .generics import GenericModel


User = get_user_model()


class PushNotification(GenericModel):
    title = models.CharField(max_length=250)
    message = models.TextField(max_length=300)
    image = models.ImageField(null=True)
    device_type = models.CharField(max_length=20, choices=DEVICE_TYPES, default=ALL)
    created_by = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="push_notifications", null=True
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="notifications",
        blank=True,
        null=True,
        help_text="Specific Notifications Could Be Sent To This User Only",
    )

    class Meta(GenericModel.Meta):
        abstract = False

    def __str__(self):
        return "Push Notifcations devices of type %s" % self.device_type

    def send_notification(self, filters: dict = {}, **context):
        """Send Out Notification To Devices

        :param filters: The Django Query Filter For The FCM Devices
        :type filters: dict

        :param **context: The Context To Pass in As Message Data
        :type **context: kwargs
        """
        notification_data = {"title": self.title, "body": self.message}

        if self.image:
            notification_data["image"] = self.image.url

        message = Message(notification=Notification(**notification_data), data=context)

        device_type = self.device_type
        users_without_push = User.objects.filter(
            allow_push_notification=False
        ).values_list("id", flat=True)
        if self.user:
            users_without_push = users_without_push.exclude(id=self.user.id)

        devices = FCMDevice.objects.filter(
            ~models.Q(user__id__in=users_without_push)
        ).filter(**filters)

        if self.user:
            devices = devices.filter(user__id=self.user.id).filter(
                ~models.Q(user__id__in=users_without_push)
            )

        if ALL == device_type:
            devices.send_message(message)

        elif ANDRIOD == device_type:
            devices.filter(type=ANDRIOD).send_message(message)

        elif WEB == device_type:
            devices.filter(type=WEB).send_message(message)

        elif IOS == device_type:
            devices.filter(type=IOS).send_message(message)

        else:
            devices.all().send_message(message)

    def save(self, *args, **kwargs):
        if img := self.image:
            self.image = thumbnail_image(img, (512, 256))
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.image:
            self.image.delete(save=False)
        return super().delete(*args, **kwargs)

    def send_c_async_notification(self, filters={}, **context):
        from .tasks import call_send_notification

        call_send_notification.apply_async(
            args=(self,),
            kwargs={**context, "filters": filters},
            serializer="pickle",
        )


class UserNotification(GenericModel):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="user_notifications"
    )
    title = models.CharField(max_length=250)
    message = models.TextField(max_length=300)
    is_read = models.BooleanField(default=False)

    class Meta(GenericModel.Meta):
        db_table = "user_notification"

        abstract = False

    def __str__(self):
        return f"Notification for {self.user.email} - {self.title}"
