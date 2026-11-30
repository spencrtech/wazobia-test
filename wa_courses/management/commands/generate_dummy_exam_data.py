from django.core.management.base import BaseCommand
from wa_courses.models import Course, CourseExam, CourseExamQuestion  # noqa
from wa_courses.factories import (
    CourseExamFactory,
    CourseExamQuestionFactory,
    CourseExamQuestionOptionFactory,
    CourseExamQuestionAnswerFactory,
)
import random


class Command(BaseCommand):
    help = "Generate one exam with questions, options, and answers for each course"

    def handle(self, *args, **kwargs):
        courses = Course.objects.all()

        if not courses.exists():
            self.stdout.write(self.style.WARNING("No courses found in the database."))
            return

        for course in courses:
            # Check if an exam already exists for this course
            if CourseExam.objects.filter(course=course).exists():
                self.stdout.write(self.style.NOTICE(f"Exam already exists for course: {course.name}"))
                continue

            # Create one exam for the course
            exam = CourseExamFactory(course=course)
            self.stdout.write(self.style.SUCCESS(f"Created exam: {exam.title} for course: {course.name}"))

            # Generate 5 questions for the exam
            for _ in range(5):
                question = CourseExamQuestionFactory(exam=exam)

                # Generate 5 options for each question
                options = [CourseExamQuestionOptionFactory(question=question) for _ in range(5)]

                # Randomly select correct answers based on `has_multiple_answers`
                if question.has_multiple_answers:
                    # Select 1 to 3 random options as correct answers
                    correct_answers = random.sample(options, k=random.randint(1, 3))
                else:
                    # Select only one option as the correct answer
                    correct_answers = [random.choice(options)]

                # Create answers for the selected correct options
                for option in correct_answers:
                    CourseExamQuestionAnswerFactory(option=option, question=question)

            self.stdout.write(self.style.SUCCESS(f"Generated questions, options, and answers for exam: {exam.title}"))

        self.stdout.write(self.style.SUCCESS("All exams have been generated successfully!"))
