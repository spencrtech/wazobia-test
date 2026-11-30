from pathlib import Path
from django.db import transaction, models
from django.contrib.auth import get_user_model

import factory
from factory.django import DjangoModelFactory, ImageField
import string
from wa_courses.utils import generate_crossword_position
from wa_courses.models import (  # noqa
    Course,
    CourseExam,
    CourseExamQuestion,
    CourseExamQuestionOption,
    CourseExamQuestionAnswer,
    Quiz,
    QuizQuickFire,
    QuickFireQuestion,
    QuizJigsawPuzzle,
    JigsawPuzzleQuestion,
    JigsawImagePiece,
    JigsawPuzzleQuestionOption,
    CourseCategory,
    QuizCrosswordPuzzle,
    ModuleContent,
    Module,
    QuickFireOption,
    QWordGroup,
    QuizCrosswordPuzzleCell,
    QuizWordAndHint,
    QMemoryMatch,
)
from faker import Faker
import random  # noqa
from .constants import MEMORY_MATCH, DOWN, DIAGONAL_DOWN_RIGHT, ACROSS  # noqa

fake = Faker()

img_str = [
    "trees-9120346_wjkfqu.jpg",
    "autumn-7554430_h2ndoy.jpg",
    "leaves-6729056_lasl25.jpg",
]


User = get_user_model()


def faker_for_field(field):
    mapping = {
        models.CharField: "word",
        models.EmailField: "email",
        models.DateTimeField: "date_time",
        models.BooleanField: "boolean",
        models.IntegerField: "random_int",
        models.TextField: "sentence",
    }
    for django_field, faker_name in mapping.items():
        if isinstance(field, django_field):
            return Faker(faker_name)
    return None


class DynamicUserFactory(DjangoModelFactory):
    class Meta:
        model = User

    password = factory.PostGenerationMethodCall("set_password", "password123")

    def __init__(self):
        for field in User._meta.get_fields():
            if hasattr(field, "attname") and not getattr(self, field.attname):
                faker = faker_for_field(field)
                if faker:
                    setattr(self, field.attname, faker)

        super().__init__()


class CourseCategoryFactory(DjangoModelFactory):
    class Meta:
        model = CourseCategory

    name = factory.Faker("name")


class CourseExamFactory(DjangoModelFactory):
    """Factory to generate CourseExam data."""

    class Meta:
        model = CourseExam

    title = factory.Faker("sentence", nb_words=3)
    course = factory.Iterator(Course.objects.all())
    duration = factory.Faker("random_int", min=30, max=120)


class CourseExamQuestionFactory(DjangoModelFactory):
    """Factory to generate CourseExamQuestion data."""

    class Meta:
        model = CourseExamQuestion

    title = factory.Faker("sentence", nb_words=5)
    exam = factory.SubFactory(CourseExamFactory)
    has_multiple_answers = factory.Faker("boolean")


class CourseExamQuestionOptionFactory(DjangoModelFactory):
    """Factory to generate CourseExamQuestionOption data."""

    class Meta:
        model = CourseExamQuestionOption

    text = factory.Faker("sentence", nb_words=7)
    question = factory.SubFactory(CourseExamQuestionFactory)


class CourseExamQuestionAnswerFactory(DjangoModelFactory):
    """Factory to generate CourseExamQuestionAnswer data."""

    class Meta:
        model = CourseExamQuestionAnswer

    option = factory.SubFactory(CourseExamQuestionOptionFactory)
    question = factory.SubFactory(CourseExamQuestionFactory)


faker = Faker()


class ModuleContentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ModuleContent

    image_content = random.choice(img_str)
    order = factory.Sequence(lambda n: n + 1)
    video = factory.Faker("url")
    text = factory.Faker("paragraphs", nb=20)
    module = factory.SubFactory(
        "wa_courses.factories.ModuleFactory"
    )  # Reference to ModuleFactory


class ModuleFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Module

    title = factory.Faker("name")
    course = factory.SubFactory(
        "wa_courses.factories.CourseFactory"
    )  # Reference to CourseFactory

    # Generate multiple contents per module
    contents = factory.RelatedFactoryList(ModuleContentFactory, "module", size=10)


class CourseFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Course

    # id = factory.Sequence(lambda n: n)
    name = factory.Faker("name")
    description = factory.Faker("text")
    code = factory.Faker("ean", length=8)  # Generates a random code, adjust as needed
    course_type = "TEXT_BASED"
    image = ImageField(filename=Path(".") / random.choice(img_str))
    created_at = factory.Faker("date_time_this_decade")
    updated_at = factory.Faker("date_time_this_decade")
    category = factory.SubFactory(CourseCategoryFactory)
    author = factory.SubFactory(DynamicUserFactory)
    is_available = True

    # Generate multiple modules per course
    modules = factory.RelatedFactoryList(ModuleFactory, "course", size=15)


