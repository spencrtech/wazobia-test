"""
Contains classes Serializers
Modify - Classes that begin with Modify mean that there are
        limited field of the real class they can modify.

"""

from rest_framework import (  # noqa
    generics as rest_generics,
    permissions as rest_permissions,
    parsers as rest_parsers,
    status as rest_status,
    response as rest_response,
)

from wa_courses.api import serializers, permissions, pagination  # noqa
from wa_courses import models, mixins  # noqa


class RetrieveStudentAssesment(rest_generics.RetrieveAPIView):
    serializer_class = serializers.StudentAssessmentSerializer
    permission_classes = (rest_permissions.IsAuthenticated,)

    lookup_field = "course"
    lookup_url_kwarg = "course_id"

    def get_queryset(self):
        student_id = self.kwargs["student_id"]
        course_id = self.kwargs["course_id"]
        return models.StudentAssessment.objects.filter(student=student_id, course=course_id)


class ListStudentAssesmentAPIView(rest_generics.ListAPIView):
    serializer_class = serializers.StudentAssessmentSerializer
    permission_classes = (rest_permissions.IsAuthenticated, permissions.IsAdminOrSuperUser)
    queryset = models.StudentAssessment.objects.all()
