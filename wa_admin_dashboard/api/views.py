import secrets
from django.contrib.auth import get_user_model
from django.db import models, transaction
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes
from rest_framework import (
    views as rest_views,
    response as rest_response,
    status as rest_status,
    permissions as rest_permissions,
    generics as rest_generics,
    serializers as rest_serializers,
)
from wa_courses.utils import get_attempts_passed_or_failed_count

from wa_auth import models as auth_models
from wa_auth.serializers import UserSerializer
from wa_courses import models as courses_models
from wa_courses.api import permissions as courses_permissions  # noqa
from wa_payments import models as payment_models

from .. import mixins, utils, filters  # noqa
from .serializers import (  # noqa
    OverviewSerializer,
    PaymentOverviewSerializer,
    UserOverviewSerializer,
    CourseProgressOverviewSerializer,
    CourseRegistrationOverviewSerializer,
    AdminAccessbilitySerializer,
    TokenDataSerializer,
    TokenErrorResponseSerializer,
    TokenResponseSerializer,
    SetInvitePasswordSerializer,
    EnrollmentChartDataSerializer,
    ExamAssesmentOverviewSerializer,
    QuizResultAssesmentSerializer,
    QuizResultQuerySerializer,
    UserUpgradeSerializer,
    UserRoleSerializer,
    CourseOverviewSerializer,
    UserUpdateSerializer,
)

User = get_user_model()

ADMIN_OR_SUPERUSER_PERMISSIONS = (
    rest_permissions.IsAuthenticated,
    courses_permissions.IsAdminOrSuperUser,
)


class GetOverviewView(rest_views.APIView):
    serializer_class = OverviewSerializer
    permission_classes = ADMIN_OR_SUPERUSER_PERMISSIONS

    def get(self, request, *args, **kwargs):
        return self.retrieve(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        payment_overview = PaymentOverviewSerializer(
            payment_models.Payment.get_overview()
        ).data
        course_progress_overview = CourseProgressOverviewSerializer(
            courses_models.CourseProgress.get_overview()
        ).data
        user_overview = UserOverviewSerializer(User.get_overview()).data
        course_reg_overview = CourseRegistrationOverviewSerializer(
            courses_models.CourseRegistration.get_overview()
        ).data
        overview = OverviewSerializer(
            {
                "users_overview": user_overview,
                "payment_overview": payment_overview,
                "courses_overview": courses_models.Course.get_overview(),
                "course_progress_overview": course_progress_overview,
                "registration_overview": course_reg_overview,
            }
        )
        return rest_response.Response(
            data={
                "message": "OVERVIEW RETREIVED SUCCESSFULLY",
                "data": overview.data,
                "error": None,
            },
            status=rest_status.HTTP_200_OK,
        )


class ExamAssessmentOverviewAPIView(rest_generics.GenericAPIView):
    serializer_class = ExamAssesmentOverviewSerializer
    queryset = courses_models.CourseExamQuestionAttempt.objects.all()
    permission_classes = ADMIN_OR_SUPERUSER_PERMISSIONS

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="category_name",
                description="Filters by category name (case-sensitive).",
                required=False,
                type=OpenApiTypes.STR,
                examples=[
                    OpenApiExample(
                        **{
                            "value": "Science",
                            "summary": "Filter for the Science category",
                            "name": "example_1",
                        }
                    )
                ],
            ),
            OpenApiParameter(
                name="course_name",
                description="Filters by course name (case-sensitive).",
                required=False,
                type=OpenApiTypes.STR,
                examples=[
                    OpenApiExample(
                        **{
                            "value": "Anatomy of human being",
                            "summary": "Filter for the Course biology category",
                            "name": "example_2",
                        }
                    )
                ],
            ),
        ]
    )
    def get(self, request, *args, **kwargs):
        category_name = request.query_params.get("category_name", None)
        course_name = request.query_params.get("course_name", None)
        filters = {}
        if category_name:
            filters["exam__course__category__name"] = category_name
        if course_name:
            filters["exam__course__name"] = course_name
        data_serializer = ExamAssesmentOverviewSerializer(
            courses_models.CourseExamQuestionAttempt.get_assessment_aggregate(**filters)
        )
        return rest_response.Response(data_serializer.data)


class GetLearnersEnrollmentAPIView(rest_generics.GenericAPIView):
    serializer_class = EnrollmentChartDataSerializer
    queryset = courses_models.CourseRegistration.objects.all()
    filterset_class = filters.EnrollmentOverviewFilter

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="category_name",
                description="Filters by category name (case-sensitive).",
                required=False,
                type=OpenApiTypes.STR,
                examples=[
                    OpenApiExample(
                        **{
                            "value": "Science",
                            "summary": "Filter for the Science category",
                            "name": "example_1",
                        }
                    )
                ],
            )
        ]
    )
    def get(self, request, *args, **kwargs):
        category_name = request.query_params.get("category_name", None)
        if category_name is None:
            return rest_response.Response(
                data=courses_models.CourseRegistration.get_chart_overview_data(),
                status=rest_status.HTTP_200_OK,
            )
        else:
            return rest_response.Response(
                data=courses_models.CourseRegistration.get_chart_overview_data(
                    models.Q(course__category__name=category_name)
                ),
                status=rest_status.HTTP_200_OK,
            )


#################################################################################################################
#################################################################################################################
#                                               STAFF MANAGEMENT                                           #
#################################################################################################################
#################################################################################################################


