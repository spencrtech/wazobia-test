from celery import shared_task


@shared_task
def send_push_notification_async(notification_id):
    from .models import PushNotification

    try:
        notification = PushNotification.objects.get(id=notification_id)
        notification.send_notification()
    except PushNotification.DoesNotExist:
        pass


@shared_task
def call_send_notification(notification, filters={}, **context):
    try:
        notification.send_notification(filters, **context)
    except Exception:
        pass
