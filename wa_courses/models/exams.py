from django.db import models
from django.contrib.auth import get_user_model
from wa_courses.generics import GenericModel
from wa_courses.constants import (  # noqa
    MODEL_COURSE_TYPES,
    VIDEO_TEXT_BASED,
    MODEL_COURSE_STATE_TYPE,
    NOT_MONITORED,
    MODEL_QUIZ_CLASSIFICATIONS,
    MEMORY_MATCH,
)

USER = get_user_model()


class CourseExam(GenericModel):
    """Table That Store Exams Available In The Application"""

    title = models.CharField(max_length=255, default="Exam 1")
    course = models.ForeignKey(
        "wa_courses.Course", on_delete=models.CASCADE, related_name="exams"
    )
    duration = models.PositiveIntegerField(help_text="Time duration", default=60)

    class Meta(GenericModel.Meta):
        abstract = False

    def __str__(self):
        return f"{self.title} for {self.course.name}"


class CourseExamQuestion(GenericModel):
    """Table That Stores Questions Related To A Particular Exam"""

    title = models.CharField(max_length=255)
    exam = models.ForeignKey(
        CourseExam, on_delete=models.CASCADE, related_name="questions", null=False
    )
    has_multiple_answers = models.BooleanField(default=False)

    class Meta(GenericModel.Meta):
        abstract = False

    def __str__(self):
        return self.title


class CourseExamQuestionOption(GenericModel):
    """Table That Stores Exam Question Options"""

    text = models.CharField(max_length=250)
    question = models.ForeignKey(
        CourseExamQuestion, on_delete=models.CASCADE, related_name="options"
    )

    class Meta(GenericModel.Meta):
        abstract = False

    def __str__(self) -> str:
        return f"Option: {self.text} for {self.question}"


class CourseExamQuestionAnswer(GenericModel):
    """Table That Store Exam Question Answers"""

    option = models.ForeignKey(
        CourseExamQuestionOption, on_delete=models.CASCADE, related_name="answers"
    )
    question = models.ForeignKey(
        CourseExamQuestion, on_delete=models.CASCADE, related_name="answers"
    )

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["option", "question"], name="unqiue_answer_to_question"
            )
        ]


class CourseExamQuestionAttempt(GenericModel):
    """Table That Store Exam Questions Attempt"""

    passed = models.BooleanField(default=False)
    question = models.ForeignKey(
        CourseExamQuestion, on_delete=models.CASCADE, related_name="attempts"
    )
    student = models.ForeignKey(
        USER, on_delete=models.CASCADE, related_name="exam_questions_attempted"
    )
    options = models.ManyToManyField(CourseExamQuestionOption, related_name="attempted")
    exam = models.ForeignKey(
        CourseExam,
        on_delete=models.CASCADE,
        related_name="questions_attempted_by_student",
    )

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["question", "student"],
                name="unique_exam_question_option_attempt",
            )
        ]

    @classmethod
    def get_overview(cls, *q, **filters):
        """
        Get an aggregated overview of student performance on exams.

        Aggregates:
        - Total attempts per student
        - Number of passed attempts
        - Number of failed attempts
        - Pass rate (percentage of passed attempts)
        """
        from wa_gateway.utils import get_db_name

        completed_on = cls.objects.filter(
            exam=models.F("exam"), student=models.F("student")
        ).values("updated_at")[:1]
        return (
            cls.objects.filter(*q, **filters)
            .values("exam", "student")
            .annotate(
                total_attempts=models.Count("id", distinct=True),
                total_questions=models.Count("exam__questions", distinct=True),
                passed_attempts=models.Count(
                    "id", filter=models.Q(passed=True), distinct=True
                ),
                failed_attempts=models.Count(
                    "id", filter=models.Q(passed=False), distinct=True
                ),
                score=models.functions.Round(
                    (
                        models.Count("id", filter=models.Q(passed=True), distinct=True)
                        * 100.0
                    )
                    / models.Count("id", distinct=True)
                ),
                completed_on=models.Subquery(completed_on),
                student_json=models.Func(
                    models.Value("student_id"),
                    models.F("student__id"),
                    models.Value("first_name"),
                    models.F("student__first_name"),
                    models.Value("last_name"),
                    models.F("student__last_name"),
                    models.Value("student_score"),
                    models.F("score"),
                    function="jsonb_build_object"
                    if "postgres" in get_db_name()
                    else "json_object",
                    output_field=models.JSONField(),
                ),
            )
            .order_by("exam", "student")
        )

    @classmethod
    def get_assessment_overview(cls, *q, **filters):
        return cls.get_overview(*q, **filters).annotate(
            passed_lookup=models.lookups.GreaterThan(
                models.F("score"), models.F("exam__course__exam_can_attempt_threshold")
            )
        )

    @classmethod
    def get_assessment_aggregate(cls, *q, **filters):
        return cls.get_assessment_overview(*q, **filters).aggregate(
            total_passed=models.Count(
                "exam", filter=models.Q(passed_lookup=True), distinct=True
            ),
            total_failed=models.Count(
                "exam", filter=models.Q(passed_lookup=False), distinct=True
            ),
        )


class StudentAssessment(GenericModel):
    course = models.ForeignKey(
        "wa_courses.Course", on_delete=models.CASCADE, related_name="assessments"
    )
    student = models.ForeignKey(
        USER, on_delete=models.CASCADE, related_name="assesments"
    )
    score = models.DecimalField(max_digits=10, decimal_places=2)
    registration = models.OneToOneField(
        "wa_courses.CourseRegistration",
        on_delete=models.CASCADE,
        related_name="assessments",
    )
    remark = models.TextField()

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["course", "student"], name="unique_student_course_assement"
            )
        ]
