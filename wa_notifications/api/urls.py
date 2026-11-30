from django.urls import path

from . import views

urlpatterns = [
    path(
        "list-create-push-notifications/",
        views.ListCreatePushNotificationAPIView.as_view(),
        name="list_create_push_notifications",
    ),
    path("send-file-to-email/", views.SendFileToEmailAPIView.as_view(), name="send-file-to-email"),
    path(
        "list-user-notifications/",
        views.ListUserNotificationsAPIView.as_view(),
        name="list_user_notifications",
    ),
    path(
        "update-user-notification/<int:pk>/",
        views.UpdateUserNotificationAPIView.as_view(),
        name="update_user_notification",
    ),
]
