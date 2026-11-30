from django.conf import settings
from rest_framework import serializers
from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework.exceptions import APIException
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.template.loader import render_to_string
from .models import (
    Certificate,
    Badge,
    ContactUs,
    UserRole,
    ForgotPasswordOTP,
    UserSecurityQuestion,
)
from wa_courses.api import serializers as courses_serializers
from wa_gateway.tasks import send_django_mail_c_async

User = get_user_model()


class AccountNotVerifiedError(APIException):
    status_code = 401
    default_detail = "Account Is Not Verified"
    default_code = "account_not_verified"


class CustomTokenRefreshSerializer(TokenRefreshSerializer):
    pass


class NotificationsDetailSerializer(serializers.Serializer):
    total_notifications = serializers.IntegerField()
    unread_notifications = serializers.IntegerField()


class UserSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)
    first_name = serializers.CharField(max_length=50)
    last_name = serializers.CharField(max_length=50)
    role = serializers.ChoiceField(
        choices=(
            ("student", "student"),
            ("admin", "admin"),
        ),
        read_only=True,
    )
    password = serializers.CharField(max_length=68, min_length=6, write_only=True)
    last_login = serializers.DateTimeField(read_only=True)
    date_joined = serializers.DateTimeField(read_only=True)
    profile_photo = serializers.ImageField(required=False)
    course_registrations = courses_serializers.ExplicitCourseRegistrationSerializer(
        read_only=True, many=True
    )
    user_roles = serializers.PrimaryKeyRelatedField(
        queryset=UserRole.objects.all(), required=False, many=True
    )
    notifications_details = NotificationsDetailSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            "course_registrations",
            "first_name",
            "last_name",
            "password",
            "last_login",
            "date_joined",
            "profile_photo",
            "email",
            "role",
            "is_admin",
            "is_active",
            "is_superuser",
            "is_staff",
            "last_seen",
            "is_student",
            "user_roles",
            "id",
            "allow_updates_email",
            "allow_push_notification",
            "notifications_details",
        ]
        read_only_fields = [
            "id",
            "is_admin",
            "is_active",
            "is_superuser",
            "is_student",
            "is_staff",
            "user_roles",
            "last_seen",
            "password",
        ]

    def update(self, instance, validated_data):
        password = validated_data.get("password", None)
        if password:
            instance.set_password(validated_data.pop("password"))
        if opt_img := validated_data.pop("profile_photo", None):
            instance.convert_profile_photo(opt_img)
        return super().update(instance, validated_data)

    def validate_email(self, value):
        lower_email = value.lower()
        if User.objects.filter(email__iexact=lower_email).exists():
            raise serializers.ValidationError("Duplicate")
        return lower_email

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        role = validated_data.get("role", "student")
        user_role = self.get_or_create_user_role(name=role)
        instance = self.Meta.model(**validated_data)
        if password is not None:
            instance.set_password(password)
        instance.save()
        instance.user_roles.add(user_role)
        if opt_img := validated_data.pop("profile_photo", None):
            instance.convert_profile_photo(opt_img)
        instance.save()
        return instance

    def get_or_create_user_role(self, name="student"):
        role = {"student": "student", "admin": "admin"}
        user_role = UserRole.objects.get_or_create(name=role.get(name, "student"))[0]
        return user_role


class DestroyUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = "id"


class UserListSerializer(serializers.ModelSerializer):
    course_registrations = courses_serializers.ExplicitCourseRegistrationSerializer(
        read_only=True, many=True
    )

    class Meta:
        model = User
        exclude = ["password", "user_permissions", "groups", "user_roles"]


class CustomLoginSerializer(TokenObtainPairSerializer):
    def get_user(self, email):
        try:
            return User.objects.get(email=email)
        except User.DoesNotExist:
            return None

    def validate(self, attrs):
        email = attrs.get("email")
        user = self.get_user(email)
        if user and not user.is_active:
            raise AccountNotVerifiedError("Account is not verified.")

        data = super().validate(attrs)
        refresh = self.get_token(user)
        data["refresh"] = str(refresh)
        data["access"] = str(refresh.access_token)

        # Add user data to the validated serializer data
        data["user"] = self.user
        data["user_id"] = self.user.id
        data["role"] = self.user.role
        data["email"] = self.user.email

        return data


class CertificateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Certificate
        fields = [
            "id",
            "user",
            "name",
            "issued_by",
            "issue_date",
            "expiration_date",
            "course",
            "certificate_file",
        ]
        read_only_fields = ["id"]

    def create(self, validated_data):
        user = self.context.get("request").user
        validated_data["user"] = user
        return super().create(validated_data)


class BadgeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Badge
        fields = ["id", "user", "name", "description", "awarded_date"]
        read_only_fields = ["id"]

    def create(self, validated_data):
        # Ensure the user is set from the context if provided
        user = self.context.get("request").user
        validated_data["user"] = user
        return super().create(validated_data)


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=250, write_only=True, required=True)


