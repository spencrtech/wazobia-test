import os
import random
from io import StringIO
from django.conf import settings
from django.contrib.auth import get_user_model
from dotenv import load_dotenv

from .. import models
from wa_payments import models as payments_models, constants
from wa_courses import constants as courses_constants, factories

# Create your tests here.
if ".env" in os.listdir(settings.BASE_DIR):
    with open(f"{settings.BASE_DIR}/.env", "r+") as env:
        load_dotenv(stream=StringIO(env.read()))

LOGIN_PASSWORD = os.getenv("LOGIN_PASSWORD", "password")
LOGIN_USERNAME = os.getenv("LOGIN_USERNAME", "username")
LOGIN_EMAIL = os.getenv("LOGIN_EMAIL", "test@yopmail.com")
LOGIN_SUPER_NAME = os.getenv("LOGIN_SUPER_NAME", "admin")
LOGIN_SUPER_EMAIL = os.getenv("LOGIN_SUPER_EMAIL", "testadmin@yopmail.com")
User = get_user_model()

random.seed(42)


class ModelMixins:
    def setUp(self):
        self.user = self.create_user()
        self.super_user = self.create_super_user()
        self.course_category = self.create_course_catgory()
        self.course = self.create_course_models(category=self.course_category)
        self.course_comment = self.create_course_comment(self.user, self.course)
        self.course_progress = self.create_course_progress(student=self.user, course=self.course)
        self.module = self.create_course_modules(self.course)
        self.exam = factories.generate_course_exam(self.course)
        self.quiz = self.create_quiz(self.course, self.module, courses_constants.MEMORY_MATCH)
        self.default_payment = self.create_default_payment(self.user, self.course)

    @staticmethod
    def create_course_models(**kwargs) -> models.Course:
        return models.Course.objects.create(
            name="Biology", description="Anatomy of living organism", code="BIO1034", **kwargs
        )

    @staticmethod
    def create_course_modules(course) -> models.Module:
        return models.Module.objects.create(title="MODULE 001", course=course)

    @staticmethod
    def create_course_comment(user, course):
        return models.CourseComment.objects.create(
            comment=f"Comment for course {course.name} By {user.username}", course=course, user=user
        )

    @staticmethod
    def create_user(**kwargs):
        return User.objects.create_user(email=LOGIN_EMAIL, password=LOGIN_PASSWORD, **kwargs)

    @staticmethod
    def create_super_user(**kwargs):
        return User.objects.create_superuser(email=LOGIN_SUPER_EMAIL, password=LOGIN_PASSWORD, **kwargs)

    @staticmethod
    def create_quiz(course, module, classification):
        from wa_courses.factories import QMemoryMatchFactory, QWordGroupFactory

        quiz = models.Quiz.objects.create(
            title="Test Quiz", course=course, module=module, classification=classification
        )
        memory_match = QMemoryMatchFactory.create(quiz=quiz)
        QWordGroupFactory.create_batch(9, memory_match=memory_match)
        return quiz

    @staticmethod
    def create_default_payment(user, course) -> payments_models.Payment:
        return payments_models.Payment.objects.create(
            student=user, status=constants.SUCCESS, course=course, amount=course.price
        )

    @staticmethod
    def create_course_registration(payment, course, **kwargs) -> models.CourseRegistration:
        reg = models.CourseRegistration.objects.create(payment, course, **kwargs)
        return reg

    @staticmethod
    def create_course_catgory(**kwargs):
        return factories.CourseCategoryFactory.create(**kwargs)

    @staticmethod
    def create_course_progress(**kwargs):
        return models.CourseProgress.objects.get_or_create(**kwargs)

    @staticmethod
    def generate_exam_attempt_attempt_data(exam):
        return [
            {"exam": exam.pk, "question": question.pk, "options": [ans.option.pk for ans in question.answers.all()]}
            for question in exam.questions.all()
        ]

    @staticmethod
    def generate_quiz_match_attempted_data(quiz, student):
        return {
            "score": 80,
            "student": student.pk,
            "quiz": quiz.pk,
            "time_taken": 600,
            "memory_match": quiz.memory_match.pk,
        }

    @staticmethod
    def get_student_attempted_exam_attempted_data(student, exam):

        return [
            {
                "id": attempt.pk,
                "question": attempt.question.pk,
                "exam": attempt.exam.pk,
                "options": [random.choice(attempt.question.options.all()).pk],
            }
            for attempt in student.exam_questions_attempted.filter(exam=exam)
        ]
