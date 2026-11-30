from django.core.mail import send_mail as django_mail
from celery import shared_task


@shared_task
def send_mail_c_async(*args, **kwargs):
    from .utils import send_mail

    return send_mail(*args, **kwargs)

@shared_task
def send_django_mail_c_async(*args, **kwargs):
    return django_mail(*args, **kwargs)
