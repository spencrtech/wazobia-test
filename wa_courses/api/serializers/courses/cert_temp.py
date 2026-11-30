from django.apps import apps as django_apps
from rest_framework.serializers import ModelSerializer


CourseCertificateTemplate = django_apps.get_model(
    "wa_courses.CourseCertificateTemplate"
)


class CourseCertificateTemplateSerializer(ModelSerializer):
    class Meta:
        model = CourseCertificateTemplate
        fields = "__all__"


class UpdateCourseCertificateTemplateSerializer(ModelSerializer):
    class Meta:
        model = CourseCertificateTemplate
        fields = ["image"]
