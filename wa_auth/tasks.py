import sentry_sdk
from celery import shared_task


@shared_task
def call_send(msg):
    try:
        msg.send()
    except Exception as e:
        sentry_sdk.capture_exception(e)
