"""
Contains classes Serializers
Modify - Classes that begin with Modify mean that there are
        limited field of the real class they can modify.
"""

from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_headers

from rest_framework import (  # noqa
    generics as rest_generics,
    permissions as rest_permissions,
    parsers as rest_parsers,
    status as rest_status,
    response as rest_response,
    filters as rest_filters,
    exceptions as rest_exceptions,
)
from wa_courses.filters import courses_filters  # noqa


from wa_courses.api import serializers, permissions, pagination  # noqa
from wa_courses import models  # noqa

from .utils import vary_on_headers as avary_on_headers, cache_page as acache_page


class CreateCourseProgressAPIView(rest_generics.CreateAPIView):
    """Creates Course Progress API View"""

    permission_classes = (
        rest_permissions.IsAuthenticated,
        permissions.StudentPermissionOnly,
    )
    serializer_class = serializers.CourseProgressSerializer
    queryset = models.CourseProgress.objects.all()


class RetrieveUpdateCourseProgressAPIView(rest_generics.RetrieveUpdateAPIView):
    """
    Retreive Update Course Progress API View and Those Who can
    retrieve or update a course progress is those who created it
    """

    permission_classes = (
        rest_permissions.IsAuthenticated,
        permissions.StudentPermissionOnly,
    )
    serializer_class = serializers.ModifyCourseProgressSerializer
    queryset = models.CourseProgress.objects.all()
    lookup_url_kwarg = "id"


class RetrieveUpdateCourseProgressByCourseAPIView(rest_generics.RetrieveUpdateAPIView):
    """
    Retreive Update Course Progress API View and Those Who can
    retrieve or update a course progress is those who created it
    """

    permission_classes = (
        rest_permissions.IsAuthenticated,
        permissions.StudentPermissionOnly,
    )
    serializer_class = serializers.ModifyCourseProgressSerializer
    queryset = models.CourseProgress.objects.all()
    lookup_url_kwarg = "course_id"
    lookup_field = "course"

    def get_queryset(self):
        return super().get_queryset().filter(student=self.request.user)


def course_r_condition(req):
    return (
        False
        if req.user
        and req.user.is_authenticated
        and (req.user.is_admin or req.user.is_superuser)
        else True
    )


@method_decorator(acache_page(60 * 5, condition=course_r_condition), "retrieve")
@method_decorator(
    avary_on_headers(
        "Authorization",
        condition=course_r_condition,
    ),
    "retrieve",
)
class RetrieveUpdateDestroyCourseAPIView(rest_generics.RetrieveUpdateDestroyAPIView):
    """
    Retreive, Update, Destroy Each Course
    """

    permission_classes = (
        rest_permissions.IsAuthenticatedOrReadOnly,
        permissions.RestrictCourseObjectDeletionPermission,
    )
    serializer_class = serializers.CourseSerializer
    queryset = models.Course.objects.all()

    def perform_update(self, serializer):
        # Server-side guard for the progressive (step-by-step) creation flow:
        # block the *publish transition* of a course that has no content, so an
        # incomplete course can't be taken live. This only fires when the request
        # actually moves a not-yet-published course into the published state —
        # ordinary edits (rename, price, free_list, ...) to a course that is
        # already live are unaffected.
        instance = serializer.instance
        data = serializer.validated_data
        currently_published = instance.is_available and not instance.is_drafted
        will_be_available = data.get("is_available", instance.is_available)
        will_be_drafted = data.get("is_drafted", instance.is_drafted)
        will_be_published = will_be_available and not will_be_drafted
        is_publish_transition = will_be_published and not currently_published
        if is_publish_transition and not instance.modules.exists():
            raise rest_exceptions.ValidationError(
                {
                    "detail": "A course must have at least one module before it can "
                    "be published."
                }
            )
        serializer.save()


class UpdateCourseCategoryAPIView(rest_generics.UpdateAPIView):
    """
    Update, Course Categories
    """

    permission_classes = (
        rest_permissions.IsAuthenticated,
        permissions.IsAdminOrSuperUser,
    )
    serializer_class = serializers.CourseCategorySerializer
    queryset = models.CourseCategory.objects.all()
    lookup_url_kwarg = "pk"


class RetrieveDestroyCourseCategoryAPIView(rest_generics.RetrieveDestroyAPIView):
    """Retrieve Or Destroy API View"""

    permission_classes = (
        rest_permissions.IsAuthenticated,
        permissions.IsAdminOrSuperUserOrReadOnly,
    )
    serializer_class = serializers.CourseCategorySerializer
    queryset = models.CourseCategory.objects.all()
    lookup_url_kwarg = "pk"

    def destroy(self, request, *args, **kwargs):
        # Block deletion while the category still has courses; the client must
        # reassign or remove those courses first.
        instance = self.get_object()
        course_count = instance.courses.count()
        if course_count:
            return rest_response.Response(
                {
                    "message": "Cannot delete a category that still has courses. "
                    "Reassign or remove them first.",
                    "data": {"courses": course_count},
                },
                status=rest_status.HTTP_409_CONFLICT,
            )
        return super().destroy(request, *args, **kwargs)


