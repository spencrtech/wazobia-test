from rest_framework import viewsets, parsers
from ..permissions import IsAdminOrSuperUser
from ..serializers import CourseCertificateTemplateSerializer
from ...models import CourseCertificateTemplate


class CourseCertificateTemplateViewSet(viewsets.ModelViewSet):
    serializer_class = CourseCertificateTemplateSerializer
    queryset = CourseCertificateTemplate.objects.all()
    permission_classes = [IsAdminOrSuperUser]
    parser_classes = [
        parsers.MultiPartParser,
        parsers.JSONParser,
        parsers.FileUploadParser,
        parsers.FormParser,
    ]
