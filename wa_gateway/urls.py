from django.contrib import admin
from django.urls import path, include
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse

from rest_framework.routers import DefaultRouter

from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from fcm_django.api.rest_framework import FCMDeviceViewSet, FCMDeviceAuthorizedViewSet

from .views import login_view

routers = DefaultRouter()

routers.register(r"authorized", FCMDeviceAuthorizedViewSet)
routers.register(r"unauthorized", FCMDeviceViewSet, basename="fcmdevicenouser")


urlpatterns = [
    path("health/", lambda request: JsonResponse({"status": "ok"}), name="health"),
    path("", login_view, name="api-login"),
    path(settings.ADMIN_URL, admin.site.urls),
    path("wa-auth/", include("wa_auth.urls")),
    path("wa_feeds/", include("wa_feeds.urls")),
    path("wa-courses/", include("wa_courses.urls")),
    path("wa-payments/", include("wa_payments.urls")),
    path("wa-notifications/", include("wa_notifications.urls")),
    path("wa-admin-dashboard/", include("wa_admin_dashboard.urls")),
    # SPECTACULAR API VIEWS
    path("schema/", login_required(SpectacularAPIView.as_view()), name="schema"),
    path("schema/swagger/", login_required(SpectacularSwaggerView.as_view(url_name="schema")), name="swagger_schema"),
    # FCM DJANGO VIEWS
    path("wa-web-push/", include(routers.urls)),
]

# DJ-REST_AUTH
if settings.ALLOW_DJ_REST_AUTH:
    urlpatterns.append(
        path("dj-rest-auth/", include("dj_rest_auth.urls")),
    )
if settings.ALLOW_DJ_REST_REGISTER:
    urlpatterns.append(path("dj-rest-register/", include("dj_rest_auth.registration.urls")))

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
