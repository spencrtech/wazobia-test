from django.dispatch import receiver
from django.db.models.signals import post_save, pre_delete

from wa_notifications.models import PushNotification

from . import models, utils


@receiver(pre_delete, sender=models.ModuleContent)
def handle_byte_data_deletion(sender, instance, **kwargs):
    utils.delete_s3_files_field(instance, "image_content", "video")


@receiver(pre_delete, sender=models.Course)
def course_byte_deletion(sender, instance, **kwargs):
    utils.delete_s3_files_field(instance, "image", "video_preview")


@receiver(post_save, sender=models.Course)
def new_available_course_notification(sender, instance, created, **kwds):
    if not created and instance.is_available and not instance.push_notification_sent:
        push_notification = PushNotification(
            title=f"New Course: {instance.name}",
            message=f"""Hello,

We are excited to announce that a new course titled "{instance.name}" has just been added to Wazobia Academy!

Don't miss out on the opportunity to enhance your skills and keep up with the latest trends in {instance.category.name if instance.category else "General"}.

Best regards,
Wazobia Academy.
""",
            image=instance.image,
        )
        push_notification.save()
        push_notification.send_c_async_notification()
        instance.push_notification_sent = True
        instance.save()
