from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from wa_courses.constants import (
    MEMORY_MATCH,
    MODEL_QUIZ_CLASSIFICATIONS,
    MODEL_CROSSWORD_DIRECTIONS,
    ACROSS,
)
from wa_courses.generics import GenericModel
from wa_courses import managers

USER = get_user_model()


class Quiz(GenericModel):
    """Table That Stores The Quiz Available For A Course"""

    title = models.CharField(max_length=255)
    course = models.ForeignKey(
        "wa_courses.Course", on_delete=models.CASCADE, related_name="quizzes"
    )
    module = models.ForeignKey(
        "wa_courses.Module", on_delete=models.CASCADE, related_name="quizzes"
    )
    classification = models.CharField(
        choices=MODEL_QUIZ_CLASSIFICATIONS, default=MEMORY_MATCH, max_length=255
    )
    is_drafted = models.BooleanField(default=False)
    score_threshold = models.DecimalField(max_digits=5, decimal_places=2, default=50)
    objects = managers.QuizManager()

    class Meta(GenericModel.Meta):
        abstract = False
        verbose_name_plural = _("Quizzes")
        constraints = [
            models.UniqueConstraint(
                fields=["title", "course", "module"],
                name="unique_titled_course_and_modules",
            )
        ]
        indexes = [
            models.Index(fields=["title"]),
            models.Index(fields=["course"]),
            models.Index(fields=["module"]),
        ]

    def __str__(self) -> str:
        return f"{self.title}"

    def clean(self):
        if self.course != self.module.course:
            raise ValueError("Module Does Not Belong To Course")
        return super().clean()

    def save(self, *args, **kwargs):
        if self.course.pk != self.module.course.pk:
            raise ValueError("Module Does Not Belong To Course")
        return super().save(*args, **kwargs)


class QWordGroup(GenericModel):
    word = models.CharField(max_length=255)
    definition = models.TextField()
    memory_match = models.ForeignKey(
        "QMemoryMatch", on_delete=models.CASCADE, related_name="words_and_definitions"
    )

    class Meta:
        abstract = False


class QMemoryMatch(GenericModel):
    quiz = models.OneToOneField(
        Quiz, on_delete=models.CASCADE, related_name="memory_match"
    )
    time_allowed = models.PositiveIntegerField(default=3600, help_text="Time in secs")

    class Meta(GenericModel.Meta):
        abstract = False


class QMemoryMatchAttempt(GenericModel):
    memory_match = models.ForeignKey(
        QMemoryMatch, on_delete=models.CASCADE, related_name="attempts"
    )
    quiz = models.ForeignKey(
        Quiz, related_name="q_match_attempts", on_delete=models.CASCADE
    )
    student = models.ForeignKey(
        USER, related_name="q_match_attempts", on_delete=models.CASCADE
    )
    score = models.DecimalField(max_digits=5, decimal_places=2)
    time_taken = models.PositiveIntegerField(
        default=1, help_text="Time Taken In Seconds To Complete This Memory Match"
    )
    objects = managers.QMemoryMatchAttemptManager()

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["quiz", "student"], name="unique_q_match_attempt_per_student"
            )
        ]

    @classmethod
    def get_overview(cls, *q, **filters):
        return (
            cls.objects.filter(*q, **filters)
            .values("quiz", "student")
            .annotate(
                quiz_score=models.F("quiz__score_threshold"),
                exceed_quiz_score=models.lookups.GreaterThanOrEqual(
                    models.F("score"), models.F("quiz_score")
                ),
            )
        )


class QuizQuickFire(GenericModel):
    """The Table That Holds The Quick Fire Data"""

    image = models.ImageField(upload_to="quiz_quick_fire/")
    time_allowed = models.PositiveIntegerField(
        "Time Allowed", help_text="SPECIFIES TIME ALLOWED IN SECONDS", default=1
    )
    quiz = models.OneToOneField(
        Quiz, on_delete=models.CASCADE, related_name="quick_fires"
    )
    is_drafted = models.BooleanField(default=False)

    class Meta(GenericModel.Meta):
        abstract = False