class ResendConfirmationLink(serializers.Serializer):
    email = serializers.EmailField(max_length=250, write_only=True, required=True)


class ContactUsSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactUs
        fields = "__all__"
        read_only_fields = [
            "replied_by",
            "response",
            "response_sent",
            "contact_replied",
        ]

    def validate_contact_replied(self, value):
        req = self.context["request"]
        if req.method == "POST" and value:
            raise serializers.ValidationError(
                "Reply setting on first create not allowed"
            )
        return value


class ModifyContactUsSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactUs
        fields = ["response", "contact_replied"]
        extra_kwargs = {"response": {"required": True}}

    def validate(self, attrs):
        req = self.context["request"]
        contact_replied = attrs["contact_replied"]
        if (
            req.method in ["PUT", "PATCH"]
            and self.instance.contact_replied
            and contact_replied
        ):
            raise serializers.ValidationError("Conatact Has Been Replied")

        return super().validate(attrs)

    def update(self, instance, validated_data):
        validated_data["replied_by"] = self.context["request"].user
        return super().update(instance, validated_data)


class UserRoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserRole
        fields = "__all__"


class ForgotPasswordOTPSerializer(serializers.ModelSerializer):
    class Meta:
        model = ForgotPasswordOTP
        fields = "__all__"

    def create(self, validated_data):
        instance = super().create(validated_data)
        self.send_otp()
        return instance

    def send_otp(self):
        send_django_mail_c_async.apply_async(
            args=(
                "Forgot Password OTP",
                (
                    f"OTP will expire in 5mins\n"
                    f"Here's Your One Time Password: {self.validated_data.get('otp')}"
                ),
            ),
            kwargs=dict(
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[self.validated_data["user"].email],
                html_message=render_to_string(
                    "forgotpasswordotp.html",
                    {
                        "data": {
                            "name": self.validated_data["user"].first_name,
                            "otp": str(self.validated_data.get("otp")),
                        }
                    },
                ),
            ),
        )


class ForgotPasswordOTPCreateSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ChangePasswordSerializer(serializers.Serializer):
    """Authenticated password change.

    The user is taken from the request (Bearer token), so no token travels in
    the URL. The current password is verified server-side before the new one is
    accepted, and the new password runs through Django's password validators.
    """

    current_password = serializers.CharField(write_only=True, required=True)
    new_password = serializers.CharField(write_only=True, required=True)

    def validate_current_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate_new_password(self, value):
        user = self.context["request"].user
        try:
            validate_password(value, user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value

    def save(self, **kwargs):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save()
        return user


class VerifyChangeForgotPasswordSerializer(serializers.Serializer):
    otp = serializers.CharField(required=True)
    email = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True)

    def validate(self, attrs):
        email = attrs["email"]
        otp = attrs["otp"]
        otp_obj = ForgotPasswordOTP.objects.filter(
            otp=otp, user__email=email, expired=False, consumed_at__isnull=True
        )
        if not otp_obj.exists():
            raise serializers.ValidationError("Invalid/Expired OTP")
        self._otp_id = otp_obj.values_list("id", flat=True).first()
        return super().validate(attrs)

    def change_password(self):
        from datetime import timedelta
        from django.db import transaction
        from django.utils import timezone

        validated_data = self.validated_data
        email = validated_data["email"]
        new_password = validated_data["new_password"]
        with transaction.atomic():
            consumed = ForgotPasswordOTP.objects.filter(
                pk=self._otp_id,
                consumed_at__isnull=True,
                created_at__gt=timezone.now() - timedelta(minutes=5),
            ).update(consumed_at=timezone.now())
            if not consumed:
                raise serializers.ValidationError("Invalid/Expired OTP")
            user = User.objects.get(email=email)
            if not user.is_deleted:
                user.is_active = True
            user.set_password(new_password)
            return user.save()


class UserChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True)

    def validate_old_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Old password is not correct")
        return value

    def change_password(self):
        validated_data = self.validated_data
        user = self.context["request"].user
        new_password = validated_data["new_password"]
        user.set_password(new_password)
        return user.save()


class UserDeleteSerializer(serializers.Serializer):
    password = serializers.CharField(required=True)

    def validate_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Password is not correct")
        return value

    def delete_user(self):
        user = self.context["request"].user
        user.is_active = False
        user.is_deleted = True
        user.email = f"deleted_{user.id}_{user.email}"
        return user.save()

class UserSecurityQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserSecurityQuestion
        fields = ["id", "user", "question", "answer"]
        read_only_fields = ["id", "user"]

    def create(self, validated_data):
        user = self.context.get("request").user
        validated_data["user"] = user
        return super().create(validated_data)

class AdminUserManageSerializer(serializers.ModelSerializer):
    """Admin-only management of another user: edit profile, suspend (is_active),
    and toggle admin/staff flags."""

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "is_active",
            "is_admin",
            "is_staff",
            "is_student",
        ]
        read_only_fields = ["id"]