class CreateAdminAccessibilityAPIView(rest_generics.GenericAPIView):
    serializer_class = AdminAccessbilitySerializer
    permission_classes = ADMIN_OR_SUPERUSER_PERMISSIONS

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return rest_response.Response(
            data={
                "message": "Mail Sent Successfully",
                "data": serializer.data,
                "error": None,
            },
            status=rest_status.HTTP_200_OK,
        )


class VerifyCredentialTokenAPIView(rest_views.APIView):
    serializer_class = None
    permission_classes = [rest_permissions.AllowAny]

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="token",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=True,
                description="JWT token generated for email address",
            )
        ],
        responses={200: TokenResponseSerializer, 400: TokenErrorResponseSerializer},
        description="Verify and decode JWT token",
        summary="Token verification endpoint",
    )
    def get(self, request, *args, **kwargs):
        # Validate the invite token only — do NOT create the account or issue a
        # password. The invitee sets their own password via POST below, so no
        # one-time password is generated or emailed.
        decoded = utils.decode_email_token(str(request.query_params.get("token")))
        if not isinstance(decoded, dict):
            raise rest_serializers.ValidationError(str(decoded)) from decoded
        email = decoded.get("email")
        already_active = User.objects.filter(email=email, is_active=True).exists()
        if already_active and not decoded.get("bypassed_existed_user", False):
            raise rest_serializers.ValidationError(
                "This invite has already been used. Please log in instead."
            )
        return rest_response.Response(
            data={
                "message": "INVITE TOKEN VALID",
                "data": {
                    "email": email,
                    "first_name": decoded.get("first_name", ""),
                    "last_name": decoded.get("last_name", ""),
                },
                "errors": None,
            },
            status=rest_status.HTTP_200_OK,
        )

    @extend_schema(
        request=SetInvitePasswordSerializer,
        responses={201: TokenResponseSerializer, 400: TokenErrorResponseSerializer},
        description="Accept an invite by setting the account password",
        summary="Invite password setup endpoint",
    )
    def post(self, request, *args, **kwargs):
        serializer = SetInvitePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        decoded = utils.decode_email_token(
            str(serializer.validated_data["token"])
        )
        if not isinstance(decoded, dict):
            raise rest_serializers.ValidationError(str(decoded)) from decoded
        user = self.activate_account(
            decoded, serializer.validated_data["password"]
        )
        return rest_response.Response(
            data={
                "message": "Account set up successfully. You can now log in.",
                "data": {"user": user},
                "errors": None,
            },
            status=rest_status.HTTP_201_CREATED,
        )

    @transaction.atomic
    def activate_account(self, decoded, password):
        # Create/activate the invited account with the password the invitee
        # chose. The name/role came from the admin's invite (encoded in the
        # token); no random password is generated or emailed.
        bypassed = decoded.pop("bypassed_existed_user", False)
        decoded.pop("exp", None)
        decoded.pop("random", None)
        role = auth_models.UserRole.objects.get_or_create(name="admin")
        user_check = User.objects.filter(email=decoded.get("email"))
        if user_check.exists():
            if not bypassed:
                raise rest_serializers.ValidationError(
                    "This invite has already been used. Please log in instead."
                )
            user_check.update(is_active=True, role="admin", **decoded)
            user = user_check.first()
        else:
            user = User(is_active=True, role="admin", **decoded)
        self._validate_password_strength(password, user)
        user.set_password(password)
        user.save()
        user.user_roles.add(role[0])
        user.save()
        return UserSerializer(user).data

    @staticmethod
    def _validate_password_strength(password, user):
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError as DjangoValidationError

        try:
            validate_password(password, user)
        except DjangoValidationError as exc:
            raise rest_serializers.ValidationError({"password": list(exc.messages)})


class GetQuizResultAssementAPIView(rest_generics.GenericAPIView):
    serializer_class = QuizResultAssesmentSerializer
    permission_classes = ADMIN_OR_SUPERUSER_PERMISSIONS

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="course_name",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=False,
                description="Filter BY Course",
            )
        ],
    )
    def get(self, request, **kwargs):
        data = get_attempts_passed_or_failed_count()
        if request.query_params:
            serializer = QuizResultQuerySerializer(data=request.query_params)
            serializer.is_valid(raise_exception=True)
            data = get_attempts_passed_or_failed_count(**serializer.data)
        return rest_response.Response(data=data)


class UserUpgradeAPIView(rest_generics.UpdateAPIView):
    serializer_class = UserUpgradeSerializer
    queryset = get_user_model().objects.all()
    lookup_url_kwarg = "id"


class UserUpdateAPIView(rest_generics.UpdateAPIView):
    """
    Admins only
    """

    serializer_class = UserUpdateSerializer
    queryset = get_user_model().objects.all()
    lookup_url_kwarg = "id"
    permission_classes = ADMIN_OR_SUPERUSER_PERMISSIONS


class ListUserRolesAPIView(rest_generics.ListAPIView):
    serializer_class = UserRoleSerializer
    queryset = auth_models.UserRole.objects.all()


class CourseOverviewAPIView(rest_generics.RetrieveAPIView):
    serializer_class = CourseOverviewSerializer
    queryset = courses_models.Course.objects.all()
    permission_classes = ADMIN_OR_SUPERUSER_PERMISSIONS

    def get_object(self):
        return super().get_object().overview_stats()