class QuickFireQuestion(GenericModel):
    """Table That Holds Quick Fire Question For The Quick Fire"""

    title = models.TextField()
    quick_fire = models.ForeignKey(
        QuizQuickFire, on_delete=models.CASCADE, related_name="questions"
    )

    class Meta(GenericModel.Meta):
        abstract = False

    @property
    def answers(self):
        return self.options.filter(is_answer=True).first()


class QuickFireOption(GenericModel):
    value = models.TextField()
    quick_fire_question = models.ForeignKey(
        QuickFireQuestion, on_delete=models.CASCADE, related_name="options"
    )
    is_answer = models.BooleanField()

    class Meta(GenericModel.Meta):
        abstract = False


class QuickFireQuestionAttempt(GenericModel):
    quick_fire_question = models.ForeignKey(
        QuickFireQuestion, on_delete=models.CASCADE, related_name="attempts"
    )
    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE, related_name="quick_fire_attempts"
    )
    student = models.ForeignKey(
        USER, on_delete=models.CASCADE, related_name="quick_fire_attempts"
    )
    answers = models.ManyToManyField(
        QuickFireOption, related_name="attempts_by_student"
    )
    passed = models.BooleanField(default=False)

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["student", "quick_fire_question"], name="quickfire_and_student"
            )
        ]

    def save(self, *args, **kwargs):
        if self.quiz != self.quick_fire_question.quick_fire.quiz:
            raise ValueError("Quiz does not belong to question.")
        return super().save(*args, **kwargs)

    @classmethod
    def get_overview(cls, *q, **filters):
        """
        Get an aggregated overview of student performance on quiz.

        Aggregates:
        - Total attempts per student
        - Number of passed attempts
        - Number of failed attempts
        - Pass rate (percentage of passed attempts)
        """
        return (
            cls.objects.filter(*q, **filters)
            .values("quiz", "student")
            .annotate(
                total_attempts=models.Count("id", distinct=True),
                total_questions=models.Count(
                    "quick_fire_question__quick_fire__questions", distinct=True
                ),
                passed_attempts=models.Count(
                    "id", filter=models.Q(passed=True), distinct=True
                ),
                failed_attempts=models.Count(
                    "id", filter=models.Q(passed=False), distinct=True
                ),
                score=models.functions.Round(
                    (
                        models.Count("id", filter=models.Q(passed=True), distinct=True)
                        * 100.0
                    )
                    / models.Count("id", distinct=True)
                ),
                student_name=models.F("student__first_name"),
                student_last_name=models.F("student__last_name"),
                student_profile_photo=models.F("student__profile_photo"),
                pk=models.Count("id"),
                quiz_score=models.F("quiz__score_threshold"),
                exceed_quiz_score=models.lookups.GreaterThanOrEqual(
                    models.F("score"), models.F("quiz_score")
                ),
            )
            .order_by("quiz", "student")
        )


class QuickFireQuestionTemplateAttempt(GenericModel):
    """Unlike The Other Attempts This Stores A The Scores only"""

    quick_fires = models.ForeignKey(
        QuizQuickFire, on_delete=models.CASCADE, related_name="quick_fire_templates"
    )
    quiz = models.ForeignKey(
        Quiz, related_name="quick_fire_scores", on_delete=models.CASCADE
    )
    student = models.ForeignKey(
        USER, related_name="quick_fire_scores", on_delete=models.CASCADE
    )
    score = models.DecimalField(max_digits=5, decimal_places=2)
    time_taken = models.PositiveIntegerField(
        default=1, help_text="Time Taken In Seconds To Complete This Memory Match"
    )

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["quick_fires", "student"], name="unique_quick_fire_score"
            )
        ]

    @classmethod
    def group_student_by_quick_fire(cls, *q, **kwargs):
        return (
            cls.objects.filter(*q, **kwargs)
            .annotate(
                exceed_quiz_score=models.lookups.GreaterThanOrEqual(
                    models.F("score"), (models.F("quiz__score_threshold"))
                )
            )
            .all()
        )


