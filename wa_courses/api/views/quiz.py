"""
Contains classes Serializers
Modify - Classes that begin with Modify mean that there are
        limited field of the real class they can modify.

"""

from django.utils.decorators import method_decorator
from rest_framework import (  # noqa
    generics as rest_generics,
    permissions as rest_permissions,
    parsers as rest_parsers,
    status as rest_status,
    response as rest_response,
)
from drf_spectacular.utils import extend_schema
from wa_courses.filters import courses_filters, quizzes_filters  # noqa


from wa_courses.api import serializers, permissions, pagination  # noqa
from wa_courses import models, mixins, constants  # noqa

SADMIN_OR_READONLY = (rest_permissions.IsAuthenticated, permissions.IsAdminOrSuperUserOrReadOnly)
SUPER_OR_ADMIN = (rest_permissions.IsAuthenticated, permissions.IsAdminOrSuperUser)
STUDENT_ONLY = (rest_permissions.IsAuthenticated, permissions.StudentPermissionOnly)
STUDENT_OBJECT_PERMSSION = (permissions.StudenObjectPermission,)


class CreateQuizAPIView(rest_generics.CreateAPIView):
    """Create Quiz For Course"""

    serializer_class = serializers.QuizSerializer
    queryset = models.Quiz.objects.all()
    permission_classes = SUPER_OR_ADMIN


class ListQuizAPIView(mixins.RequestMessageMixins, rest_generics.ListAPIView):
    """
    List all quiz relating to `module_id` provided
    """

    LIST_200_MESSAGE = "Quizzes Retrieved Successfully"
    serializer_class = serializers.ReadOnlyQuizSerializer
    queryset = models.Quiz.objects.all()
    filterset_class = quizzes_filters.QuizFilter

    def get_queryset(self):
        module_id = self.kwargs["module_id"]
        return models.Quiz.objects.filter(module=module_id)


class ListQuickFireAttemptOverviewAPIView(pagination.HandleDefaultPagination, rest_generics.ListAPIView):
    queryset = models.QuickFireQuestionAttempt.get_overview()
    serializer_class = serializers.QuickFireAttemptOverviewSerializer
    filterset_class = quizzes_filters.QuickFireQuestionAttemptFilter


