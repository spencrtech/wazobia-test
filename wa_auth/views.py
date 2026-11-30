import string
import random
from django.db import transaction, IntegrityError
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from django.contrib.auth.models import update_last_login
from django.core.mail import BadHeaderError


# Rest Framework Packages
from rest_framework import (
    status,
    generics as rest_generics,
    permissions as rest_permissions,
)
from rest_framework.generics import (
    CreateAPIView,
    ListAPIView,
    UpdateAPIView,
    GenericAPIView,
)
from rest_framework.exceptions import (
    AuthenticationFailed,
    ValidationError,
    APIException,
)
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, JSONParser, FormParser
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken, AccessToken
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework.permissions import AllowAny, IsAuthenticated

from drf_spectacular.utils import (
    extend_schema,
    OpenApiParameter,
    OpenApiRequest,
    OpenApiResponse,
)
from drf_spectacular import types

# Import Verfiction Model
from wa_auth.models import (
    VerificationCode,
    Certificate,
    Badge,
    ContactUs,
    UserSecurityQuestion,
)

# Import Emailer
from wa_auth.email import message_to_user

# drf yasg Schema Import
from drf_yasg.utils import swagger_auto_schema

# Import serilizers
from . import permissions, mixins, filters, pagination as auth_pagination  # noqa
from .serializers import (
    CustomLoginSerializer,
    UserSerializer,
    CertificateSerializer,
    BadgeSerializer,
    ForgotPasswordSerializer,
    ResendConfirmationLink,
    AccountNotVerifiedError,
    ContactUsSerializer,
    UserListSerializer,
    DestroyUserSerializer,
    ModifyContactUsSerializer,
    UserRoleSerializer,
    ForgotPasswordOTPCreateSerializer,
    ForgotPasswordOTPSerializer,
    VerifyChangeForgotPasswordSerializer,
    ChangePasswordSerializer,
    UserChangePasswordSerializer,
    UserDeleteSerializer,
    UserSecurityQuestionSerializer,
    AdminUserManageSerializer,
)

# getting the default user model
User = get_user_model()


