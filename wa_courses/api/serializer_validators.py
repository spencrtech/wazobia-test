from typing import TypedDict
from rest_framework import serializers
from wa_courses import models, constants as courses_constants

UPDATE_METHODS = ["PUT", "PATCH"]


class WordHintAttrsDict(TypedDict):
    puzzle: models.QuizCrosswordPuzzle
    direction: str
    word: str
    hint: str
    starting_cell: models.QuizCrosswordPuzzleCell
    length: int


class CrosswordCellValidationMixin:
    def validate(self, attrs):
        """
        1. Validate Position x and Y not exceeded
        2. Validate Crossword Cell Position Not taken
        3. Validate crosswords cells is not filled up.
        """
        validated_data = super().validate(attrs)
        position_x = attrs["position_x"]
        position_y = attrs["position_y"]
        puzzle = self.context["crossword"]
        checks = self.Meta.model.objects.filter(position_x=position_x, position_y=position_y, crossword=puzzle)
        if checks.exists():
            raise serializers.ValidationError("Crossword with that position already exist")
        if not position_x < puzzle.col_count:
            raise serializers.ValidationError(f"Cell Position X Exceeded {puzzle.col_count}")
        if not position_y < puzzle.row_count:
            raise serializers.ValidationError(f"Cell Position Y Exceeded {puzzle.row_count}")
        if getattr(attrs, "can_match_with", []):
            self.handle_can_match_with_validation(attrs)
        return validated_data

    def handle_can_match_with_validation(self, attrs):
        """
        When handling can_match_with, there are fews things we need to check.
        1. We must make sure can_match_with is not more than a step from the object.
        2. Make sure Each can_match_with Has Atleast One Of it Word Hints
        3. And also make sure each word_hint matches their direction.
        """
        req = self.context["request"]
        can_match_with = attrs.get("can_match_with", None)
        if req.method == "POST" and can_match_with:
            raise serializers.ValidationError("You should create the cell before making match")
        if req.method in UPDATE_METHODS:
            if can_match_with:
                ins = self.instance
                if not any((match is step) for step in ins.steps().items() for match in can_match_with):
                    raise serializers.ValidationError("Match step is invalid.")
        return attrs


class WordAndHintValidationMixin:
    def validate(self, attrs: WordHintAttrsDict):
        extend_validated = self.handle_cells_validation(attrs)
        validated_data = super().validate(extend_validated)
        return validated_data

    def handle_cells_validation(self, attrs: WordHintAttrsDict):
        """
        What we must validate
        1. Validate the length of words is equal to the total
        number character added in it cells.
        2. Validate Starting cell first character is equal to word first character
        3. Validate That All character in the word correspond with the cells
        4. Validate That That Positions Are Properly Aligned.
        5. Validate That Word With Same Puzzle, word and hint does not exists
        6. Validate That Cell position order when ordered according to direction matchs
        with expected direction.
        """
        from wa_courses.utils import generate_crossword_position
        from django.db.models import Q
        from django.db.models.functions import Lower

        puzzle = attrs.get("puzzle") or self.context.get("crossword") or self.context.get("puzzle")
        direction = attrs["direction"]
        word = attrs["word"]
        hint = attrs["hint"]
        request = self.context["request"]
        starting_cell = attrs["starting_cell"]
        crossword_position = list(
            iter(
                generate_crossword_position(
                    pos=(starting_cell.position_x, starting_cell.position_y),
                    length=attrs["length"],
                    direction=direction,
                    x_limit=puzzle.col_count,
                    y_limit=puzzle.row_count,
                )
            )
        )
        if not puzzle:
            raise serializers.ValidationError("Please pass in a puzzle.")
        if not word.lower().startswith(starting_cell.character.lower()):
            raise serializers.ValidationError("crossword starting_cell character must be the same with word")
        if len(crossword_position) != attrs["length"] or len(crossword_position) != len(word):
            raise serializers.ValidationError("Crossword Position Exceeded.")
        check = self.Meta.model.objects.filter(puzzle=puzzle).annotate(word_lower=Lower("word"), hint_lower=Lower("hint")).filter(
            Q(word_lower=word.lower(), hint_lower=hint.lower())
            | Q(word_lower=word.lower())
            | Q(hint_lower=hint.lower())
        )
        if check.exists() and request.method not in UPDATE_METHODS:
            raise serializers.ValidationError("Word or hint Already Exist For Puzzle.")
        cell_objects_from_pos = [
            (pos, puzzle.cells.filter(position_x=pos[0], position_y=pos[1]).first()) for pos in crossword_position
        ]
        cells = []
        for cell_pos in cell_objects_from_pos:
            cell_obj = cell_pos[-1]
            position = cell_pos[0]
            if not cell_obj:
                raise serializers.ValidationError(
                    (
                        f"No Position at {str(position)!r} with direction"
                        f" {direction!r} and length {str(attrs['length'])!r}."
                    )
                )
            cells.append(cell_obj)
        cells_characters = [cell[-1].character for cell in cell_objects_from_pos]
        cells_word = "".join(iter(cells_characters))
        if cells_word != word:
            raise serializers.ValidationError("Cells Specifications Does Not Match Up With word.")
        attrs["cells"] = cells
        return attrs


class QMemoryMatchValidationMixin:
    def validate_quiz(self, value: models.Quiz):
        if value.classification != courses_constants.MEMORY_MATCH:
            raise serializers.ValidationError("Quiz must be memory_match")
        return value


class QMemoryMatchAttemptValidationMixin:
    def validate_quiz(self, quiz):
        request = self.context["request"]
        registration = models.CourseRegistration.objects.filter(student=request.user, course=quiz.course)
        if not registration.exists():
            raise serializers.ValidationError("You have not registered for the course.")

        if request.method == "POST":
            attempted = self.Meta.model.objects.filter(student=request.user, quiz=quiz)
            if attempted.exists():
                self.handle_attempt_deletion(attempted.first())

        return quiz

    def handle_attempt_deletion(self, attempt):
        """
        Handle The Attempt Deletion Because Of The Mobile Developer Request
        """
        try:
            return attempt.delete()
        except Exception as e:
            print(str(e))

        return attempt


class QuizCrosswordPuzzleAttemptTemplateValidationMixin:
    pass