class RetrieveUpdateDestroyQuizAPIView(rest_generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, Update, Destroy A Quiz Specific To A Course
    """

    permission_classes = SADMIN_OR_READONLY
    serializer_class = serializers.QuizSerializer
    queryset = models.Quiz.objects.all()


class ListCreateJigsawPuzzleAPIView(rest_generics.ListCreateAPIView):
    """
    list or create jigsaw puzzle view
    """

    permission_classes = SADMIN_OR_READONLY
    serializer_class = serializers.QuizJigsawPuzzleSerializer
    queryset = models.QuizJigsawPuzzle.objects.all()


class RetrieveUpdateDestroyJigsawPuzzleAPIView(rest_generics.RetrieveUpdateDestroyAPIView):
    permission_classes = SADMIN_OR_READONLY
    serializer_class = serializers.QuizJigsawPuzzleSerializer
    queryset = models.QuizJigsawPuzzle.objects.all()
    lookup_url_kwarg = "jigsaw_id"


class ListCreateQuizQuickFireAPIView(rest_generics.ListCreateAPIView):
    """
    list or create jigsaw puzzle view
    """

    permission_classes = SADMIN_OR_READONLY
    serializer_class = serializers.QuizQuickFireSerializer
    queryset = models.QuizQuickFire.objects.all()


class ListCreateQuizQuickFireQuestionAPIView(rest_generics.ListCreateAPIView):
    """list or create quiz fire question view"""

    permission_classes = SADMIN_OR_READONLY
    serializer_class = serializers.QuizQuickFireQuestionSerializer
    queryset = models.QuickFireQuestion.objects.all()


class ListCreateQuizQuickFireQuestionOptionAPIView(rest_generics.ListCreateAPIView):
    """
    list or create quiz quick fire option
    """

    permission_classes = SADMIN_OR_READONLY
    serializer_class = serializers.QuizQuickFireOptionSerializer
    queryset = models.QuickFireOption.objects.all()


@method_decorator(
    extend_schema(
        request=serializers.BulkQuizQuickFireQuestionUpdateSerializer(many=True),
        responses={200: serializers.BulkQuizQuickFireQuestionUpdateSerializer(many=True)},
    ),
    name="patch",
)
@method_decorator(
    extend_schema(
        request=serializers.BulkQuizQuickFireQuestionUpdateSerializer(many=True),
        responses={200: serializers.BulkQuizQuickFireQuestionUpdateSerializer(many=True)},
    ),
    name="put",
)
class BulkUpdateQuizQuickFireQuestionAPIView(rest_generics.UpdateAPIView):
    permission_classes = SADMIN_OR_READONLY
    serializer_class = serializers.BulkQuizQuickFireQuestionUpdateSerializer
    queryset = models.QuizQuickFire.objects.all()
    lookup_url_kwarg = "quick_fire_id"

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object().questions.all()
        serializer = self.get_serializer(instance, data=request.data, partial=partial, many=True)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)

        if getattr(instance, "_prefetched_objects_cache", None):
            # If 'prefetch_related' has been applied to a queryset, we need to
            # forcibly invalidate the prefetch cache on the instance.
            instance._prefetched_objects_cache = {}

        return rest_response.Response(serializer.data)

@method_decorator(
    extend_schema(
        request=serializers.BulkQuizQuickFireQuestionOptionUpdateSerializer(many=True),
        responses={200: serializers.BulkQuizQuickFireQuestionOptionUpdateSerializer(many=True)},
    ),
    name="patch",
)
@method_decorator(
    extend_schema(
        request=serializers.BulkQuizQuickFireQuestionOptionUpdateSerializer(many=True),
        responses={200: serializers.BulkQuizQuickFireQuestionOptionUpdateSerializer(many=True)},
    ),
    name="put",
)
class BulkUpdateQuizQuickFireQuestionOptionAPIView(rest_generics.UpdateAPIView):

    permission_classes = SADMIN_OR_READONLY
    serializer_class = serializers.BulkQuizQuickFireQuestionOptionUpdateSerializer
    queryset = models.QuickFireQuestion.objects.all()
    lookup_url_kwarg = "question_id"

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object().options.all()
        serializer = self.get_serializer(instance, data=request.data, partial=partial, many=True)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)

        if getattr(instance, "_prefetched_objects_cache", None):
            # If 'prefetch_related' has been applied to a queryset, we need to
            # forcibly invalidate the prefetch cache on the instance.
            instance._prefetched_objects_cache = {}

        return rest_response.Response(serializer.data)


class ListCreateQuizQuickFireQuestionAttemptAPIView(rest_generics.ListCreateAPIView):
    """
    list or create quick fire attempt for student only
    """

    permission_classes = STUDENT_ONLY
    serializer_class = serializers.QuizQuickFireQuestionAttemptSerializer
    queryset = models.QuickFireQuestionAttempt.objects.all()


@method_decorator(
    extend_schema(
        request=serializers.BulkQuizQuickFireQuestionAttemptSerializer(many=True),
        responses={200: serializers.BulkQuizQuickFireQuestionAttemptSerializer(many=True)},
    ),
    name="post",
)
class BulkQuickFireAttemptAPIView(rest_generics.CreateAPIView):
    """
    bulk quick fire attempt
    """

    serializer_class = serializers.BulkQuizQuickFireQuestionAttemptSerializer
    queryset = models.QuickFireQuestion.objects.all()
    pagination_class = None
    permission_classes = STUDENT_ONLY

    def get_serializer(self, *args, **kwargs):
        return super().get_serializer(many=True, *args, **kwargs)


@method_decorator(
    extend_schema(
        request=serializers.BulkQuizQuickFireQuestionAttemptUpdateSerializer(many=True),
        responses={200: serializers.BulkQuizQuickFireQuestionAttemptUpdateSerializer(many=True)},
    ),
    name="patch",
)
@method_decorator(
    extend_schema(
        request=serializers.BulkQuizQuickFireQuestionAttemptUpdateSerializer(many=True),
        responses={200: serializers.BulkQuizQuickFireQuestionAttemptUpdateSerializer(many=True)},
    ),
    name="put",
)
class BulkQuickFireAttemptAPIViewUpdate(rest_generics.UpdateAPIView):
    """
    bulk_quick_fire_attempt_update
    """

    serializer_class = serializers.BulkQuizQuickFireQuestionAttemptUpdateSerializer
    queryset = models.Quiz.objects.all()
    pagination_class = None
    lookup_url_kwarg = "quiz_id"
    permission_classes = STUDENT_ONLY

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object().quick_fire_attempts.filter(student=request.user)
        serializer = self.get_serializer(instance, data=request.data, partial=partial, many=True)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)

        if getattr(instance, "_prefetched_objects_cache", None):
            # If 'prefetch_related' has been applied to a queryset, we need to
            # forcibly invalidate the prefetch cache on the instance.
            instance._prefetched_objects_cache = {}

        return rest_response.Response(serializer.data)


class RetrieveUpdateDestroyQuickFireAPIView(rest_generics.RetrieveUpdateDestroyAPIView):
    permission_classes = SADMIN_OR_READONLY
    serializer_class = serializers.QuizQuickFireSerializer
    queryset = models.QuizQuickFire.objects.all()
    lookup_url_kwarg = "quick_fire_id"


class CreateJigsawImagePieceAPIView(rest_generics.CreateAPIView):
    serializer_class = serializers.JigsawImagePieceSerializer
    queryset = models.JigsawImagePiece.objects.all()
    permission_classes = SUPER_OR_ADMIN

class RUDJigsawImagePieceAPIView(rest_generics.RetrieveUpdateDestroyAPIView):
    serializer_class = serializers.JigsawImagePieceSerializer
    queryset = models.JigsawImagePiece.objects.all()
    permission_classes = SUPER_OR_ADMIN
    lookup_url_kwarg = "id"

class CreateJigsawQuestionAPIView(rest_generics.CreateAPIView):
    serializer_class = serializers.QuizJigsawQuestionSerializer
    queryset = models.JigsawPuzzleQuestion.objects.all()
    permission_classes = SUPER_OR_ADMIN


class RetrieveUpdateDestroyJigsawQuestionAPIView(rest_generics.RetrieveUpdateDestroyAPIView):
    serializer_class = serializers.QuizJigsawQuestionSerializer
    queryset = models.JigsawPuzzleQuestion.objects.all()
    permission_classes = SADMIN_OR_READONLY
    lookup_url_kwarg = "question_id"


class CreateJigsawQuestionOptionAPIView(rest_generics.CreateAPIView):
    serializer_class = serializers.QuizJigsawOptionSerializer
    queryset = models.JigsawPuzzleQuestionOption.objects.all()
    permission_classes = SUPER_OR_ADMIN


class RetrieveUpdateDestroyJisgsawQuestionOptionAPIView(rest_generics.RetrieveUpdateDestroyAPIView):
    serializer_class = serializers.QuizJigsawOptionSerializer
    queryset = models.JigsawPuzzleQuestionOption.objects.all()
    permission_classes = SADMIN_OR_READONLY
    lookup_url_kwarg = "option_id"


class CreateJigsawquestionAttemptAPIView(rest_generics.CreateAPIView):
    serializer_class = serializers.QuizJigsawPuzzleQuestionAttemptSerializer
    queryset = models.JigsawPuzzleQuestionAttempt.objects.all()
    permission_classes = STUDENT_ONLY


class RetrieveUpdateDestroyJigsawAttemptAPIView(rest_generics.RetrieveUpdateDestroyAPIView):
    serializer_class = serializers.QuizJigsawPuzzleQuestionAttemptSerializer
    queryset = models.JigsawPuzzleQuestionAttempt.objects.all()
    permission_classes = STUDENT_ONLY + STUDENT_OBJECT_PERMSSION
    lookup_url_kwarg = "jigsaw_attempt_question_id"


@method_decorator(
    extend_schema(
        request=serializers.BulkCreateJigsawPuzzleAttemptSerializer(many=True),
        responses={200: serializers.BulkCreateJigsawPuzzleAttemptSerializer(many=True)},
    ),
    name="post",
)
class BulkCreateJigsawPuzzleAttemptAPIView(rest_generics.CreateAPIView):
    serializer_class = serializers.BulkCreateJigsawPuzzleAttemptSerializer
    permission_classes = STUDENT_ONLY
    queryset = models.JigsawPuzzleQuestionAttempt.objects.all()
    pagination_class = None


@method_decorator(
    extend_schema(
        request=serializers.BulkUpdateJigsawPuzzleAttemptSerializer(many=True),
        responses={200: serializers.BulkUpdateJigsawPuzzleAttemptSerializer(many=True)},
    ),
    name="patch",
)
@method_decorator(
    extend_schema(
        request=serializers.BulkUpdateJigsawPuzzleAttemptSerializer(many=True),
        responses={200: serializers.BulkUpdateJigsawPuzzleAttemptSerializer(many=True)},
    ),
    name="put",
)
class BulkUpdateJigsawPuzzleAttemptAPIView(rest_generics.UpdateAPIView):
    serializer_class = serializers.BulkUpdateJigsawPuzzleAttemptSerializer
    pagination_class = None
    permission_classes = STUDENT_ONLY
    queryset = models.Quiz.objects.all()
    lookup_url_kwarg = "quiz_id"

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object().jigsaw_attempts.filter(student=request.user)
        serializer = self.get_serializer(instance, data=request.data, partial=partial, many=True)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)

        if getattr(instance, "_prefetched_objects_cache", None):
            # If 'prefetch_related' has been applied to a queryset, we need to
            # forcibly invalidate the prefetch cache on the instance.
            instance._prefetched_objects_cache = {}

        return rest_response.Response(serializer.data)
