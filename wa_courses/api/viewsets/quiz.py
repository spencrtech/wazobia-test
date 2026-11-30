from rest_framework import (
    viewsets,
    permissions as rest_permissions,
    decorators,
    response as rest_response,
    status as rest_status,
)
from drf_spectacular.utils import extend_schema
from wa_courses import models
from wa_courses.api import serializers, permissions
from . import actions

AUTHENTICATED_ONLY = [rest_permissions.IsAuthenticated]
ADMIN_UNSAFE_PERMISSIONS = [rest_permissions.IsAuthenticated, permissions.AdminViewsetPermission]
ADMIN_PERMISSIONS = [rest_permissions.IsAuthenticated, permissions.IsAdminOrSuperUser]
ADMIN_OR_READONLY_PERMISSION = [rest_permissions.IsAuthenticated, permissions.IsAdminOrSuperUserOrReadOnly]
STUDENT_ONLY_PERMISSIONS = [
    rest_permissions.IsAuthenticated,
    permissions.StudentPermissionOnly,
    permissions.StudenObjectPermission,
]

FEATURE_LOCKED_PERMISSION = [permissions.FeatureLockedPermission]


class QuizCrosswordPuzzleViewsets(viewsets.ModelViewSet):
    queryset = models.QuizCrosswordPuzzle.objects.all()
    serializer_class = serializers.QuizCrosswordPuzzleSerializer
    lookup_url_kwarg = "crossword_id"
    permission_classes = ADMIN_UNSAFE_PERMISSIONS
    create_cell_serializer = actions.serializers.ActionCreateCellSerializer
    word_and_hint_serializer = actions.serializers.ActionWordAndHintSerializer

    @extend_schema(responses={200: serializers.QuizCrosswordPuzzleAttemptTemplateSerializer(many=True)})
    @decorators.action(detail=True, methods=["GET"], permission_classes=AUTHENTICATED_ONLY, pagination_class=None)
    def list_crossword_opponents(self, request, **kwargs):
        student = request.user
        crossword = self.get_object()
        templates = models.QuizCrosswordPuzzleAttemptTemplate.objects.filter(crossword_puzzle=crossword).exclude(
            student=student
        )
        return rest_response.Response(
            serializers.QuizCrosswordPuzzleAttemptTemplateSerializer(templates, many=True).data,
            status=rest_status.HTTP_200_OK,
        )

    @extend_schema(request=actions.serializers.ActionCreateCellSerializer)
    @decorators.action(methods=["post"], detail=True)
    def create_cell(self, request, **kwargs):
        crossword = self.get_object()
        serializer = self.get_create_cell_serializer(data=request.data, crossword_context=crossword)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        crossword_serializer = self.get_serializer(crossword)
        return rest_response.Response(crossword_serializer.data)

    @extend_schema(request=actions.serializers.ActionCreateCellSerializer(many=True))
    @decorators.action(methods=["post"], detail=True)
    def bulk_create_cell(self, request, **kwargs):
        crossword = self.get_object()
        serializer = self.get_create_cell_serializer(data=request.data, many=True, crossword_context=crossword)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        crossword_serializer = self.get_serializer(crossword)  # noqa
        return rest_response.Response(serializer.data)

    @extend_schema(request=actions.serializers.ActionWordAndHintSerializer)
    @decorators.action(methods=["post"], detail=True)
    def create_word_and_hint(self, request, **kwargs):
        crossword = self.get_object()
        serializer = self.get_word_and_hint_serializer(data=request.data, crossword_context=crossword)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        crossword_serializer = self.get_serializer(crossword)
        return rest_response.Response(crossword_serializer.data)

    def get_create_cell_serializer(self, *args, **kwargs):
        passed_context = {}
        if kwargs.get("crossword_context", None):
            passed_context["crossword"] = kwargs.pop("crossword_context")
        context = {**passed_context, **self.get_serializer_context()}
        return self.create_cell_serializer(context=context, *args, **kwargs)

    def get_word_and_hint_serializer(self, *args, **kwargs):
        passed_context = {}
        if kwargs.get("crossword_context", None):
            passed_context["crossword"] = kwargs.pop("crossword_context")
        context = {**passed_context, **self.get_serializer_context()}
        return self.word_and_hint_serializer(context=context, *args, **kwargs)


