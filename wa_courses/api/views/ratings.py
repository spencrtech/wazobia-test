"""
Contains classes Serializers
Modify - Classes that begin with Modify mean that there are
        limited field of the real class they can modify.

"""

from rest_framework import (  # noqa
    generics as rest_generics,
    permissions as rest_permissions,
    parsers as rest_parsers,
    status as rest_status,
    response as rest_response,
)


from wa_courses.api import serializers, permissions, pagination  # noqa
from wa_courses.filters import courses_filters
from wa_courses import models, mixins  # noqa


class CreateCourseRatingAPIView(rest_generics.CreateAPIView):
    """
    Creates Course Rating For A User
    """

    permission_classes = (
        rest_permissions.IsAuthenticated,
        permissions.StudentPermissionOnly,
    )
    serializer_class = serializers.CourseRatingSerializer
    queryset = models.CourseRating.objects.all()


class ListCourseRatingsAPIView(
    pagination.HandleDefaultPagination, rest_generics.ListAPIView
):
    permission_classes = (
        rest_permissions.IsAuthenticated,
        permissions.StudentPermissionOnly,
    )
    serializer_class = serializers.CourseRatingSerializer
    queryset = models.CourseRating.objects.all()

    def get_queryset(self):
        return super().get_queryset().filter(course=self.kwargs["course_id"])


class RetrieveUpdateCourseRatingAPIView(rest_generics.RetrieveUpdateAPIView):
    """
    Update a course rating
    """

    serializer_class = serializers.ModifyCourseRatingSerializer
    queryset = models.CourseRating.objects.all()
    lookup_url_kwarg = "id"
    permission_classes = (
        rest_permissions.IsAuthenticated,
        permissions.StudentPermissionOnly,
        permissions.UserObjectPermission,
    )


class RetrieveUpdateCourseRatingWithCurrentUserAPIView(
    rest_generics.RetrieveUpdateAPIView
):
    """Retrieve/Update Course Rating Using Current User And Course"""

    serializer_class = serializers.ModifyCourseRatingSerializer
    queryset = models.CourseRating.objects.all()
    lookup_url_kwarg = "course_id"
    permission_classes = (
        rest_permissions.IsAuthenticated,
        permissions.StudentPermissionOnly,
        permissions.UserObjectPermission,
    )

    def get_queryset(self):
        user = self.request.user
        return super().get_queryset().filter(user=user)


class ListCourseByRegistrationsCountAPIView(rest_generics.ListAPIView):
    """Return Course By The Order Of Registration"""

    serializer_class = serializers.MinifiedCourseSerializer
    queryset = models.Course.objects.order_by(
        "-student_registrations_count", "-created_at"
    )
    filterset_class = courses_filters.CourseFilter
