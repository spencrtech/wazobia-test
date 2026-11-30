from django.core.management import BaseCommand
from wa_courses.factories import generate_quizzes_for_modules, generate_quizzes_jig_puzzles_for_modules


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("--for-modules", type=bool, default=False)
        parser.add_argument("--quick-fire", type=bool, default=False)
        parser.add_argument("--jigsaw-puzzle", type=bool, default=False)

    def handle(self, *args, **options):
        for_modules = options["for_modules"]
        quick_fire = options["quick_fire"]
        jigsaw_puzzle = options["jigsaw_puzzle"]
        if for_modules:
            if quick_fire:
                self.stdout.write(self.style.SUCCESS("Generating quizzes quick fires for modules"))
                generate_quizzes_for_modules()
                return
            if jigsaw_puzzle:
                self.stdout.write(self.style.SUCCESS("Generating quizzes jigsaw puzzles for modules"))
                generate_quizzes_jig_puzzles_for_modules()
                return