# Quiz Factory
class QuizFactory(DjangoModelFactory):
    class Meta:
        model = Quiz

    title = factory.Faker("sentence", nb_words=4)
    course = factory.SubFactory(CourseFactory)
    module = factory.LazyAttribute(lambda obj: ModuleFactory(course=obj.course))
    classification = "MEMORY_MATCH"  # Replace with actual classification if needed
    is_drafted = False

    @factory.post_generation
    def validate_module_course(obj, create, extracted, **kwargs):
        """Ensures that the module's course matches the quiz course"""
        if obj.course != obj.module.course:
            obj.module.course = obj.course
            obj.module.save()


class QuizQuickFireFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = QuizQuickFire

    image = factory.django.ImageField(color="blue")
    time_allowed = 30
    quiz = factory.SubFactory(QuizFactory)


class QuickFireQuestionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = QuickFireQuestion

    title = factory.Faker("sentence")
    quick_fire = factory.SubFactory(QuizQuickFireFactory)


class QuizJigsawTYPEFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Quiz

    title = factory.Faker("sentence", nb_words=4)
    course = factory.SubFactory(CourseFactory)
    module = factory.LazyAttribute(lambda obj: ModuleFactory(course=obj.course))
    classification = "JIGSAW_PUZZLE"
    is_drafted = False

    @factory.post_generation
    def validate_module_course(obj, create, extracted, **kwargs):
        """Ensures that the module's course matches the quiz course"""
        if obj.course != obj.module.course:
            obj.module.course = obj.course
            obj.module.save()


class QuizJigsawPuzzleFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = QuizJigsawPuzzle

    quiz = factory.SubFactory(QuizJigsawTYPEFactory)
    row_count = factory.Faker("random_int", min=2, max=10)
    col_count = factory.Faker("random_int", min=2, max=10)
    is_drafted = True


class JigsawImagePieceFactory(DjangoModelFactory):
    class Meta:
        model = JigsawImagePiece

    jigsaw_puzzle = factory.SubFactory(QuizJigsawPuzzleFactory)
    position_x = factory.Faker(
        "random_int", min=0, max=9
    )  # Assume a max grid size of 10x10
    position_y = factory.Faker("random_int", min=0, max=9)
    image = factory.django.ImageField(color="blue")  # Creates a test image


class JigsawPuzzleQuestionFactory(DjangoModelFactory):
    class Meta:
        model = JigsawPuzzleQuestion

    jigsaw_puzzle = factory.SubFactory(QuizJigsawPuzzleFactory)
    title = factory.Sequence(lambda n: f"Question {n}")


class JigsawQuestionOptionFactory(DjangoModelFactory):
    class Meta:
        model = JigsawPuzzleQuestionOption

    content = factory.Faker("sentence")
    question = factory.SubFactory(JigsawPuzzleQuestionFactory)
    is_answer = factory.Faker("boolean")


class QuizCrosswordPuzzleFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = QuizCrosswordPuzzle

    quiz = factory.SubFactory(QuizFactory)
    time_allowed = 60 * 30
    row_count = 9
    col_count = 9


class QuizCrosswordPuzzleCellFactory(DjangoModelFactory):
    """Factory for creating cells in a crossword puzzle."""

    class Meta:
        model = QuizCrosswordPuzzleCell

    character = factory.LazyAttribute(lambda _: random.choice(string.ascii_uppercase))
    crossword = factory.SubFactory(QuizCrosswordPuzzle)
    position_x = factory.LazyAttribute(
        lambda c: random.randint(0, c.crossword.col_count - 1)
    )
    position_y = factory.LazyAttribute(
        lambda c: random.randint(0, c.crossword.row_count - 1)
    )


class QuizCrosswordWordAndHintFactory(DjangoModelFactory):
    """Factory for creating words and hints in a crossword puzzle."""

    class Meta:
        model = QuizWordAndHint

    word = factory.Faker("word")
    hint = factory.Faker("sentence")
    puzzle = factory.SubFactory(QuizCrosswordPuzzleFactory)
    direction = factory.LazyAttribute(
        lambda _: random.choice([ACROSS, DOWN, DIAGONAL_DOWN_RIGHT])
    )
    length = factory.LazyAttribute(lambda obj: len(obj.word))

    @factory.post_generation
    def cells(self, created, extracted, **kwargs):
        """
        Generate and associate cells for the word.

        If `extracted` is passed, it will associate the provided cells.
        Otherwise, it generates positions and creates cells dynamically.
        """
        if not created:
            return
        if extracted:
            for cell in extracted:
                self.cells.add(cell)
        else:
            # Generate unique positions for the word.
            positions = generate_crossword_position(
                length=self.length,
                x_limit=self.puzzle.col_count,
                y_limit=self.puzzle.row_count,
                direction=self.direction,
            )
            start_position = next(positions)
            starting_cell_exist = QuizCrosswordPuzzleCell.objects.filter(
                character=self.word[0],
                crossword=self.puzzle,
                position_x=start_position[0],
                position_y=start_position[1],
            ).exists()
            with transaction.atomic():
                # Create the starting cell explicitly.
                if not starting_cell_exist:
                    starting_cell = QuizCrosswordPuzzleCellFactory.create(
                        character=self.word[0],
                        crossword=self.puzzle,
                        position_x=start_position[0],
                        position_y=start_position[1],
                    )
                    self.cells.add(starting_cell)

                # Create the remaining cells for the word.
                for char, pos in zip(self.word[1:], positions):
                    cell = QuizCrosswordPuzzleCellFactory.create(
                        character=char,
                        crossword=self.puzzle,
                        position_x=pos[0],
                        position_y=pos[1],
                    )
                    self.cells.add(cell)


