from rest_framework import routers
from . import (
    QuizCrosswordPuzzleViewsets,
    WordAndHintViewsets,
    CrosswordCellsViewsets,
    QuizCrosswordPuzzleAttemptsViewsets,
    QMemoryMatchAttemptViewsets,
    QMemoryMatchViewsets,
    QuickFireQuestionTemplateAttemptViewsets,
    JigsawTemplateAttemptViewsets,
    QuizCrosswordPuzzleAttemptTemplateViewsets,
    CourseCertificateTemplateViewSet,
)

router = routers.DefaultRouter()

router.register(r"crossword-puzzle", QuizCrosswordPuzzleViewsets, "crossword")
router.register(r"crossword-word-and-hint", WordAndHintViewsets)
router.register(r"crossword-cell", CrosswordCellsViewsets)
router.register(r"crossword-puzzle-attempts", QuizCrosswordPuzzleAttemptsViewsets)
router.register(r"qmemory-match", QMemoryMatchViewsets)
router.register(
    r"qmemory-match-attempts", QMemoryMatchAttemptViewsets, "qmemorymatchattempts"
)
router.register(
    r"quick-fire-template-attempt", QuickFireQuestionTemplateAttemptViewsets
)
router.register(r"jigsaw-template-attempt", JigsawTemplateAttemptViewsets)
router.register(
    r"crossword-puzzle-template-attempts", QuizCrosswordPuzzleAttemptTemplateViewsets
)
router.register(r"cert-template", CourseCertificateTemplateViewSet)

urlpatterns = []

urlpatterns += router.urls
