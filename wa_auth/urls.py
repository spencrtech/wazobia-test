from django.urls import path
from rest_framework import permissions, routers
from rest_framework_simplejwt.views import (
    TokenRefreshView,
)
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from .views import (
    RegisterView,
    LoginView,
    LogoutView,
    PasswordResetViewSet,
    ForgotPassword,
    ActivateUser,
    UserListView,
    UserDetailView,
    CertificateListCreateView,
    CertificateDetailView,
    BadgeListCreateView,
    BadgeDetailView,
    ResendConfirmation,
    UpdateUserDetailAPIView,
    CreateContactUsAPIView,
    ListContactUsAPIView,
    ReplyContactAPIView,
    ForgotPasswordOTPCreateAPIView,
    VerifyForgotPasswordOTPAPIView,
    ChangePasswordView,
    UserChangePasswordAPIView,
    UserDeleteAPIView,
    UserSecurityQuestionViewSet,
    AdminUserManageAPIView,
    RevokeAdminAPIView,
)

router = routers.DefaultRouter()
schema_view = get_schema_view(
    openapi.Info(
        title="Wazobia Academy API",
        default_version="v1",
        description="Wazobia API Documentation",
        terms_of_service="https://www.google.com/policies/terms/",
        contact=openapi.Contact(email="Code Entreprenuer"),
        license=openapi.License(name="BSD License"),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

router.register(
    r"user-security-questions",
    UserSecurityQuestionViewSet,
    basename="user-security-questions",
)
urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="login"),
    path("user-list/", UserListView.as_view(), name="user_list"),
    path("user-data/", UserDetailView.as_view(), name="user_detail"),
    path(
        "update-user-detail/<uuid:user_id>/",
        UpdateUserDetailAPIView.as_view(),
        name="user_detail_update",
    ),
    path(
        "certificates-list-create/",
        CertificateListCreateView.as_view(),
        name="certificate-list-create",
    ),
    path(
        "certificates/<str:id>/",
        CertificateDetailView.as_view(),
        name="certificate-detail",
    ),
    path(
        "badges-list-create/", BadgeListCreateView.as_view(), name="badge-list-create"
    ),
    path("badges/<str:id>/", BadgeDetailView.as_view(), name="badge-detail"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("activate-user/", ActivateUser.as_view(), name="activate_user"),
    path("reset-password/", PasswordResetViewSet.as_view(), name="password_reset"),
    path("change-password/", ChangePasswordView.as_view(), name="change_password"),
    path("forgot-password/", ForgotPassword.as_view(), name="forgot_password"),
    path(
        "resend-confirmation/", ResendConfirmation.as_view(), name="resend_confirmation"
    ),
    path("logout/", LogoutView.as_view(), name="logout"),
    path(
        "create-contact-us/", CreateContactUsAPIView.as_view(), name="create-contact-us"
    ),
    path("list-contact-us/", ListContactUsAPIView.as_view(), name="contact-us-list"),
    path(
        "reply-contact-us/<int:contact_id>/",
        ReplyContactAPIView.as_view(),
        name="contact_us_reply",
    ),
    path(
        "forgot-password/otp/",
        ForgotPasswordOTPCreateAPIView.as_view(),
        name="forgot_password_using_otp",
    ),
    path(
        "verify-forgot-password/otp/",
        VerifyForgotPasswordOTPAPIView.as_view(),
        name="verify_forgot_password_using_otp",
    ),
    path(
        "user-change-password/",
        UserChangePasswordAPIView.as_view(),
        name="user_change_password",
    ),
    path("delete-user/", UserDeleteAPIView.as_view(), name="user_delete"),
    path(
        "admin/manage-user/<uuid:user_id>/",
        AdminUserManageAPIView.as_view(),
        name="admin_manage_user",
    ),
    path(
        "admin/revoke-admin/<uuid:user_id>/",
        RevokeAdminAPIView.as_view(),
        name="admin_revoke_admin",
    ),
]

urlpatterns += router.urls