# Factory for Quiz
class QuizFireFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Quiz

    title = factory.Faker("sentence", nb_words=5)
    classification = "QUICK_FIRE"
    module = factory.SubFactory(ModuleFactory)
    course = factory.SubFactory(CourseFactory)
    is_drafted = False
    # quick_fires = factory.RelatedFactory("wa_courses.factories.QuizQuickFireFactory", "quiz")

    @factory.post_generation
    def validate_course_and_module(obj, create, extracted, **kwargs):
        return
        print(obj.course.pk, obj.module.course.pk)
        if obj.course.pk != obj.module.course.pk:
            raise ValueError("Module does not belong to Course")


# Factory for QuizQuickFire
class QuizQuickFireFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = QuizQuickFire

    image = random.choice(img_str)
    time_allowed = factory.Faker(
        "random_int", min=10, max=120
    )  # Random time between 10s and 120s
    quiz = factory.SubFactory(QuizFireFactory)
    is_drafted = False


# Factory for QuickFireQuestion
class QuickFireQuestionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = QuickFireQuestion

    title = factory.Faker("sentence", nb_words=10)
    quick_fire = factory.SubFactory(QuizQuickFireFactory)


# Factory for QuickFireOption
class QuickFireOptionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = QuickFireOption

    value = factory.Faker("sentence", nb_words=5)
    quick_fire_question = factory.SubFactory(QuickFireQuestionFactory)
    is_answer = factory.Iterator([True, False])


class QWordGroupFactory(DjangoModelFactory):
    class Meta:
        model = QWordGroup

    word = factory.Faker("word")
    definition = factory.Faker("sentence")
    memory_match = factory.SubFactory("wa_courses.factories.QMemoryMatchFactory")


class QMemoryMatchFactory(DjangoModelFactory):
    class Meta:
        model = QMemoryMatch

    quiz = factory.SubFactory(QuizFactory)
    time_allowed = random.choice(range(60 * 30, 60 * 60))


# Generate quizzes and related data for each module
def generate_quizzes_for_modules():
    for module in Module.objects.filter(has_quiz=False):
        # try:
        quiz = QuizFireFactory.create(module=module, course=module.course)
        quick_fire = QuizQuickFireFactory.create(quiz=quiz)
        for _ in range(20):
            question = QuickFireQuestionFactory.create(quick_fire=quick_fire)
            QuickFireOptionFactory.create(quick_fire_question=question, is_answer=True)
            QuickFireOptionFactory.create(quick_fire_question=question, is_answer=False)


@transaction.atomic
def generate_quizzes_jig_puzzles_for_modules():
    puzzles = []
    for module in Module.objects.filter(has_quiz=False):
        quiz = QuizJigsawTYPEFactory(module=module, course=module.course)
        jigsaw_puzzle = QuizJigsawPuzzleFactory(row_count=3, col_count=3, quiz=quiz)

        for y in range(jigsaw_puzzle.row_count):
            for x in range(jigsaw_puzzle.col_count):
                JigsawImagePieceFactory(
                    jigsaw_puzzle=jigsaw_puzzle, position_x=x, position_y=y
                )
        for _ in range(jigsaw_puzzle.col_count * jigsaw_puzzle.row_count):
            question = JigsawPuzzleQuestionFactory(jigsaw_puzzle=jigsaw_puzzle)
            JigsawQuestionOptionFactory(is_answer=False, question=question)
            JigsawQuestionOptionFactory(is_answer=True, question=question)
        assert jigsaw_puzzle.is_puzzle_complete()
        jigsaw_puzzle.is_drafted = False
        puzzles.append(jigsaw_puzzle)
        transaction.savepoint()
    return puzzles


def generate_qmemory_match():
    memory_matchs = []
    for module in Module.objects.filter(has_quiz=False):
        quiz = QuizFactory.create(course=module.course, module=module)
        memory_match = QMemoryMatchFactory.create(quiz=quiz)
        QWordGroupFactory.create_batch(9, memory_match=memory_match)
        memory_matchs.append(memory_match)
    return memory_matchs


def generate_course_exam(course, multiple=False):
    exam = CourseExamFactory.create(course=course)
    questions = CourseExamQuestionFactory.create_batch(20, exam=exam)
    for question in questions:
        options = CourseExamQuestionOptionFactory.create_batch(4, question=question)
        CourseExamQuestionAnswerFactory.create(question=question, option=options[0])
    return exam


def generate_courses_exams():
    from django.db.models import Exists, OuterRef

    exams_models = CourseExam.objects.filter(course=OuterRef("id"))
    courses = Course.objects.filter(~Exists(exams_models)).all()
    exams = [generate_course_exam(course) for course in courses]
    return exams
