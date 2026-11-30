from django.urls import path, include


urlpatterns = [
    path("api/", include("wa_payments.api.urls")),
]
