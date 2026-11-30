import decimal
from datetime import datetime
import calendar
from django.db import models
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.validators import MaxValueValidator, MinValueValidator
from django.utils.translation import gettext_lazy as _
from dateutil.relativedelta import relativedelta

from wa_gateway import utils as cloud_validators

from wa_courses.generics import GenericModel
from wa_courses.constants import (  # noqa
    MODEL_COURSE_TYPES,
    VIDEO_TEXT_BASED,
    MODEL_COURSE_STATE_TYPE,
    NOT_MONITORED,
    MODEL_QUIZ_CLASSIFICATIONS,
    MEMORY_MATCH,
)
from wa_courses.managers import (
    CourseManager,
    CourseCommentManager,
    CourseProgressManager,
)

USER = get_user_model()


class CourseCategory(GenericModel):
    name = models.CharField(max_length=120, unique=True)
    image_preview = models.ImageField(null=True, blank=True)

    class Meta(GenericModel.Meta):
        abstract = False
        verbose_name_plural = _("Course Categories")


class Course(GenericModel):
    """The Tables That Stores The Course"""

    COURSE_TYPE = MODEL_COURSE_TYPES
    COURSE_STATE_TYPE = MODEL_COURSE_STATE_TYPE
    name = models.CharField(max_length=250)
    description = models.TextField()
    code = models.CharField(max_length=15)
    course_type = models.CharField(
        max_length=20, choices=COURSE_TYPE, default=VIDEO_TEXT_BASED
    )
    course_state_type = models.CharField(
        max_length=100, choices=COURSE_STATE_TYPE, default=NOT_MONITORED
    )
    is_free = models.BooleanField(default=False)
    is_available = models.BooleanField(default=True)
    image = models.ImageField(upload_to="courses_image/", null=True, blank=True)
    video_preview = models.FileField(
        upload_to="course_video_preview/",
        null=True,
        validators=[cloud_validators.validate_video],
    )
    duration = models.PositiveBigIntegerField(
        default=320, help_text="Time Duration In Minute"
    )
    price = models.DecimalField(
        max_digits=10, decimal_places=2, default=decimal.Decimal("20000.00")
    )
    exam_can_attempt_threshold = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=decimal.Decimal("70.00"),
        help_text="Specifies The Rate Of Course Progress in % Before The Student Can Attempt The Exam ",
    )
    max_exam_retries = models.PositiveIntegerField(
        default=3,
        help_text="Specifies the amount of times a student can attempt an exam",
    )
    is_drafted = models.BooleanField(
        default=False, help_text="Help Keep Course As a Draft"
    )
    category = models.ForeignKey(
        CourseCategory, on_delete=models.SET_NULL, related_name="courses", null=True
    )
    author = models.ForeignKey(
        USER,
        on_delete=models.CASCADE,
        related_name="courses_created",
        blank=True,
        null=True,
    )
    free_list = models.ManyToManyField(
        USER,
        # null=True,
        blank=True,
        related_name="free_courses_attachment",
        help_text="This contains the list of students who aren't expected to pay.",
    )
    push_notification_sent = models.BooleanField(default=False)
    use_custom_certificate = models.BooleanField(default=False)
    objects = CourseManager()

    def __str__(self) -> str:
        return str(self.name)

    class Meta(GenericModel.Meta):
        abstract = False
        indexes = [models.Index(fields=["name"]), models.Index(fields=["description"])]

    @classmethod
    def get_overview(cls, **filters):
        return (
            cls.objects.filter(**filters)
            .annotate(
                total_comments=models.functions.Coalesce(models.Count("comments"), 0),
                total_student_assigned=models.functions.Coalesce(
                    models.Count("student_registrations", distinct=True), 0
                ),
            )
            .aggregate(
                total_courses=models.functions.Coalesce(models.Count("id"), 0),
                total_reviews=models.Sum("total_comments"),
                total_available_course=models.functions.Coalesce(
                    models.Count("id", models.Q(is_available=True)), 0
                ),
                total_unavailable_course=models.functions.Coalesce(
                    models.Count("id", models.Q(is_available=False)), 0
                ),
                total_student_per_courses=models.Sum("total_student_assigned"),
            )
        )

    def overview_stats(self):
        from .exams import CourseExamQuestionAttempt
        from .modules import ModuleContentProgress

        # Top 5 Performing Learners
        # Total Students
        agg = self.__class__.get_overview(pk=self.pk)
        agg.setdefault("assesment_overviews", [])
        agg.setdefault("engagement_overviews", [])
        # agg["students"] = self.__class__.get_total_student_per_courses(pk=self.pk)
        if self.has_student_registrations() and self.exams.all().exists():
            students = USER.objects.filter(
                is_student=True,
                course_registrations__in=self.student_registrations.all(),
            )
            exam_overview = [
                overview.get("student_json")
                for overview in CourseExamQuestionAttempt.get_overview(
                    student__in=students, exam=self.exams.all().first()
                ).order_by(models.F("score").desc())[:5]
            ]
            progress_overview = [
                overview.get("student_json")
                for overview in ModuleContentProgress.get_overview(student__in=students)
            ]
            agg["assesment_overviews"] = exam_overview
            agg["engagement_overviews"] = progress_overview
        return agg

    @classmethod
    def get_total_student_per_courses(cls, **filters):
        """
        Returns course name and the total number of student
        """
        course_students = {}
        for course in cls.objects.filter(**filters):
            course_students[course.name] = course.student_registrations.count()
        return course_students

    def has_student_registrations(self):
        if not hasattr(self, "student_registrations"):
            return False
        return self.student_registrations.all().exists()

    @property
    def total_enrolled_students(self):
        return CourseRegistration.objects.filter(course=self).count()


