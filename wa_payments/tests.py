from django.test import TestCase  # noqad

from wa_courses.tests.mixins import ModelMixins as CourseModelMixins

from . import models

# Create your tests here.


class ModelMixins(CourseModelMixins):
    def setUp(self):
        super().setUp()
        self.payment_pending = self.create_payment_pending(self.course, self.student)

    def create_payment_pending(self, course, student):
        return models.Payment.objects.create(course=course, student=student)

    def update_payment_pending(self, payment, **kwargs):
        return
