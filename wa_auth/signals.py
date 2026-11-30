from django.db.models.signals import post_save, pre_save
from django.core import mail
from django.conf import settings
from django.dispatch import receiver
from concurrent.futures.thread import ThreadPoolExecutor
from . import models


@receiver(pre_save, sender=models.CustomUser)
def replace_user_profile_photo(sender, instance, **kwargs):
    if not instance.id or not instance.profile_photo:
        return False

    if ("warrior-7631678_1280_cvts6c.jpg" in instance.profile_photo.name) or (
        "default.jpg" in instance.profile_photo.name
    ):
        return False

    try:
        old = sender.objects.get(id=instance.id)
    except sender.DoesNotExist:
        return False
    
    if not old.profile_photo:
        return False

    if not (old.profile_photo.name == instance.profile_photo.name):
        old.profile_photo.delete(save=False)


@receiver(post_save, sender=models.ContactUs)
def mail_signal_sender(sender, instance, created, **kwargs):
    if not created and instance.response and not instance.response_sent:
        email_content = mail.EmailMultiAlternatives(
            f"Reply To {instance.email} on Wazobia Academy.",
            body=(f"{instance.response}"),
            to=[instance.email],
        )
        if settings.USE_THREADS_FOR_NON_BLOCKING:
            with ThreadPoolExecutor(max_workers=1) as executor:
                executor.submit(email_content.send)
        else:
            email_content.send()
        instance.response_sent = True
        instance.save()
