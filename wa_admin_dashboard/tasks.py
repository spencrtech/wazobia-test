import sentry_sdk
from celery import shared_task
from .utils import (
    send_admin_creation_email,
    send_staff_creation_email,
    send_superuser_creation_email,
)


@shared_task
def send_admin_creation_email_c_async(*args, **kwargs):
    return send_admin_creation_email(*args, **kwargs)


@shared_task
def send_staff_creation_email_c_async(*args, **kwargs):
    return send_staff_creation_email(*args, **kwargs)


@shared_task
def send_superuser_creation_email_c_async(*args, **kwargs):
    return send_superuser_creation_email(*args, **kwargs)


@shared_task
def call_send(msg):
    try:
        return msg.send()
    except Exception as e:
        sentry_sdk.capture_exception(e)
    return