class CourseComment(GenericModel):
    """All comment related to the course"""

    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="comments"
    )
    comment = models.TextField()
    user = models.ForeignKey(
        USER, on_delete=models.CASCADE, related_name="course_comments", null=False
    )
    objects = CourseCommentManager()

    class Meta(GenericModel.Meta):
        abstract = False
        verbose_name = _("Course Comment")
        verbose_name_plural = _("Course Comments")
        constraints = [
            models.UniqueConstraint(
                fields=["comment", "user", "course"],
                name="unique_user_comment_on_course",
            )
        ]

    def __str__(self) -> str:
        return f"{self.user.first_name} Commented on {self.course.name}"


class CourseRating(GenericModel):
    """The Course Rating"""

    user = models.ForeignKey(
        USER, on_delete=models.CASCADE, related_name="course_ratings"
    )
    rating = models.FloatField(
        validators=[MaxValueValidator(float(5), MinValueValidator(float(0)))]
    )
    review = models.TextField(null=True, blank=True)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="ratings")

    class Meta(GenericModel.Meta):
        abstract = False
        verbose_name = _("Course Rating")
        verbose_name_plural = _("Course Ratings")
        constraints = [
            models.UniqueConstraint(
                fields=["user", "course"], name="unique_user_rating_course"
            )
        ]

    def __str__(self) -> str:
        return f"{self.user.first_name} Rated {self.course.name} {self.rating}"


