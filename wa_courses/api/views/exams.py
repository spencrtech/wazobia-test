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

from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample  # noqa
from drf_spectacular.types import OpenApiTypes  # noqa

from wa_courses.filters import courses_filters, quizzes_filters  # noqa


from wa_courses.api import serializers, permissions, pagination  # noqa
from wa_courses import models, mixins


class CreateCourseExamAPIView(rest_generics.CreateAPIView):
    """Endpoint that create course exam"""

    serializer_class = serializers.CreateCourseExamSerializer
    queryset = models.CourseExam.objects.all()
    permission_classes = (rest_permissions.IsAuthenticated, permissions.IsAdminOrSuperUser)


class RetrieveUpdateDestroyCourseExamAPIView(rest_generics.RetrieveUpdateDestroyAPIView):
    serializer_class = serializers.CreateCourseExamSerializer
    queryset = models.CourseExam.objects.all()
    permission_classes = (rest_permissions.IsAuthenticated, permissions.IsAdminOrSuperUserOrReadOnly)
    lookup_url_kwarg = "exam_id"


class CreateCourseExamQuestionAPIView(rest_generics.CreateAPIView):
    """Endpoint that create question for a course exam"""

    serializer_class = serializers.CreateCourseExamQuestionSerializer
    permission_classes = (rest_permissions.IsAuthenticated, permissions.IsAdminOrSuperUser)
    queryset = models.CourseExamQuestion.objects.all()


class RUDCourseExamQuestionAPIView(rest_generics.RetrieveUpdateDestroyAPIView):
    __doc__ = """Retrieve Update Course Exam Question"""
    serializer_class = serializers.ModifyCourseExamQuestionSerializer
    permission_classes = (rest_permissions.IsAuthenticated, permissions.IsAdminOrSuperUserOrReadOnly)
    queryset = models.CourseExamQuestion.objects.all()
    lookup_url_kwarg = "id"


class GetExamScoreOverviewAPIView(rest_generics.GenericAPIView):
    serializer_class = serializers.ExamScoreOverviewSerializer
    queryset = models.CourseExamQuestionAttempt.objects.all()
    permission_classes = (rest_permissions.IsAuthenticated, permissions.StudentPermissionOnly)

    def get(self, request, *args, **kwargs):
        data = models.CourseExamQuestionAttempt.get_overview(exam=kwargs["exam_id"], student=self.request.user).first()
        return rest_response.Response(
            {"message": "EXAM SCORE", "data": data, "error": None}, status=rest_status.HTTP_200_OK
        )


class RUDCourseExamQuestionOptionAPIView(rest_generics.RetrieveUpdateDestroyAPIView):
    serializer_class = serializers.ModifyExamQuestionOptionSerializer
    permission_classes = (rest_permissions.IsAuthenticated, permissions.IsAdminOrSuperUserOrReadOnly)
    queryset = models.CourseExamQuestionOption.objects.all()
    lookup_url_kwarg = "id"


class RUDCourseExamQuestionAnswerAPIView(rest_generics.RetrieveUpdateDestroyAPIView):
    serializer_class = serializers.ModifyExamAnswerSerializer
    permission_classes = (rest_permissions.IsAuthenticated, permissions.IsAdminOrSuperUserOrReadOnly)
    queryset = models.CourseExamQuestionAnswer.objects.all()
    lookup_url_kwarg = "id"


class CreateBulkCourseExamQuestionOptionAPIView(rest_generics.CreateAPIView):
    serializer_class = serializers.CreateCourseExamQuestionOptionSerializer
    permission_classes = (rest_permissions.IsAuthenticated, permissions.IsAdminOrSuperUser)
    queryset = models.CourseExamQuestionOption.objects.all()
    pagination_class = ""

    @extend_schema(
        request=serializers.CreateCourseExamQuestionOptionSerializer(many=True),
        responses=serializers.CreateCourseExamQuestionOptionSerializer(many=True),
        # methods=["POST"]
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)

    def get_serializer(self, *args, **kwargs):
        """
        Return the serializer instance that should be used for validating and
        deserializing input, and for serializing output.
        """
        serializer_class = self.get_serializer_class()
        kwargs.setdefault("context", self.get_serializer_context())
        kwargs["many"] = True
        return serializer_class(*args, **kwargs)


