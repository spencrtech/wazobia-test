from rest_framework import serializers
from wa_courses import models as courses_models
from .memory_match import QMemoryMatchSerializer
from .quick_fires import QuizQuickFireSerializer
from .jigsaw_puzzle import QuizJigsawPuzzleSerializer
from .crossword_puzzle import QuizCrosswordPuzzleSerializer


class QuizSerializer(serializers.ModelSerializer):
    jigsaw_puzzle = QuizJigsawPuzzleSerializer(read_only=True)
    memory_match = QMemoryMatchSerializer(read_only=True)
    quick_fires = QuizQuickFireSerializer(read_only=True)
    has_attempts = serializers.BooleanField(read_only=True)
    crossword_puzzles = QuizCrosswordPuzzleSerializer(many=True, read_only=True)

    class Meta:
        model = courses_models.Quiz
        fields = "__all__"


class ReadOnlyQuizSerializer(QuizSerializer):
    memory_match = QMemoryMatchSerializer(read_only=True)
    has_attempts = serializers.BooleanField(read_only=True)

    class Meta(QuizSerializer.Meta):
        pass
