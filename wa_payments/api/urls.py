from django.urls import path

from . import views

urlpatterns = [
    path("create-dummy-payment/", views.CreateDummyPaymentView.as_view(), name="create_dummy_payment"),
    path("create-custom-payment/", views.CreateCustomPaymentView.as_view(), name="create_custom_payment"),
    path("list-payments/", views.ListPaymentAPIView.as_view(), name="payments_list"),
    path("pay-for-course/", views.PaymentForCourseAPIView.as_view(), name="course_payment"),
    path("course-ios/", views.IOSPaymentForCourseAPIView.as_view(), name="course_payment_ios"),
    path("webhook/", views.WebhookEndpointAPIView.as_view(), name="webhook_listen"),
]