class CreateCourseCategoryAPIView(rest_generics.CreateAPIView):
    """
    Create, Course Category
    """

    permission_classes = (
        rest_permissions.IsAuthenticated,
        permissions.IsAdminOrSuperUser,
    )
    serializer_class = serializers.CourseCategorySerializer
    queryset = models.CourseCategory.objects.all()


class ListCourseCategoryAPIView(
    pagination.HandleDefaultPagination, rest_generics.ListAPIView
):
    """
    List, Course Categories
    """

    permission_classes = (rest_permissions.IsAuthenticatedOrReadOnly,)
    serializer_class = serializers.CourseCategorySerializer
    queryset = models.CourseCategory.objects.all()
    # `search` comes from CourseCategoryFilter; paginate for {count, results}.
    filterset_class = courses_filters.CourseCategoryFilter
    pagination_class = pagination.StandardResultsSetPagination


@method_decorator(cache_page(60 * 5), "list")
@method_decorator(vary_on_headers("Authorization"), "list")
class ListCourseAPIView(rest_generics.ListAPIView):
    """
    List Available Courses
    """

    serializer_class = serializers.CourseSerializer
    queryset = models.Course.objects.all()
    filterset_class = courses_filters.CourseFilter


@method_decorator(cache_page(60 * 5), "list")
@method_decorator(vary_on_headers("Authorization"), "list")
class ListMinifiedCourseAPIView(pagination.HandleDefaultPagination, rest_generics.ListAPIView):
    """
    List Minified Available Courses
    """

    serializer_class = serializers.MinifiedCourseSerializer
    queryset = models.Course.objects.all()
    # `search` + is_available/is_drafted come from CourseFilter. Default to
    # paginated {count, results}; paginate=false still returns the full list.
    filterset_class = courses_filters.CourseFilter
    permission_classes = [rest_permissions.AllowAny]
    pagination_class = pagination.StandardResultsSetPagination


class CreateCourseAPIView(rest_generics.CreateAPIView):
    """
    Create Course
    """

    permission_classes = (
        rest_permissions.IsAuthenticated,
        permissions.IsAdminOrSuperUser,
    )
    parser_classes = (rest_parsers.MultiPartParser, rest_parsers.JSONParser)
    serializer_class = serializers.CourseSerializer
    queryset = models.Course.objects.all()


class CreateCourseTreeAPIView(rest_generics.CreateAPIView):
    """
    Atomically create a whole course tree (modules/contents and
    exams/questions/options/answers) in one transactional request. On any
    failure nothing is persisted. Media files are uploaded separately.
    """

    permission_classes = (
        rest_permissions.IsAuthenticated,
        permissions.IsAdminOrSuperUser,
    )
    parser_classes = (rest_parsers.JSONParser,)
    serializer_class = serializers.AtomicCourseCreateSerializer
    queryset = models.Course.objects.all()


class CreateCourseCommentAPIView(rest_generics.CreateAPIView):
    """
    Create Comment For On A Particular Course
    """

    serializer_class = serializers.CourseCommentSerializer
    queryset = models.CourseComment.objects.all()
    permission_classes = (rest_permissions.IsAuthenticated,)


class RetrieveUpdateDestroyCourseCommentAPIView(
    rest_generics.RetrieveUpdateDestroyAPIView
):
    """Retrieve Update Destroy Course Comment API View"""

    serializer_class = serializers.ReadOnlyCourseCommentSerializer
    queryset = models.CourseComment.objects.all()
    permission_classes = (rest_permissions.IsAuthenticated,)
    lookup_url_kwarg = "course_comment_id"


class ListCourseCommentByCourseAPIView(
    pagination.HandleDefaultPagination, rest_generics.ListAPIView
):
    serializer_class = serializers.ReadOnlyCourseCommentSerializer
    queryset = models.CourseComment.objects.all()
    permission_classes = (rest_permissions.IsAuthenticated,)

    def get_queryset(self):
        return super().get_queryset().filter(course=self.kwargs["course_id"])


class ListCourseCommentAPIView(
    pagination.HandleDefaultPagination, rest_generics.ListAPIView
):
    serializer_class = serializers.ReadOnlyCourseCommentSerializer
    queryset = models.CourseComment.objects.all()
    permission_classes = (rest_permissions.IsAuthenticated,)


class ListCourseRegistrationAPIView(rest_generics.ListAPIView):
    """List All Student Course Registrations"""

    serializer_class = serializers.CourseRegistrationSerializer
    queryset = models.CourseRegistration.objects.all()


class CreateCourseRegistrationAPIView(rest_generics.CreateAPIView):
    """Endpoints That Allows Students TO Register For Course"""

    serializer_class = serializers.CourseRegistrationSerializer
    queryset = models.CourseRegistration.objects.all()
    permission_classes = (
        rest_permissions.IsAuthenticated,
        permissions.StudentPermissionOnly,
        permissions.FeatureLockedPermission,
    )


class UnlockedCreateCourseRegistrationAPIView(CreateCourseRegistrationAPIView):
    """Endpoints That Allows Students TO Register For Course without feature lock"""

    permission_classes = (
        rest_permissions.IsAuthenticated,
        permissions.StudentPermissionOnly,
    )