class WordAndHintViewsets(viewsets.ModelViewSet):
    queryset = models.QuizWordAndHint.objects.all()
    serializer_class = serializers.QuizWordAndHintSerializer
    lookup_url_kwarg = "word_and_hint_id"
    permission_classes = ADMIN_UNSAFE_PERMISSIONS


class CrosswordCellsViewsets(viewsets.ModelViewSet):
    queryset = models.QuizCrosswordPuzzleCell.objects.all()
    serializer_class = serializers.QuizCrosswordCellSerializer
    lookup_url_kwarg = "crossword_cell_id"
    permission_classes = ADMIN_UNSAFE_PERMISSIONS


class QuizCrosswordPuzzleAttemptsViewsets(viewsets.ModelViewSet):
    queryset = models.QuizCrosswordPuzzleAttempt.objects.all()
    serializer_class = serializers.QuizCrosswordPuzzleAttemptSerializer
    lookup_url_kwarg = "crossword_attempts_id"
    permission_classes = STUDENT_ONLY_PERMISSIONS + FEATURE_LOCKED_PERMISSION


class QMemoryMatchViewsets(viewsets.ModelViewSet):
    queryset = models.QMemoryMatch.objects.all()
    serializer_class = serializers.QMemoryMatchSerializer
    permission_classes = ADMIN_OR_READONLY_PERMISSION
    lookup_url_kwarg = "quiz_id"
    lookup_field = "quiz"

    @extend_schema(request=actions.AQWordGroupSerializer(many=True))
    @decorators.action(methods=["POST"], detail=True)
    def bulk_word_group_create(self, request, **kwargs):
        context = {"memory_match": self.get_object(), **self.get_serializer_context()}
        serializer = actions.AQWordGroupSerializer(data=request.data, many=True, context=context)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        memory_match = self.get_serializer(self.get_object())
        return rest_response.Response(memory_match.data, status=rest_status.HTTP_201_CREATED)

    @extend_schema(request=actions.AQWordGroupUpdateSerializer(many=True))
    @decorators.action(methods=["PUT"], detail=True)
    def bulk_word_group_update(self, request, **kwargs):
        memory_match = self.get_object()
        context = {"memory_match": self.get_object(), **self.get_serializer_context()}
        querysets = memory_match.words_and_definitions.all()
        serializer = actions.AQWordGroupUpdateSerializer(
            querysets, data=request.data, many=True, partial=True, context=context
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        memory_match_serializer = self.get_serializer(memory_match)
        return rest_response.Response(memory_match_serializer.data, status=rest_status.HTTP_200_OK)


class QMemoryMatchAttemptViewsets(viewsets.ModelViewSet):
    queryset = models.QMemoryMatchAttempt.objects.all()
    serializer_class = serializers.QMemoryMatchAttemptSerializer
    lookup_url_kwarg = "quiz_id"
    lookup_field = "quiz"

    def get_queryset(self):
        user = self.request.user
        return super().get_queryset().filter(student=user) if user.is_student else super().get_queryset()


class QuickFireQuestionTemplateAttemptViewsets(viewsets.ModelViewSet):
    queryset = models.QuickFireQuestionTemplateAttempt.objects.all()
    serializer_class = serializers.QuickFireQuestionTemplateAttemptSerializer
    lookup_url_kwarg = "id"


class JigsawTemplateAttemptViewsets(viewsets.ModelViewSet):
    serializer_class = serializers.JigsawTemplateAttemptSerializer
    queryset = models.JigsawPuzzleAttemptTemplate.objects.all()
    lookup_url_kwarg = "id"
    lookup_field = "id"


class QuizCrosswordPuzzleAttemptTemplateViewsets(viewsets.ModelViewSet):
    serializer_class = serializers.QuizCrosswordPuzzleAttemptTemplateSerializer
    queryset = models.QuizCrosswordPuzzleAttemptTemplate.objects.all()
    lookup_url_kwarg = "id"
    lookup_field = "id"