class QuizJigsawPuzzle(GenericModel):
    quiz = models.OneToOneField(
        Quiz, on_delete=models.CASCADE, related_name="jigsaw_puzzle"
    )
    is_drafted = models.BooleanField(
        default=False, help_text="Marks this puzzle as a ready puzzle"
    )
    row_count = models.PositiveIntegerField(
        default=3, help_text="Total Number Of Piece Per Row."
    )
    col_count = models.PositiveIntegerField(
        default=4, help_text="Total Piece per column."
    )

    class Meta(GenericModel.Meta):
        abstract = False

    @property
    def number_of_pieces(self):
        return self.row_count * self.col_count

    def is_puzzle_complete(self):
        grid = self.get_image_pieces_view()
        for row in grid:
            if len(row) != self.col_count:
                return False
        return len(grid) == self.row_count

    def get_image_pieces_view(self):
        return [
            list(self.image_pieces.filter(position_y=row).order_by("position_x"))
            for row in range(self.row_count)
        ]


class JigsawImagePiece(GenericModel):
    image = models.ImageField(upload_to="jigsaw-images/")
    position_x = models.PositiveIntegerField(help_text="Column index of the piece")
    position_y = models.PositiveIntegerField(help_text="Row index of the piece")
    jigsaw_puzzle = models.ForeignKey(
        QuizJigsawPuzzle, on_delete=models.CASCADE, related_name="image_pieces"
    )

    @property
    def neighbors(self):
        import pprint

        neighbors = {
            "above": self.jigsaw_puzzle.image_pieces.filter(
                position_x=self.position_x, position_y=self.position_y - 1
            ).first(),
            "below": self.jigsaw_puzzle.image_pieces.filter(
                position_x=self.position_x, position_y=self.position_y + 1
            ).first(),
            "left": self.jigsaw_puzzle.image_pieces.filter(
                position_x=self.position_x - 1, position_y=self.position_y
            ).first(),
            "right": self.jigsaw_puzzle.image_pieces.filter(
                position_x=self.position_x + 1, position_y=self.position_y
            ).first(),
        }
        return pprint.pformat(neighbors)

    def __str__(self):
        return f"ImagePiece at ({self.position_x}, {self.position_y})"

    def clean(self):
        from django.core.exceptions import ValidationError

        puzzle = self.jigsaw_puzzle
        if not (0 <= self.position_x < puzzle.col_count):
            raise ValidationError(
                f"position_x {self.position_x} is out of bounds for this puzzle."
            )
        if not (0 <= self.position_y < puzzle.row_count):
            raise ValidationError(
                f"position_y {self.position_y} is out of bounds for this puzzle."
            )

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["jigsaw_puzzle", "position_x", "position_y"],
                name="unique_position_per_puzzle",
            )
        ]
        ordering = ["created_at"]


class JigsawPuzzleQuestion(GenericModel):
    jigsaw_puzzle = models.ForeignKey(
        QuizJigsawPuzzle, on_delete=models.CASCADE, related_name="questions"
    )
    title = models.TextField()

    class Meta(GenericModel.Meta):
        abstract = False

    @property
    def answers(self):
        return self.options.filter(is_answer=True)


class JigsawPuzzleQuestionOption(GenericModel):
    content = models.TextField()
    question = models.ForeignKey(
        JigsawPuzzleQuestion, on_delete=models.CASCADE, related_name="options"
    )
    is_answer = models.BooleanField(default=False)

    class Meta(GenericModel.Meta):
        abstract = False


