from django.db import models
from django.contrib.auth import get_user_model
from wa_gateway import utils as cloud_validators
from wa_courses.managers import ModuleManager
from wa_courses.generics import GenericModel

USER = get_user_model()


class Module(GenericModel):
    """Table That Stores Module Available For A Course"""

    title = models.CharField(max_length=255)
    course = models.ForeignKey(
        "wa_courses.Course", on_delete=models.CASCADE, related_name="modules"
    )
    objects = ModuleManager()

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["title", "course"],
                name="unique_module_course_and_title",
                violation_error_message="The module with that title and course is already stored.",
            )
        ]

    def __str__(self) -> str:
        return f"{self.title} of {self.course.name}"


class ModuleContent(GenericModel):
    """Stores the content of each module."""

    topic = models.CharField(max_length=150, null=True)
    image_content = models.ImageField(upload_to="modules_content/", null=True)
    module = models.ForeignKey(
        Module, on_delete=models.CASCADE, related_name="contents"
    )
    order = models.PositiveIntegerField(
        null=False,
        help_text="Specifies the order in which the module content should be displayed",
    )
    video = models.FileField(
        upload_to="modules_video_content/",
        null=True,
        validators=[cloud_validators.validate_video],
    )
    video_transcript = models.JSONField(null=True)

    text = models.TextField(null=True, blank=True)

    def __str__(self):
        return "%s In %s" % (self.topic, self.module.title)

    class Meta(GenericModel.Meta):
        abstract = False


class ModuleContentProgress(GenericModel):
    """Stores The Module Content Progress"""

    student = models.ForeignKey(
        USER, on_delete=models.CASCADE, related_name="module_content_progresses"
    )
    module_content = models.ForeignKey(
        ModuleContent, on_delete=models.CASCADE, related_name="progresses"
    )
    course = models.ForeignKey(
        "wa_courses.Course",
        on_delete=models.CASCADE,
        related_name="module_content_progresses",
        null=True,
    )
    course_registration = models.ForeignKey(
        "wa_courses.CourseRegistration",
        on_delete=models.CASCADE,
        related_name="course_module_content_progresses",
    )
    checked = models.BooleanField(default=False)
    course_progress = models.ForeignKey(
        "wa_courses.CourseProgress",
        on_delete=models.CASCADE,
        related_name="contents_progress",
        null=True,
    )

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["module_content", "student", "course_progress"],
                name="unique_student_module_content_course_progress",
            )
        ]

    @classmethod
    def get_overview(cls, *q, **filters):
        return (
            cls.objects.filter(*q, **filters)
            .values("course", "student")
            .annotate(
                total_completed_modules=models.Count(
                    "id", filter=models.Q(checked=True)
                ),
                total_uncompleted_modules=models.Count(
                    "id", filter=models.Q(checked=False)
                ),
                total_modules=models.Count("id"),
                student_json=models.Func(
                    models.Value("student_id"),
                    models.F("student__id"),
                    models.Value("first_name"),
                    models.F("student__first_name"),
                    models.Value("last_name"),
                    models.F("student__last_name"),
                    models.Value("course_name"),
                    models.F("course__name"),
                    models.Value("total_completed_modules"),
                    models.F("total_completed_modules"),
                    models.Value("total_uncompleted_modules"),
                    models.F("total_uncompleted_modules"),
                    models.Value("total_modules"),
                    models.F("total_modules"),
                    function="jsonb_build_object",
                    output_field=models.JSONField(),
                ),
            )
        )
