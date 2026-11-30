from django.conf import settings
from django.db import models as dj_models
from django.contrib.auth import get_user_model
from rest_framework import serializers, exceptions

from wa_auth import models as auth_models
from wa_courses import models as courses_models
from .. import constants, utils


class PaymentOverviewSerializer(serializers.Serializer):
    total_failed_amount = serializers.IntegerField(required=True)
    total_pending_amount = serializers.IntegerField(required=True)
    total_success_amount = serializers.IntegerField(required=True)
    total_amount = serializers.IntegerField(required=True)
    trsc_volume = serializers.IntegerField(required=True)
    pending_count = serializers.IntegerField(required=True)
    success_count = serializers.IntegerField(required=True)
    failed_count = serializers.IntegerField(required=True)
    percentage_amt_inc_per_month = serializers.DecimalField(
        max_digits=18, decimal_places=2
    )


class UserOverviewSerializer(serializers.Serializer):
    total_number_of_users = serializers.IntegerField()


class CourseProgressOverviewSerializer(serializers.Serializer):
    total_completed_course = serializers.IntegerField(required=True)
    total_uncompleted_course = serializers.IntegerField(required=True)
    total_course_progress = serializers.IntegerField(required=True)


class ExamAssesmentOverviewSerializer(serializers.Serializer):
    total_passed = serializers.IntegerField(required=True)
    total_failed = serializers.IntegerField(required=True)


class CourseRegistrationOverviewSerializer(serializers.Serializer):
    total_registrations = serializers.IntegerField()
    sum_of_reg_w_completed_quiz_and_exam = serializers.IntegerField()
    sum_of_reg_w_completed_quiz = serializers.IntegerField()
    sum_of_reg_w_completed_exam = serializers.IntegerField()
    total_learners = serializers.IntegerField()
    percentage_inc_per_month = serializers.DecimalField(max_digits=18, decimal_places=2)
    percentage_inc_per_year = serializers.DecimalField(max_digits=18, decimal_places=2)


class EnrollmentChartDataSerializer(serializers.Serializer):
    labels = serializers.ListField()
    data = serializers.ListField()


class OverviewSerializer(serializers.Serializer):
    users_overview = UserOverviewSerializer()
    courses_overview = serializers.DictField()
    payment_overview = PaymentOverviewSerializer()
    course_progress_overview = CourseProgressOverviewSerializer()
    registration_overview = CourseRegistrationOverviewSerializer()


class AdminAccessbilitySerializer(serializers.Serializer):
    user_type = serializers.ChoiceField(
        choices=constants.USER_TYPES, default=constants.STAFF
    )
    email = serializers.EmailField(required=True)
    first_name = serializers.CharField(required=True)
    last_name = serializers.CharField(required=True)
    bypass_existed_user = serializers.BooleanField(default=False, required=False)
    redirect_url = serializers.URLField(required=True)

    def create(self, validated_data):
        self.send_email_data(validated_data)
        return validated_data

    def send_email_data(self, validated_data):
        bypassed = validated_data.get("bypass_existed_user", False)
        user_type = validated_data["user_type"]
        req = self.context["request"]
        site = validated_data.get("redirect_url") or f"{req.scheme}://{req.get_host()}/"
        # The invitee's name is provided by the inviting admin and travels in the
        # invite token, so the account is created with it and the invitee only
        # has to set a password.
        kwargs = dict(
            bypassed=bypassed,
            site=site,
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", ""),
        )
        use_async = settings.USE_THREADS_FOR_NON_BLOCKING
        if user_type == constants.SUPERUSER:
            sender = (
                utils.send_superuser_creation_email_async
                if use_async
                else utils.send_superuser_creation_email
            )
        elif user_type == constants.ADMIN:
            sender = (
                utils.send_admin_creation_email_async
                if use_async
                else utils.send_admin_creation_email
            )
        else:
            sender = (
                utils.send_staff_creation_email_async
                if use_async
                else utils.send_staff_creation_email
            )
        sender(validated_data["email"], **kwargs)

    def validate(self, attrs):
        filterset = get_user_model().objects.filter(email=attrs["email"])
        if filterset.exists() and filterset.first() and not filterset.first().is_admin:
            attrs["bypass_existed_user"] = True
        if filterset.exists() and not attrs["bypass_existed_user"]:
            raise exceptions.ValidationError(
                "A user with that email already existed", code="already_existed"
            )
        if filterset.first() and filterset.first().is_admin:
            raise exceptions.ValidationError("User is already an admin")
        return super().validate(attrs)


class TokenDataSerializer(serializers.Serializer):
    email = serializers.EmailField()
    is_staff = serializers.BooleanField()
    is_admin = serializers.BooleanField()
    is_superuser = serializers.BooleanField()


class TokenResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    data = TokenDataSerializer()
    errors = serializers.JSONField(allow_null=True)


class TokenErrorResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    data = serializers.JSONField(allow_null=True)
    errors = serializers.DictField(
        child=serializers.ListField(child=serializers.CharField())
    )


class SetInvitePasswordSerializer(serializers.Serializer):
    """Body for accepting an invite: the invite token plus the password the
    invited user chooses for their account."""

    token = serializers.CharField(required=True, write_only=True)
    password = serializers.CharField(required=True, write_only=True)


class QuizResultAssesmentSerializer(serializers.Serializer):
    passed = serializers.IntegerField(read_only=True)
    failed = serializers.IntegerField(read_only=True)


class QuizResultQuerySerializer(serializers.Serializer):
    course_name = serializers.CharField()

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        if representation.get("course_name"):
            course_name = representation.pop("course_name")
            representation["quiz__course__name"] = (
                course_name.lower() if course_name else course_name
            )
        return representation


class UserUpgradeSerializer(serializers.ModelSerializer):
    class Meta:
        fields = ["user_roles", "is_student", "is_admin", "is_superuser", "is_staff"]
        model = get_user_model()


class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        fields = ["is_active", "first_name", "last_name", "email"]
        model = get_user_model()

    def validate_is_active(self, value):
        if self.instance.id == self.context["request"].user.id:
            raise serializers.ValidationError("You can't suspend Yourself")
        return value


class UserRoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = auth_models.UserRole
        fields = "__all__"


class AssessmentOverviewSerializer(serializers.Serializer):
    last_name = serializers.CharField()
    first_name = serializers.CharField()
    student_id = serializers.UUIDField()
    student_score = serializers.IntegerField()


class EngagementOverviewSerializer(serializers.Serializer):
    last_name = serializers.CharField()
    first_name = serializers.CharField()
    student_id = serializers.UUIDField()
    course_name = serializers.CharField()
    total_modules = serializers.IntegerField()
    total_completed_modules = serializers.IntegerField()
    total_uncompleted_modules = serializers.IntegerField()


class CourseOverviewSerializer(serializers.Serializer):
    total_courses = serializers.IntegerField()
    total_reviews = serializers.IntegerField()
    total_available_course = serializers.IntegerField()
    total_unavailable_course = serializers.IntegerField()
    total_student_per_courses = serializers.IntegerField()
    assesment_overviews = AssessmentOverviewSerializer(many=True)
    engagement_overviews = EngagementOverviewSerializer(many=True)