class JigsawPuzzleQuestionAttempt(GenericModel):
    answers = models.ManyToManyField(
        JigsawPuzzleQuestionOption,
        related_name="student_attempts",
        help_text="The answer that was chosen by the student",
    )
    question = models.ForeignKey(
        JigsawPuzzleQuestion,
        null=False,
        on_delete=models.CASCADE,
        related_name="student_attempts",
        help_text="The question the student attempted",
    )
    image_piece = models.ForeignKey(
        JigsawImagePiece,
        null=True,
        on_delete=models.CASCADE,
        related_name="student_attempts",
        help_text="The image piece that was flipped by their mobile device",
    )
    time_taken = models.DecimalField(
        default=1,
        max_digits=10,
        decimal_places=2,
        help_text="Represent Time Taken In Secs To Answer a Particular Question",
    )
    student = models.ForeignKey(
        USER, on_delete=models.CASCADE, null=False, related_name="jigsaw_attempts"
    )
    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE, related_name="jigsaw_attempts", null=True
    )
    passed = models.BooleanField(default=False)

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["student", "image_piece"],
                name="unique_image_piece_flipped_by_student",
            ),
        ]

    @classmethod
    def group_student_by_quiz(cls, *q, **filters):
        return (
            cls.objects.filter(*q, **filters)
            .values("quiz", "student")
            .annotate(total_time_taken=models.Sum("time_taken"))
        )

    @property
    def position_flipped(self):
        return self.image_piece.x, self.image_piece.y

    def student_per_quiz(self):
        return


class JigsawPuzzleAttemptTemplate(GenericModel):
    time_taken = models.PositiveIntegerField()
    student = models.ForeignKey(
        USER, on_delete=models.CASCADE, related_name="jigsaw_attempt_templates"
    )
    score = models.DecimalField(max_digits=5, decimal_places=2)
    jigsaw = models.ForeignKey(
        QuizJigsawPuzzle, on_delete=models.CASCADE, related_name="attempt_templates"
    )
    course = models.ForeignKey(
        "wa_courses.Course",
        on_delete=models.CASCADE,
        related_name="jigsaw_attempt_templates",
    )
    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE, related_name="jigsaw_attempt_templates"
    )

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                name="unique_student_jigsaw_template", fields=["student", "jigsaw"]
            )
        ]
        ordering = ("-score", "time_taken")

    @classmethod
    def group_student_by_jigsaw(cls, *q, **kwargs):
        return (
            cls.objects.filter(*q, **kwargs)
            .annotate(
                exceed_quiz_score=models.lookups.GreaterThanOrEqual(
                    models.F("score"), (models.F("jigsaw__quiz__score_threshold"))
                )
            )
            .all()
        )


class QuizCrosswordPuzzle(GenericModel):
    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE, related_name="crossword_puzzles"
    )
    time_allowed = models.PositiveIntegerField(
        default=1, help_text="Represents time allowed in seconds"
    )
    row_count = models.PositiveIntegerField(
        default=19, help_text="Specifies total row for a puzzle cell can have."
    )
    col_count = models.PositiveIntegerField(
        default=19, help_text="Specifies total col a puzzle cell can have"
    )

    class Meta(GenericModel.Meta):
        abstract = False

    def __str__(self):
        return f"Crossword Puzzle (Quiz {self.quiz.pk}) for {self.quiz.course.name!r}"

    @property
    def available_cells_count(self):
        return (self.row_count * self.col_count) - self.cells.count()

    def available_positions(self):
        """Generator that yields cells position"""
        for row in range(self.row_count):
            for col in range(self.col_count):
                if not self.cells.filter(position_x=col, position_y=row).exists():
                    yield (row, col)

    def fill_up_positions(self):
        """fills up empty cells"""
        import string
        import random

        cells = []
        for y, x in self.available_positions():
            cells.append(
                QuizCrosswordPuzzleCell(
                    character=random.choice(string.ascii_uppercase),
                    position_y=y,
                    position_x=x,
                    crossword=self,
                )
            )
        return QuizCrosswordPuzzleCell.objects.bulk_create(cells)

    def pictorial_representation(self):
        from wa_courses.utils import generate_box_with_items

        characters = []
        items = []
        for col in range(self.col_count):
            for row in range(self.row_count):
                cell = self.cells.filter(position_x=col, position_y=row).first()
                if cell:
                    characters.append(cell.character.upper())
                else:
                    characters.append("*")
            items.append(characters)
            characters = []
        p = ""
        count = 0
        for item in items:
            if count == 0:
                p += generate_box_with_items(item) + "\n"
                count += 1
            else:
                p += generate_box_with_items(item, take_off_cap=True) + "\n"
        return p.strip("\n")


