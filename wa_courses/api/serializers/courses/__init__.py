from .category import CourseCategorySerializer
from .comments import CourseCommentSerializer
from .course import (
    MinifiedCourseSerializer,
    ReadOnlyCourseCommentSerializer,
    CourseSerializer,
    RegistrationCourseSerializer,
    AtomicCourseCreateSerializer,
)
from .modules import CourseModuleContentSerializer, CourseModuleSerializer
from .progress import (
    CourseModuleContentProgressSerializer,
    ModifyCourseModuleContentProgressSerializer,
    CourseProgressSerializer,
    ModifyCourseProgressSerializer,
)
from .ratings import CourseRatingSerializer, ModifyCourseRatingSerializer
from .registration import (
    ExplicitCourseRegistrationSerializer,
    CourseRegistrationSerializer,
)
from .cert_temp import (
    CourseCertificateTemplateSerializer,
    UpdateCourseCertificateTemplateSerializer,
)

__all__ = [
    # CATEGORY
    "CourseCategorySerializer",
    # COMMENTS
    "CourseCommentSerializer",
    # COURSE
    "MinifiedCourseSerializer",
    "ReadOnlyCourseCommentSerializer",
    "CourseSerializer",
    "RegistrationCourseSerializer",
    "AtomicCourseCreateSerializer",
    # MODULES
    "CourseModuleContentSerializer",
    "CourseModuleSerializer",
    # PROGRESS
    "CourseModuleContentProgressSerializer",
    "ModifyCourseModuleContentProgressSerializer",
    "CourseProgressSerializer",
    "ModifyCourseProgressSerializer",
    # RATINGS
    "CourseRatingSerializer",
    "ModifyCourseRatingSerializer",
    # REGISTRATION
    "ExplicitCourseRegistrationSerializer",
    "CourseRegistrationSerializer",
    # Template
    "CourseCertificateTemplateSerializer",
    "UpdateCourseCertificateTemplateSerializer",
]