class CourseRegistration(GenericModel):
    """The Student Course Registration Table"""

    student = models.ForeignKey(
        USER, on_delete=models.CASCADE, related_name="course_registrations"
    )
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="student_registrations"
    )
    payment = models.OneToOneField(
        "wa_payments.Payment",
        on_delete=models.CASCADE,
        related_name="course_registration",
        null=True,
    )

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["student", "course"],
                name="unique_students_course_registrations",
            )
        ]

    def __str__(self):
        return "%s -> %s" % (self.student.email, self.course.name)

    def clean(self):
        from wa_payments import constants
        from django.core.exceptions import ValidationError

        if self.payment.status != constants.SUCCESS:
            raise ValidationError("Payment Was Not Successful")
        if self.payment.student != self.student:
            raise ValidationError("Payment Student Not Equal To Student.")
        if self.course != self.payment.course:
            raise ValidationError("Payment Course Not Equal")
        return super().clean()

    @classmethod
    def get_overview(cls, **filters):
        db_name = cloud_validators.get_db_name()
        this_month = timezone.now().date().replace(day=1)
        last_month = this_month + relativedelta(months=-1)
        this_year = timezone.now().date().replace(month=1, day=1)
        last_year = this_year - relativedelta(years=-1)
        Coalesce = models.functions.Coalesce
        OuterRef = models.OuterRef
        Q = models.Q
        Count = models.Count
        When = models.When
        GreaterThan = models.lookups.GreaterThan
        Value = models.Value
        TruncMonth = models.functions.TruncMonth
        TruncYear = models.functions.TruncYear
        LessThanOrEqualTo = models.lookups.LessThanOrEqual
        Exact = models.lookups.Exact
        reg = cls.objects.filter(**filters)
        learners = USER.objects.filter(
            models.Exists(cls.objects.filter(student=OuterRef("id")))
        )
        agg = reg.annotate(
            total_reg_last_month=Coalesce(
                Count(
                    "id",
                    filter=Q(created_at__date__lte=last_month),
                ),
                0,
            ),
            g_year=TruncYear("created_at"),
            g_month=TruncMonth("created_at"),
        ).aggregate(
            total_registrations=Coalesce(Count("id"), 0),
            sum_of_reg_w_completed_quiz_and_exam=Coalesce(
                Count(
                    "id",
                    Q(
                        course_progress__quiz_completed=True,
                        course_progress__exam_completed=True,
                    ),
                ),
                0,
            ),
            sum_of_reg_w_completed_quiz=Coalesce(
                Count("id", Q(course_progress__quiz_completed=True)),
                0,
            ),
            sum_of_reg_w_completed_exam=Coalesce(
                Count("id", Q(course_progress__exam_completed=True)),
                0,
            ),
            total_regs_this_month=Coalesce(Count("id"), 0),
            total_regs_last_month=(
                Coalesce(
                    Count(
                        "id",
                        filter=Q(
                            created_at__date__lt=Value(this_month),
                        ),
                    ),
                    0,
                )
            ),
            total_regs_this_year=Coalesce(Count("id"), 0),
            total_regs_last_year=Coalesce(
                Count(
                    "id",
                    filter=Q(
                        created_at__date__lt=Value(this_year),
                    ),
                ),
                0,
            ),
        )  # TODO: find a way to optimize to database level
        agg["total_learners"] = (
            learners.order_by("id").distinct("id").count()
            if "postgres" in db_name
            else learners.count()
        )
        total_regs_this_month = agg.get("total_regs_this_month", 0)
        total_regs_last_month = agg.get("total_regs_last_month", 0)
        total_regs_this_year = agg.get("total_regs_this_year", 0)
        total_regs_last_year = agg.get("total_regs_last_year", 0)
        agg["percentage_inc_per_month"] = percentage_change(
            total_regs_last_month, total_regs_this_month
        )
        agg["percentage_inc_per_year"] = percentage_change(
            total_regs_last_year, total_regs_this_year
        )
        return agg

    @classmethod
    def get_chart_overview_data(cls, *args, **filters):
        month_datetime = cls.get_year_month_range()
        data = [
            cls.objects.filter(created_at__range=month_range, *args, **filters).count()
            for month_range in month_datetime.values()
        ]
        return {
            "labels": [
                "Jan",
                "Feb",
                "Mar",
                "Apr",
                "May",
                "Jun",
                "Jul",
                "Aug",
                "Sep",
                "Oct",
                "Nov",
                "Dec",
            ],
            "data": data,
        }

    @classmethod
    def get_year_month_range(cls) -> dict:
        months = list(range(1, 13))

        def g_date(year, month, day):
            return datetime(year, month, day)

        year = timezone.now().year
        month_datetime = {
            month: (
                timezone.make_aware(g_date(year, month, 1)),
                timezone.make_aware(
                    g_date(year, month, calendar.monthrange(year, month)[1]).replace(
                        hour=11, minute=59, second=59
                    )
                ),
            )
            for month in months
        }
        return month_datetime

    @property
    def real_course_progress(self):
        if not hasattr(self, "course_progress"):
            return None
        return CourseProgress.objects.prefetch_related("contents_progress").get(
            pk=self.course_progress.pk
        )


class CourseProgress(GenericModel):
    """Table That Stores The Student Course Progress"""

    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="progresses"
    )
    student = models.ForeignKey(
        USER, on_delete=models.CASCADE, related_name="course_progresses"
    )
    checked = models.BooleanField(default=False)
    exam_completed = models.BooleanField(
        default=False, help_text="Specifies if the exam have been completed"
    )
    quiz_completed = models.BooleanField(
        default=False, help_text="Specifies if the quiz have been completed"
    )
    exam_attempt_count = models.PositiveSmallIntegerField(
        default=0,
        help_text="Specifies the amount of time the student has attempted the exam",
    )
    course_registration = models.OneToOneField(
        CourseRegistration,
        on_delete=models.CASCADE,
        related_name="course_progress",
        null=True,
    )
    objects = CourseProgressManager()

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["course", "student"], name="unique_student_course_progress"
            )
        ]

    @classmethod
    def get_overview(cls, **filters):
        return cls.objects.filter(**filters).aggregate(
            total_completed_course=models.functions.Coalesce(
                models.Count("id", models.Q(checked=True)), 0
            ),
            total_uncompleted_course=models.functions.Coalesce(
                models.Count("id", models.Q(checked=False)), 0
            ),
            total_course_progress=models.functions.Coalesce(models.Count("id"), 0),
        )

    def __str__(self):
        return f"{self.student} progress for {self.course}"


class CourseCertificateTemplate(GenericModel):
    image = models.ImageField(null=True)
    course = models.OneToOneField(
        Course, on_delete=models.CASCADE, related_name="certificate"
    )

    class Meta(GenericModel.Meta):
        abstract = False
        db_table = "course_cert_template"


def percentage_change(old, new):
    """
    Calculate percentage change from old to new safely.

    Args:
        old (int|float|None): Previous value
        new (int|float|None): Current value

    Returns:
        float: Percentage change rounded to 2 decimals
    """
    # Treat None as 0
    old_val = old if old is not None else 0
    new_val = new if new is not None else 0

    if old_val == 0:
        # Avoid division by zero
        return round(new_val * 100, 2) if new_val != 0 else 0.0
    else:
        return round(((new_val - old_val) / old_val) * 100, 2)