class QuizWordAndHint(GenericModel):
    word = models.CharField(
        max_length=255, help_text="Words that gives answer or meaning to a hint."
    )
    hint = models.TextField()
    puzzle = models.ForeignKey(
        QuizCrosswordPuzzle,
        on_delete=models.CASCADE,
        related_name="words_and_hints",
        help_text="hints related to a puzzle",
    )
    starting_cell = models.ForeignKey(
        "QuizCrosswordPuzzleCell",
        on_delete=models.SET_NULL,
        related_name="as_starting_cell",
        null=True,
        blank=True,
    )
    direction = models.CharField(
        max_length=50,
        choices=MODEL_CROSSWORD_DIRECTIONS,
        default=ACROSS,
        help_text="Direction to get word match on the puzzle",
    )
    length = models.PositiveIntegerField(validators=[MinValueValidator(2)])
    cells = models.ManyToManyField(
        "QuizCrosswordPuzzleCell",
        related_name="words_and_hints",
        blank=True,
        help_text="Cell word and hints is made of.",
    )

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                name="Unique_Puzzle_Word_Hint", fields=["word", "hint", "puzzle"]
            )
        ]


class QuizCrosswordPuzzleCell(GenericModel):
    character = models.CharField(max_length=1)
    crossword = models.ForeignKey(
        QuizCrosswordPuzzle, related_name="cells", on_delete=models.CASCADE
    )
    can_match_with = models.ManyToManyField("self")
    position_x = models.PositiveIntegerField(help_text="Cols Index")
    position_y = models.PositiveIntegerField(help_text="Rows Index")

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                name="unique_crossword_position",
                fields=["crossword", "position_x", "position_y"],
            )
        ]
        ordering = ["position_x", "position_y"]

    def __str__(self):
        from wa_courses.utils import generate_box_with_item

        return f"Box character \n{generate_box_with_item(self.character)}\n at pos {(self.position_x, self.position_y)}"

    def steps(self):
        return {
            "above": self.crossword.cells.filter(
                position_x=self.position_x, position_y=self.position_y - 1
            ).first(),
            "below": self.crossword.cells.filter(
                position_x=self.position_x, position_y=self.position_y + 1
            ).first(),
            "left": self.crossword.cells.filter(
                position_x=self.position_x - 1, position_y=self.position_y
            ).first(),
            "right": self.crossword.cells.filter(
                position_x=self.position_x + 1, position_y=self.position_y
            ).first(),
            "above_right": self.crossword.cells.filter(
                position_x=self.position_x + 1, position_y=self.position_y + 1
            ).first(),
            "below_right": self.crossword.cells.filter(
                position_x=self.position_x + 1, position_y=self.position_y - 1
            ).first(),
            "above_left": self.crossword.cells.filter(
                position_x=self.position_x + 1, position_y=self.position_y + 1
            ),
            "below_left": self.crossword.cells.filter(
                position_x=self.position_x - 1, position_y=self.position_y - 1
            ),
        }

    def clean(self):
        from django.core.exceptions import ValidationError

        """
        Validate that all cells in 'can_match_with' are valid neighbors.
        """
        super().clean()
        if not self.character.isalpha():
            raise ValidationError("Character must be an alphabetic letter.")
        # Pre-fetch all cells in the crossword and organize by position
        all_cells = {
            (cell.position_x, cell.position_y): cell
            for cell in self.crossword.cells.all()
        }

        # Get valid neighbors
        neighbors = {
            "above": all_cells.get((self.position_x, self.position_y - 1)),
            "below": all_cells.get((self.position_x, self.position_y + 1)),
            "left": all_cells.get((self.position_x - 1, self.position_y)),
            "right": all_cells.get((self.position_x + 1, self.position_y)),
            "above_right": all_cells.get((self.position_x + 1, self.position_y - 1)),
            "below_right": all_cells.get((self.position_x + 1, self.position_y + 1)),
            "above_left": all_cells.get((self.position_x - 1, self.position_y - 1)),
            "below_left": all_cells.get((self.position_x - 1, self.position_y + 1)),
        }

        # Validate can_match_with cells
        valid_neighbors = {cell for cell in neighbors.values() if cell is not None}
        invalid_cells = [
            cell for cell in self.can_match_with.all() if cell not in valid_neighbors
        ]
        if invalid_cells:
            raise ValidationError(
                f"Invalid matches: The following cells are not valid neighbors: {invalid_cells}"
            )