class CreateBulkCourseExamQuestionAnswerAPIView(rest_generics.CreateAPIView):
    serializer_class = serializers.CreateCourseExamQuestionAnswerSerializer
    permission_classes = (rest_permissions.IsAuthenticated, permissions.IsAdminOrSuperUser)
    queryset = models.CourseExamQuestionAnswer.objects.all()
    pagination_class = ""

    @extend_schema(
        request=serializers.CreateCourseExamQuestionAnswerSerializer(many=True),
        responses=serializers.CreateCourseExamQuestionAnswerSerializer(many=True),
        # methods=["POST"]
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)

    def get_serializer(self, *args, **kwargs):
        """
        Return the serializer instance that should be used for validating and
        deserializing input, and for serializing output.
        """
        serializer_class = self.get_serializer_class()
        kwargs.setdefault("context", self.get_serializer_context())
        kwargs["many"] = True
        return serializer_class(*args, **kwargs)


class CreateCourseExamQuestionAttempt(rest_generics.CreateAPIView):
    serializer_class = serializers.CourseExamQuestionAttemptSerializer
    permission_classes = (rest_permissions.IsAuthenticated, permissions.StudentPermissionOnly)
    queryset = models.CourseExamQuestionAttempt.objects.all()


@method_decorator(
    extend_schema(
        request=serializers.BulkCourseExamQuestionAttemptSerializer(many=True),
        responses=serializers.BulkCourseExamQuestionAttemptSerializer(many=True),
    ),
    name="post",
)
class CreateBulkCourseExamQuestionAttempt(rest_generics.CreateAPIView):
    serializer_class = serializers.BulkCourseExamQuestionAttemptSerializer
    permission_classes = (rest_permissions.IsAuthenticated, permissions.StudentPermissionOnly)
    queryset = models.CourseExamQuestionAttempt.objects.all()
    pagination_class = None

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return rest_response.Response(serializer.data, status=rest_status.HTTP_201_CREATED, headers=headers)


@method_decorator(
    extend_schema(
        request=serializers.BulkCourseExamQuestionAttemptUpdateSerializer(many=True),
        responses=serializers.BulkCourseExamQuestionAttemptUpdateSerializer(many=True),
    ),
    name="patch",
)
@method_decorator(
    extend_schema(
        request=serializers.BulkCourseExamQuestionAttemptUpdateSerializer(many=True),
        responses=serializers.BulkCourseExamQuestionAttemptUpdateSerializer(many=True),
    ),
    name="put",
)
class BulkUpdateCourseExamQuestionAttempt(rest_generics.UpdateAPIView):
    serializer_class = serializers.BulkCourseExamQuestionAttemptUpdateSerializer
    permission_classes = (rest_permissions.IsAuthenticated, permissions.StudentPermissionOnly)
    queryset = models.CourseExam.objects.all()
    lookup_url_kwarg = "exam_id"
    pagination_class = None

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", True)
        instance = self.get_object()
        attempted = instance.questions_attempted_by_student.filter(student=request.user)
        serializer = self.get_serializer(attempted, data=request.data, partial=partial, many=True)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)

        if getattr(instance, "_prefetched_objects_cache", None):
            # If 'prefetch_related' has been applied to a queryset, we need to
            # forcibly invalidate the prefetch cache on the instance.
            instance._prefetched_objects_cache = {}

        return rest_response.Response(serializer.data)


class RetrieveCourseExamAttempted(mixins.RequestMessageMixins, rest_generics.RetrieveAPIView):
    serializer_class = serializers.CourseExamAttemptedSerializer
    permission_classes = (rest_permissions.IsAuthenticated,)
    queryset = models.CourseExam.objects.all()
    lookup_field = "pk"
    lookup_url_kwarg = "exam_id"
    RETRIEVE_200_MESSAGE = "Contains Exam Question Answered By Student With The Questions"


class ListCourseExamQuestionAttemptAPIView(mixins.RequestMessageMixins, rest_generics.ListAPIView):
    serializer_class = serializers.CourseExamQuestionAttemptSerializer
    queryset = models.CourseExamQuestionAttempt.objects.all()
    filterset_class = courses_filters.ExamQuestionAttemptFilter


class ListCourseExamAPIView(rest_generics.ListAPIView):
    """
    List all exams relating to `course_id` provided
    """

    serializer_class = serializers.CourseExamSerializer
    queryset = models.CourseExam.objects.all()
    filterset_class = courses_filters.CourseExamFilter

    def get_queryset(self):
        course_id = self.kwargs["course_id"]
        return super().get_queryset().filter(course=course_id)


class ListMyOverviewAPIView(rest_generics.ListAPIView):
    """List The Current User Exam Overviews"""

    serializer_class = serializers.ExamOverviewSerializer
    pagination_class = None
    queryset = models.CourseExamQuestionAttempt.get_overview()

    def get_queryset(self):
        return super().get_queryset().filter(student=self.kwargs["student_id"])
