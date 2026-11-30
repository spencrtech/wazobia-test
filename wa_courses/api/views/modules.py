"""
Contains classes Serializers
Modify - Classes that begin with Modify mean that there are
        limited field of the real class they can modify.

"""

from django.utils.decorators import method_decorator  # noqa
from rest_framework import (  # noqa
    generics as rest_generics,
    permissions as rest_permissions,
    parsers as rest_parsers,
    status as rest_status,
    response as rest_response,
)

from wa_courses.api import serializers, permissions, pagination  # noqa
from wa_courses import models, mixins  # noqa


class CreateCourseModuleAPIView(rest_generics.CreateAPIView):
    """
    Create Course Module
    """

    permission_classes = (rest_permissions.IsAuthenticated, permissions.IsAdminOrSuperUser)
    serializer_class = serializers.CourseModuleSerializer
    queryset = models.Module.objects.all()


class CreateCourseModuleContentAPIView(rest_generics.CreateAPIView):
    """
    Create Course Module Content
    """

    permission_classes = (rest_permissions.IsAuthenticated, permissions.IsAdminOrSuperUser)
    serializer_class = serializers.CourseModuleContentSerializer
    parser_classes = (rest_parsers.MultiPartParser, rest_parsers.JSONParser)
    queryset = models.ModuleContent.objects.all()


class RetrieveUpdateDestroyCourseModuleContentAPIView(rest_generics.RetrieveUpdateDestroyAPIView):
    permission_classes = (rest_permissions.IsAuthenticated, permissions.IsAdminOrSuperUser)
    serializer_class = serializers.CourseModuleContentSerializer
    parser_classes = (rest_parsers.MultiPartParser, rest_parsers.JSONParser)
    queryset = models.ModuleContent.objects.all()
    lookup_url_kwarg = "id"


class CreateModuleContentProgressAPIView(rest_generics.CreateAPIView):
    """
    This View has been `disabled` all request made to this endpoint
    will deny.
    """

    permission_classes = (
        rest_permissions.IsAuthenticated,
        permissions.StudentPermissionOnly,
    )
    serializer_class = serializers.CourseModuleContentProgressSerializer
    queryset = models.ModuleContentProgress.objects.all()


class RetrieveUpdateCourseModuleContentProgressAPIView(rest_generics.RetrieveUpdateAPIView):
    """
    Retrieve and Update module content progress
    """

    permission_classes = (rest_permissions.IsAuthenticated,)
    serializer_class = serializers.ModifyCourseModuleContentProgressSerializer
    queryset = models.ModuleContentProgress.objects.all()
    lookup_url_kwarg = "id"