class QuizCrosswordPuzzleAttempt(GenericModel):
    crossword_puzzle = models.ForeignKey(
        QuizCrosswordPuzzle, on_delete=models.CASCADE, related_name="students_attempts"
    )
    word_hint = models.ForeignKey(
        QuizWordAndHint, on_delete=models.CASCADE, related_name="students_attempts"
    )
    passed = models.BooleanField(default=False)
    starting_cell = models.ForeignKey(
        QuizCrosswordPuzzleCell,
        on_delete=models.CASCADE,
        related_name="student_attempts",
    )
    student = models.ForeignKey(
        USER, on_delete=models.CASCADE, related_name="crossword_attempts"
    )
    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE, related_name="crossword_attempts"
    )
    length = models.PositiveIntegerField(help_text="Total word Length.")
    direction = models.CharField(
        max_length=50,
        choices=MODEL_CROSSWORD_DIRECTIONS,
        default=ACROSS,
        help_text="Direction to get word match on the puzzle",
    )
    time_taken = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Represent Time Taken In Secs To Answer a Particular Question",
    )
    opponent = models.ForeignKey(
        USER, on_delete=models.CASCADE, related_name="as_crossword_attempts_opponents"
    )

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                name="unique_word_hint_attempt", fields=["student", "word_hint"]
            ),  # A student Should Not Attempt Word Hint Twice
            models.UniqueConstraint(
                name="unique_word_direction_length_attempt",
                fields=["direction", "length", "student", "quiz"],
            ),  # A student Should Not Choose direction length in a quiz
            models.UniqueConstraint(
                name="unique_crossword_word_hint_opponent",
                fields=["word_hint", "student", "opponent"],
            ),
        ]

    def clean(self):
        if not self.opponent.is_student:
            raise ValidationError("Opponent is Not A student")
        return super().clean()

    def save(self, *args, **kwargs):
        if self.opponent == self.student:
            raise ValidationError("Opponent and student should not be the same user")
        return super().save(*args, **kwargs)


class QuizCrosswordPuzzleAttemptTemplate(GenericModel):
    time_taken = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Represent Time Taken In Secs To Answer a Particular Question",
    )
    student = models.ForeignKey(
        USER, on_delete=models.CASCADE, related_name="crossword_attempts_template"
    )
    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE, related_name="crossword_attempts_template"
    )
    crossword_puzzle = models.ForeignKey(
        QuizCrosswordPuzzle,
        on_delete=models.CASCADE,
        related_name="students_attempts_template",
    )
    opponent = models.ForeignKey(
        USER,
        on_delete=models.CASCADE,
        related_name="as_crossword_attempts_opponents_template",
        null=True,
    )
    score = models.DecimalField(max_digits=5, decimal_places=2)

    def __str__(self):
        return f"Student {self.student.first_name} Score {self.score:.2f}"

    class Meta(GenericModel.Meta):
        db_table = "quizcrosswordpuzzleattempttemplate"
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["student", "opponent", "crossword_puzzle"],
                name="unique_opponent_constraint",
            )
        ]

    @classmethod
    def group_student_by_crossword(cls, *q, **kwargs):
        return (
            cls.objects.filter(*q, **kwargs)
            .annotate(
                exceed_quiz_score=models.lookups.GreaterThanOrEqual(
                    models.F("score"), (models.F("quiz__score_threshold"))
                )
            )
            .all()
        )
