from django.core.management.base import BaseCommand
from wa_courses.factories import (
    QuizFactory,
    QuizQuickFireFactory,
    QuickFireQuestionFactory,
    QuizJigsawPuzzleFactory,
    QuizCrosswordPuzzleFactory,
)


class Command(BaseCommand):
    help = "Seed the database with dummy quiz data"

    def add_arguments(self, parser):
        parser.add_argument(
            "--quizzes",
            type=int,
            default=10,
            help="Number of quizzes to create",
        )
        parser.add_argument(
            "--memory-matches",
            type=int,
            default=5,
            help="Number of memory match quizzes to create",
        )
        parser.add_argument(
            "--quick-fires",
            type=int,
            default=5,
            help="Number of quick fire quizzes to create",
        )
        parser.add_argument(
            "--quick-fire-questions",
            type=int,
            default=10,
            help="Number of questions per quick fire quiz to create",
        )
        parser.add_argument(
            "--jigsaw-puzzles",
            type=int,
            default=5,
            help="Number of jigsaw puzzles to create",
        )
        parser.add_argument(
            "--crossword-puzzles",
            type=int,
            default=5,
            help="Number of crossword puzzles to create",
        )
        parser.add_argument("--only_memory_match", type=bool, default=True, help="Generates for only memory match")

    def handle(self, *args, **options):

        quizzes_count = options["quizzes"]
        memory_matches_count = options["memory_matches"]
        quick_fires_count = options["quick_fires"]
        quick_fire_questions_count = options["quick_fire_questions"]
        jigsaw_puzzles_count = options["jigsaw_puzzles"]
        crossword_puzzles_count = options["crossword_puzzles"]
        only_memory_match: bool = options["only_memory_match"]
        if only_memory_match:
            self.stdout.write(self.style.WARNING("Generating for only memory match"))
            self.stdout.write(self.style.SUCCESS("Seed generated for all modules"))
            return

        self.stdout.write(f"Creating {quizzes_count} quizzes...")
        for _ in range(quizzes_count):
            QuizFactory()

        self.stdout.write(f"Creating {memory_matches_count} memory match quizzes...")
        for _ in range(memory_matches_count):
            pass

        self.stdout.write(f"Creating {quick_fires_count} quick fire quizzes...")
        quick_fire_quizzes = [QuizQuickFireFactory() for _ in range(quick_fires_count)]

        self.stdout.write(f"Creating {quick_fire_questions_count} questions for each quick fire quiz...")
        for quick_fire in quick_fire_quizzes:
            for _ in range(quick_fire_questions_count):
                QuickFireQuestionFactory(quick_fire=quick_fire)

        self.stdout.write(f"Creating {jigsaw_puzzles_count} jigsaw puzzles...")
        for _ in range(jigsaw_puzzles_count):
            QuizJigsawPuzzleFactory()

        self.stdout.write(f"Creating {crossword_puzzles_count} crossword puzzles...")
        for _ in range(crossword_puzzles_count):
            QuizCrosswordPuzzleFactory()

        self.stdout.write(self.style.SUCCESS("Seeding complete!"))
