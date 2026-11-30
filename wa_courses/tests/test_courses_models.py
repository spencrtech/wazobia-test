import os
from io import StringIO
from django.test import TestCase
from django.conf import settings
from django.contrib.auth import get_user_model

from dotenv import load_dotenv

from .. import models
from .mixins import ModelMixins
from ..constants import VIDEO_TEXT_BASED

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


class TestWACoursesModels(ModelMixins, TestCase):

    def test_course_model(self) -> None:
        self.assertIsInstance(self.course, models.Course)
        self.assertEqual(self.course.name, "Biology")
        self.assertEqual(self.course.description, "Anatomy of living organism")
        self.assertEqual(self.course.code, "BIO1034")
        self.assertNotEqual(self.course.code, "")
        self.assertEqual(self.course.course_type, VIDEO_TEXT_BASED)

    def test_course_modules(self) -> None:
        self.assertEqual(self.module.title, "MODULE 001")
        self.assertEqual(self.module.course, self.course)
        self.assertIsInstance(self.module.course, models.Course)
        self.assertIsInstance(self.module, models.Module)

    def test_course_comment(self) -> None:
        self.assertIsInstance(self.course_comment, models.CourseComment)
        self.assertEqual(self.course_comment.comment, f"Comment for course {self.course.name} By {self.user.username}")
        self.assertIsInstance(self.course_comment.course, models.Course)
        self.assertIsInstance(self.course_comment.user, User)

        assert models.CourseComment.objects.count() == 1, "Course Comments Length Must Be One"

    def test_user_creation(self) -> None:
        self.assertIsInstance(self.user, User)
        self.assertNotEqual(self.user.password, LOGIN_PASSWORD)
        self.assertEqual(self.user.email, LOGIN_EMAIL)

    def test_quiz_model(self) -> None:
        self.assertIsInstance(self.quiz, models.Quiz)
        self.assertEqual(self.quiz.title, "Test Quiz")
        self.assertIsInstance(self.quiz.course, models.Course)
        self.assertIs(self.quiz.course, self.course)
        self.assertIs(self.quiz.module, self.module)
