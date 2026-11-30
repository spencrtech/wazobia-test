from django.urls import path, include

urlpatterns = [
    path("api/", include("wa_admin_dashboard.api.urls")),
]
