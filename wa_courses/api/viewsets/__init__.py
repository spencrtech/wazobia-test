from .quiz import (
    QuizCrosswordPuzzleViewsets,
    CrosswordCellsViewsets,
    WordAndHintViewsets,
    QuizCrosswordPuzzleAttemptsViewsets,
    QMemoryMatchAttemptViewsets,
    QMemoryMatchViewsets,
    QuickFireQuestionTemplateAttemptViewsets,
    JigsawTemplateAttemptViewsets,
    QuizCrosswordPuzzleAttemptTemplateViewsets,
)
from .courses import CourseCertificateTemplateViewSet

__all__ = [
    "QuizCrosswordPuzzleViewsets",
    "CrosswordCellsViewsets",
    "WordAndHintViewsets",
    "QuizCrosswordPuzzleAttemptsViewsets",
    "QMemoryMatchAttemptViewsets",
    "QMemoryMatchViewsets",
    "QuickFireQuestionTemplateAttemptViewsets",
    "JigsawTemplateAttemptViewsets",
    "QuizCrosswordPuzzleAttemptTemplateViewsets",
    # COURSES
    "CourseCertificateTemplateViewSet",
]