# Create your views here.
class RegisterView(CreateAPIView):
    serializer_class = UserSerializer
    permission_classes = (AllowAny,)
    parser_classes = (MultiPartParser, FormParser, JSONParser)

    @extend_schema(
        request=UserSerializer,
        responses={
            201: UserSerializer,
        },
    )
    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid(raise_exception=True):
            try:
                verification_code = VerificationCode.generate_code()
                verification_code.save()
                email = serializer.validated_data.get("email")
                message = {
                    "subject": "Verification Code",
                    "html_template": "verification_code.html",
                    "data": {"code": verification_code.code, "email": email},
                }
                message_to_user(email=email, **message)
                with transaction.atomic():
                    serializer.save(is_student=True, is_active=False)
                    return Response(serializer.data, status=status.HTTP_201_CREATED)
            except IntegrityError as e:
                response = {"message": "Error", "data": e}
                return Response(response, status=status.HTTP_400_BAD_REQUEST)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(TokenObtainPairView):
    serializer_class = CustomLoginSerializer
    permission_classes = (AllowAny,)

    @extend_schema(
        request=CustomLoginSerializer, responses={200: CustomLoginSerializer}
    )
    def post(self, request, *args, **kwargs):
        try:
            serializer = self.get_serializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            user = serializer.validated_data["user"]
            token = serializer.validated_data["access"]
            refresh_token = serializer.validated_data["refresh"]
            update_last_login(User, user)
            response_data = {
                "access_token": token,
                "refresh_token": refresh_token,
                "user_id": user.id,
                "name": user.first_name,
                "email": user.email,
                "role": user.role,
                "is_admin": user.is_admin,
                "is_staff": user.is_staff,
                "is_superuser": user.is_superuser,
                "is_student": user.is_student,
                "user_roles": UserRoleSerializer(user.user_roles.all(), many=True).data,
            }
            response = {
                "message": "User Authentication Successful",
                "data": response_data,
            }
            return Response(response, status=status.HTTP_200_OK)

        except ValidationError as e:
            return Response(
                {"message": "Invalid User Credentials", "errors": e.detail},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except AccountNotVerifiedError as e:
            return Response(
                data={"message": "User Account Is Not Verified", "error": e.detail},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        except AuthenticationFailed as e:
            return Response(
                {"message": str(e.detail).title()}, status=status.HTTP_401_UNAUTHORIZED
            )

        except Exception as e:
            return Response(
                {"message": "An unexpected error occurred", "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class ActivateUser(APIView):
    permission_classes = (AllowAny,)
    serializer_class = UserSerializer

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="code",
                required=True,
                description="Code To Verify Email",
                type=types.OpenApiTypes.INT,
            ),
            OpenApiParameter(
                name="user_id",
                description="User To Verify Email",
                required=True,
                type=types.OpenApiTypes.UUID,
            ),
        ]
    )
    def get(self, request):
        try:
            user_id = request.query_params.get("user_id")
            code = request.query_params.get("code")
            verification_code = VerificationCode.objects.get(code=code)
            if verification_code and verification_code.is_valid():
                user = User.objects.get(id=user_id)
                if user:
                    user.is_active = True
                    user.save()
                    auth_serializer = CustomLoginSerializer()
                    user_serializer = UserSerializer(user)
                    token = auth_serializer.get_token(user)
                    response = {
                        "message": "Your Account Has been Activated",
                        "data": {
                            "user": user_serializer.data,
                            "tokens": {
                                "refresh_token": str(token),
                                "access_token": str(token.access_token),
                            },
                        },
                        "error": None,
                    }
                    return Response(response, status=status.HTTP_200_OK)
                else:
                    response = {
                        "message": "the user id you have entered is not a valid user id",
                        "data": "Unknown User ID",
                    }
                    return Response(response, status=status.HTTP_400_BAD_REQUEST)
            elif not verification_code.is_valid():
                response = {
                    "message": "code has expired",
                    "data": "The code has expired, request a new code",
                }
                return Response(response, status=status.HTTP_400_BAD_REQUEST)

        except VerificationCode.DoesNotExist:
            response = {
                "message": "The code you entered is not valid",
                "data": "Invalid Code",
            }
            return Response(response, status=status.HTTP_400_BAD_REQUEST)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            response = {
                "message": "The user id you have entered is not a valid user id",
                "data": {""},
            }
            return Response(response, status=status.HTTP_400_BAD_REQUEST)


class UserDetailView(APIView):
    queryset = User.objects.all()
    permission_classes = (IsAuthenticated,)
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    serializer_class = UserSerializer

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="user_id",
                description="User Identifier",
                required=True,
                type=types.OpenApiTypes.UUID,
            )
        ],
        responses={200: UserSerializer},
    )
    def get(self, request, *args, **kwargs):
        user = self.request.query_params.get("user_id")
        try:
            user_data = get_object_or_404(User, id=user, is_active=True)
            serializer = self.serializer_class(user_data, context={"request": request})
            response = {"message": "User Profile Detail", "data": serializer.data}
            return Response(response, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            response = {
                "message": "User Does not exist",
                "data": "No user with such ID exist",
            }
            return Response(response, status=status.HTTP_404_NOT_FOUND)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="user_id",
                description="User Identifier",
                required=True,
                type=types.OpenApiTypes.UUID,
            )
        ],
        responses={200: UserSerializer},
    )
    def put(self, request, *args, **kwargs):
        user = request.user.id
        if not user:
            response = "You don't have permission to update this profile"
            return Response(response, status=status.HTTP_401_UNAUTHORIZED)
        serializer = self.serializer_class(
            instance=request.user, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        response_code = {"message": "profile has been updated", "data": serializer.data}
        return Response(response_code, status=status.HTTP_201_CREATED)

    @extend_schema(
        request=DestroyUserSerializer(),
        parameters=[
            OpenApiParameter(
                name="user_id",
                description="User Identifier to deactivate",
                type=types.OpenApiTypes.STR,
            )
        ],
    )
    def delete(self, request, *args, **kwargs):
        try:
            user_id = request.data.get("user_id", False) or request.query_params.get("user_id")
            requester = request.user
            is_admin = requester.is_admin or requester.is_superuser
            # Only an admin may deactivate another account; a non-admin may
            # only deactivate their own account.
            if not is_admin and str(user_id) != str(requester.id):
                response = {
                    "message": "You do not have permission to deactivate this account",
                    "data": {},
                }
                return Response(response, status=status.HTTP_403_FORBIDDEN)
            user = User.objects.get(id=user_id, is_active=True)
            # Deactivate the user account
            user.is_deleted = True
            user.is_active = False
            user.save()
            response = {"message": "User Account Deleted Successfully", "data": {}}
            return Response(response, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response(
                {"message": "User not found"}, status=status.HTTP_404_NOT_FOUND
            )


class UpdateUserDetailAPIView(mixins.RequestMessageMixins, rest_generics.UpdateAPIView):
    serializer_class = UserSerializer
    queryset = User.objects.all()
    parser_classes = (MultiPartParser, JSONParser, FormParser)
    permission_classes = (
        rest_permissions.IsAuthenticated,
        permissions.IsUserPermission,
    )
    lookup_url_kwarg = "user_id"
    PATCH_200_MESSAGE = "USER DETAIL UPDATED SUCCESSFULLY"
    PUT_200_MESSAGE = "USER UPDATED"


class UserListView(auth_pagination.HandleDefaultPagination, ListAPIView):
    serializer_class = UserListSerializer
    queryset = User.objects.order_by("last_login", "last_seen").all()
    filterset_class = filters.UserListFilters
    # `search` is provided by UserListFilters (searches name + email); add
    # paginated {count, results} output. paginate=false returns the full set.
    pagination_class = auth_pagination.StandardResultsSetPagination
    permission_classes = (
        rest_permissions.IsAuthenticated,
        permissions.IsAdminOrSuperUser,
    )


class CertificateListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = (MultiPartParser, FormParser)
    serializer_class = CertificateSerializer

    @swagger_auto_schema(
        operation_description="Get all certificates for the authenticated user",
        responses={200: CertificateSerializer(many=True)},
    )
    def get(self, request):
        certificates = Certificate.objects.filter(user=request.user)
        serializer = CertificateSerializer(certificates, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_description="Create a new certificate for the authenticated user",
        request_body=CertificateSerializer,
        responses={201: CertificateSerializer, 400: "Bad Request"},
    )
    def post(self, request):
        serializer = CertificateSerializer(
            data=request.data, context={"request": request}
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CertificateDetailView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CertificateSerializer

    def get_object(self, id):
        try:
            return Certificate.objects.get(id=id, user=self.request.user)
        except Certificate.DoesNotExist:
            return None

    @swagger_auto_schema(
        operation_description="Get a specific certificate by ID for the authenticated user",
        responses={200: CertificateSerializer, 404: "Not Found"},
    )
    def get(self, request, id):
        print(id)
        certificate = self.get_object(id)
        print(certificate)
        if certificate is None:
            return Response(
                {"error": "Certificate not found."}, status=status.HTTP_404_NOT_FOUND
            )
        serializer = CertificateSerializer(certificate)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_description="Update a specific certificate by ID",
        request_body=CertificateSerializer,
        responses={200: CertificateSerializer, 400: "Bad Request", 404: "Not Found"},
    )
    def put(self, request, id):
        certificate = self.get_object(id)
        if certificate is None:
            return Response(
                {"error": "Certificate not found."}, status=status.HTTP_404_NOT_FOUND
            )
        serializer = CertificateSerializer(
            certificate, data=request.data, context={"request": request}
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        operation_description="Delete a specific certificate by ID",
        responses={204: "No Content", 404: "Not Found"},
    )
    def delete(self, request, id):
        certificate = self.get_object(id)
        if certificate is None:
            return Response(
                {"error": "Certificate not found."}, status=status.HTTP_404_NOT_FOUND
            )
        certificate.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class BadgeListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = BadgeSerializer

    @swagger_auto_schema(
        operation_description="Get all badges for the authenticated user",
        responses={200: BadgeSerializer(many=True)},
    )
    def get(self, request):
        badges = Badge.objects.filter(user=request.user)
        serializer = BadgeSerializer(badges, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_description="Create a new badge for the authenticated user",
        request_body=BadgeSerializer,
        responses={201: BadgeSerializer, 400: "Bad Request"},
    )
    def post(self, request):
        serializer = BadgeSerializer(data=request.data, context={"request": request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class BadgeDetailView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = BadgeSerializer

    def get_object(self, id):
        try:
            return Badge.objects.get(id=id, user=self.request.user)
        except Badge.DoesNotExist:
            return None

    @swagger_auto_schema(
        operation_description="Get a specific badge by ID for the authenticated user",
        responses={200: BadgeSerializer, 404: "Not Found"},
    )
    def get(self, request, id):
        badge = self.get_object(id=id)
        if badge is None:
            return Response(
                {"error": "Badge not found."}, status=status.HTTP_404_NOT_FOUND
            )
        serializer = BadgeSerializer(badge)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_description="Update a specific badge by ID",
        request_body=BadgeSerializer,
        responses={200: BadgeSerializer, 400: "Bad Request", 404: "Not Found"},
    )
    def put(self, request, id):
        badge = self.get_object(id)
        if badge is None:
            return Response(
                {"error": "Badge not found."}, status=status.HTTP_404_NOT_FOUND
            )
        serializer = BadgeSerializer(
            badge, data=request.data, context={"request": request}
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, id):
        badge = self.get_object(id)
        if badge is None:
            return Response(
                {"error": "Badge not found."}, status=status.HTTP_404_NOT_FOUND
            )
        badge.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class LogoutView(APIView):
    @extend_schema(
        request=OpenApiRequest(
            {
                "type": "object",
                "properties": {
                    "refresh_token": {
                        "type": "string",
                        "description": "Refresh token for the user",
                    }
                },
                "required": ["refresh_token"],
            }
        ),
        responses={
            200: OpenApiResponse(
                description="Logout successful",
                examples={
                    "application/json": {
                        "message": "Logout successful",
                        "data": {"success": "logout successful"},
                    }
                },
            ),
            400: OpenApiResponse(
                description="Invalid refresh token or missing refresh token",
                examples={"application/json": {"detail": "Invalid refresh token."}},
            ),
        },
    )
    def post(self, request):
        # Extract the refresh token from the request body
        refresh_token = request.data.get("refresh_token")

        if refresh_token:
            try:
                # Validate and blacklist the refresh token
                token = RefreshToken(refresh_token)
                token.blacklist()  # This will add the token to the blacklist
                response = {
                    "message": "Logout successful",
                    "data": {"success": "logout successful"},
                }
                return Response(response, status=status.HTTP_200_OK)
            except Exception as e:
                print(e)
                return Response(
                    {"detail": "Invalid refresh token."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            return Response(
                {"detail": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )


class ForgotPassword(APIView):
    permission_classes = [AllowAny]
    serializer_class = ForgotPasswordSerializer

    @extend_schema(responses={200: ForgotPasswordSerializer})
    def post(self, request, *args, **kwargs):
        from django.utils import timezone
        from .models import UserToken

        try:
            # Validate the input email
            email = request.data.get("email")
            if not email:
                return Response(
                    {"error": "Email is required"}, status=status.HTTP_400_BAD_REQUEST
                )

            # Fetch the user by email
            user = User.objects.get(email=email, is_deleted=False)

            # Generate a token for the user
            try:
                token = str(AccessToken.for_user(user))
                token_instance = UserToken(
                    user=user,
                    token=str(token),
                    purpose="forgot_password",
                    expires_at=timezone.now() + timezone.timedelta(days=1),
                )
                token_instance.save()
            except TokenError:
                return Response(
                    {"error": "Failed to generate token"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Construct the reset password link
            token_str = f"{request.scheme}://dashboard.wazobiaacademy.com/password-change?token={token}"
            message = {
                "subject": "Forgot Password",
                "html_template": "forgotpassword.html",
                "data": {"name": user.first_name, "token": token_str},
            }

            # Try to send the email
            try:
                message_to_user(user.email, **message)
            except BadHeaderError:
                return Response(
                    {"error": "Invalid header found."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            except Exception as e:
                return Response(
                    {"error": f"Failed to send email: {str(e)}"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            except User.DoesNotExist:
                return Response(
                    {
                        "error": "You'll receive an email if you have an account with us."
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # If all goes well, send a success response
            response_code = {
                "message": "Success",
                "data": "A link has been sent to your email",
            }
            return Response(response_code, status=status.HTTP_200_OK)

        except ValidationError as e:
            # Catch validation errors for invalid email formats or other validation issues
            return Response(
                {"error": f"Invalid data: {e.messages[0]}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except APIException as e:
            # Handle user not found or other API-related exceptions
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            # Catch any other unhandled exceptions
            return Response({"error": f"{e}"}, status=status.HTTP_404_NOT_FOUND)


class PasswordResetViewSet(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        description="Reset user password",
        parameters=[
            OpenApiParameter(
                name="token",
                description="Reset Token",
                required=True,
                type=types.OpenApiTypes.STR,
            )
        ],
        request=OpenApiRequest(
            {
                "type": "object",
                "properties": {
                    "password": {"type": "string", "description": "New password"}
                },
                "required": ["password"],
            }
        ),
        responses={
            200: OpenApiResponse(
                {
                    "type": "object",
                    "properties": {
                        "message": {
                            "type": "string",
                            "description": "Password change successful",
                        }
                    },
                }
            )
        },
    )
    def post(self, request):
        from .models import UserToken

        token = request.query_params.get("token")
        password = request.data.get("password")

        try:
            user_id = AccessToken(token).get("user_id")
            token_instance = UserToken.objects.get(token=token, user__id=user_id)
            if token_instance.is_valid():
                token_instance.cancel()
            else:
                response = {"message": "Failed", "data": "Invalid or expired token"}
                return Response(response, status=status.HTTP_400_BAD_REQUEST)
            user = (
                request.user
                if request.user.is_authenticated
                else User.objects.get(id=user_id, is_active=True, is_deleted=False)
            )
        except (User.DoesNotExist, UserToken.DoesNotExist):
            response = {"message": "Failed", "data": "User Not Valid"}
            return Response(response, status=status.HTTP_400_BAD_REQUEST)
        except TokenError:
            response = {"message": "Failed", "data": "Invalid or expired token"}
            return Response(response, status=status.HTTP_400_BAD_REQUEST)
        # Set the new password
        user.set_password(password)
        if not user.is_deleted or not user.is_admin:
            user.is_active = True
        user.save()
        response = {
            "message": "Success",
            "data": "Your password has been changed you can now login",
        }
        return Response(response, status=status.HTTP_200_OK)


class ChangePasswordView(APIView):
    """Authenticated change-password endpoint.

    Reads the user from the Bearer token (no token in the URL) and takes
    {current_password, new_password} in the JSON body. This is distinct from
    the unauthenticated email-reset flow at /wa-auth/reset-password/?token=.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = ChangePasswordSerializer

    @extend_schema(
        request=ChangePasswordSerializer,
        responses={
            200: OpenApiResponse(
                description="Password changed",
                examples={"application/json": {"message": "Success", "data": "Your password has been changed"}},
            )
        },
    )
    def post(self, request, *args, **kwargs):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        response = {"message": "Success", "data": "Your password has been changed"}
        return Response(response, status=status.HTTP_200_OK)


class AdminUserManageAPIView(rest_generics.RetrieveUpdateAPIView):
    """Admin-only: view, edit, or suspend (is_active=false) another user."""

    serializer_class = AdminUserManageSerializer
    queryset = User.objects.all()
    permission_classes = (rest_permissions.IsAuthenticated, permissions.IsAdminOrSuperUser)
    parser_classes = (MultiPartParser, FormParser, JSONParser)
    lookup_url_kwarg = "user_id"


class RevokeAdminAPIView(APIView):
    """Admin-only: strip admin privileges from a user without deleting them."""

    permission_classes = (IsAuthenticated, permissions.IsAdminOrSuperUser)

    @extend_schema(
        responses={
            200: OpenApiResponse(
                description="Admin role revoked",
                examples={"application/json": {"message": "Admin role revoked", "data": {"user_id": "<uuid>"}}},
            )
        }
    )
    def post(self, request, user_id, *args, **kwargs):
        try:
            user = User.objects.get(id=user_id)
        except (User.DoesNotExist, ValueError):
            return Response({"message": "User not found"}, status=status.HTTP_404_NOT_FOUND)
        user.is_admin = False
        user.is_staff = False
        user.save()
        admin_roles = user.user_roles.filter(name="admin")
        if admin_roles.exists():
            user.user_roles.remove(*admin_roles)
        response = {"message": "Admin role revoked", "data": {"user_id": str(user.id)}}
        return Response(response, status=status.HTTP_200_OK)


class ResendConfirmation(APIView):
    serializer_class = ResendConfirmationLink
    permission_classes = (AllowAny,)

    @extend_schema(responses={200: ResendConfirmationLink})
    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid(raise_exception=True):
            email = serializer.validated_data.get("email")
            user = get_object_or_404(User, email=email)
            if user:
                if user and user.is_active:
                    return Response(
                        {
                            "message": "User is already Verified",
                            "data": {"response": "Your account is already verified."},
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                verification_code = VerificationCode.generate_code()
                verification_code.save()
                message = {
                    "subject": "Verification Code",
                    "html_template": "verification_code.html",
                    "data": {"code": verification_code.code, "email": email},
                }
                message_to_user(email=email, **message)
                response = {
                    "message": "Success",
                    "data": {
                        "response": "Your confirmation code has been sent to your email"
                    },
                }
            return Response(response, status=status.HTTP_200_OK)
        response = {"message": "User not found", "data": {"resposne": "User not found"}}
        return Response(response, status=status.HTTP_200_OK)


class CreateContactUsAPIView(CreateAPIView):
    queryset = ContactUs.objects.all()
    serializer_class = ContactUsSerializer
    permission_classes = [rest_permissions.AllowAny]


class ListContactUsAPIView(ListAPIView):
    serializer_class = ContactUsSerializer
    queryset = ContactUs.objects.all()
    permission_classes = [IsAuthenticated, permissions.IsAdminOrSuperUser]


class ReplyContactAPIView(UpdateAPIView):
    serializer_class = ModifyContactUsSerializer
    queryset = ContactUs.objects.all()
    permission_classes = [IsAuthenticated, permissions.IsAdminOrSuperUser]
    lookup_url_kwarg = "contact_id"


class ForgotPasswordOTPCreateAPIView(GenericAPIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=ForgotPasswordOTPCreateSerializer,
        responses={200: ForgotPasswordOTPSerializer},
    )
    def post(self, request, **kwargs):
        serializer = ForgotPasswordOTPCreateSerializer(
            data=request.data, context=self.get_serializer_context()
        )
        if serializer.is_valid(raise_exception=True):
            user = User.objects.filter(
                email=serializer.validated_data.get("email"),
                is_deleted=False,
            ).first()
            if user:
                otp = ForgotPasswordOTPSerializer(
                    data=dict(
                        user=user.pk,
                        otp="".join([random.choice(string.digits) for i in range(6)]),
                    )
                )
                otp.is_valid(raise_exception=True)
                otp.save()
                return Response(
                    data={
                        "message": "If you have an account with us, you'll receive an email",
                        "data": None,
                        "error": None,
                    }
                )
        return Response(
            {
                "message": "If you have an account with use you'll receive an email.",
                "data": None,
                "error": None,
            }
        )


class VerifyForgotPasswordOTPAPIView(GenericAPIView):
    serializer_class = VerifyChangeForgotPasswordSerializer
    permission_classes = [AllowAny]

    def post(self, request, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid(raise_exception=True):
            serializer.change_password()
            return Response(
                data={
                    "message": "Password Changed",
                    "data": serializer.data,
                    "error": None,
                }
            )
        return Response()


class UserChangePasswordAPIView(GenericAPIView):
    serializer_class = UserChangePasswordSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, **kwargs):
        serializer = self.get_serializer(
            data=request.data,
            context=({**self.get_serializer_context(), "user": request.user}),
        )
        if serializer.is_valid(raise_exception=True):
            serializer.change_password()
            return Response(
                data={
                    "message": "Password Changed",
                    "data": serializer.data,
                    "error": None,
                }
            )
        return Response()


class UserDeleteAPIView(GenericAPIView):
    serializer_class = UserDeleteSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, **kwargs):
        serializer = self.get_serializer(
            data=request.data,
            context=({**self.get_serializer_context(), "user": request.user}),
        )
        if serializer.is_valid(raise_exception=True):
            serializer.delete_user()
            return Response(
                data={
                    "message": "User Deleted",
                    "data": serializer.data,
                    "error": None,
                }
            )
        return Response()


class UserSecurityQuestionViewSet(ModelViewSet):
    serializer_class = UserSecurityQuestionSerializer
    queryset = UserSecurityQuestion.objects.all()
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return self.queryset.filter(user=self.request.user)

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def list_questions(self, request):
        """
        Returns a list of predefined security questions.
        """
        questions = [
            "What was your childhood nickname?",
            "In what city did you meet your spouse/significant other?",
            "What is the name of your favorite childhood friend?",
            "What street did you live on in third grade?",
            "What is your oldest sibling's birthday month and year? (e.g., January 1900)",
            "What is the middle name of your youngest child?",
            "What is your oldest sibling's middle name?",
            "What school did you attend for sixth grade?",
            "What was your childhood phone number including area code? (e.g., 000-000-0000)",
            "What is your oldest cousin's first and last name?",
        ]
        return Response({"questions": questions}, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def get_user_questions(self, request):
        """
        Returns the security questions set by the authenticated user.
        """
        questions = self.get_queryset()
        serializer = self.get_serializer(questions, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
