import decimal
from django.db import models
from django.db.models import functions
from . import querysets, constants, models as courses_models


class QuizManager(models.Manager):
    use_in_migrations = True

    def get_queryset(self):
        Value = models.Value
        Exists = models.Exists
        Case = models.Case
        When = models.When
        memory_matchs = courses_models.QMemoryMatchAttempt.objects.filter(
            quiz=models.OuterRef("id")
        )
        quick_fires = courses_models.QuickFireQuestionAttempt.objects.filter(
            quiz=models.OuterRef("id")
        )
        crossword_attempts = courses_models.QuizCrosswordPuzzleAttempt.objects.filter(
            quiz=models.OuterRef("id")
        )
        jigsaw_attempts = courses_models.JigsawPuzzleQuestionAttempt.objects.filter(
            quiz=models.OuterRef("id")
        )
        return (
            super()
            .get_queryset()
            .annotate(
                has_attempts=Case(
                    When(
                        classification=constants.MEMORY_MATCH,
                        then=Exists(memory_matchs),
                    ),
                    When(classification=constants.QUICK_FIRE, then=Exists(quick_fires)),
                    When(
                        classification=constants.CROSSWORD_PUZZLE,
                        then=Exists(crossword_attempts),
                    ),
                    When(
                        classification=constants.JIGSAW_PUZZLE,
                        then=Exists(jigsaw_attempts),
                    ),
                    default=Value(False),
                )
            )
        )


class CourseAttemptManager(
    models.Manager.from_queryset(querysets.CourseAttemptQueryset)
):
    use_in_migrations = True

    def with_score(self):
        return self.annotate(
            score=functions.Cast(
                models.F("passed"), output_field=models.PositiveIntegerField
            )
        )

    def with_passed_score(self):
        return self.with_score().annotate(total_passed=models.Sum("score"))


class CourseProgressManager(
    models.Manager.from_queryset(querysets.CourseProgressQuerySet)
):
    use_in_migrations = True

    def get_queryset(self):
        Value = models.Value
        Case = models.Case
        When = models.When
        GreaterThan = models.lookups.GreaterThan
        return (
            super()
            .get_queryset()
            .annotate(
                # This is Equal To The Total Number Of Course Module Content
                total_contents=models.Count("contents_progress"),
                total_read_contents=models.Count(
                    "contents_progress", filter=models.Q(checked=True)
                ),
                progress_percentage=Case(
                    When(
                        GreaterThan(models.F("total_read_contents"), 0),
                        then=models.functions.Coalesce(
                            (
                                models.F("total_contents")
                                / models.F("total_read_contents")
                            )
                            * models.Value(100),
                            decimal.Decimal("0"),
                            output_field=models.DecimalField(
                                max_digits=5, decimal_places=2
                            ),
                        ),
                    ),
                    default=Value(decimal.Decimal("0")),
                    output_field=models.DecimalField(max_digits=5, decimal_places=2),
                ),
            )
        )


class CourseCommentManager(models.Manager):
    use_in_migrations = True

    def get_queryset(self):
        from wa_courses.models import CourseRating

        user_ratings = CourseRating.objects.filter(
            user=models.OuterRef("user"), course=models.OuterRef("course")
        )
        return (
            super()
            .get_queryset()
            .annotate(
                user_ratings=models.Subquery(
                    user_ratings.values("rating")[:1], output_field=models.FloatField()
                )
            )
        )


class CourseManager(models.Manager):
    use_in_migrations = True

    def get_queryset(self):
        querysets = super().get_queryset()
        return querysets.annotate(
            student_registrations_count=models.Count(
                "student_registrations", distinct=True
            ),
            total_module_content=models.functions.Coalesce(
                models.Count("modules__contents"), 0
            ),
            total_ratings=models.functions.Coalesce(
                models.Avg("ratings__rating"),
                models.Value(0.0),
                output_field=models.FloatField(),
            ),
        ).order_by(*self.model.Meta.ordering)


class ModuleManager(models.Manager):
    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .annotate(
                has_quiz=models.lookups.GreaterThan(
                    models.functions.Coalesce(models.Count("quizzes"), 0), 0
                )
            )
        )


class QuizMatchAttemptManager(models.Manager):
    use_in_migrations = True

    def get_queryset(self):
        When = models.When
        Case = models.Case
        F = models.F
        Value = models.Value
        Round = models.functions.Round
        return (
            super()
            .get_queryset()
            .annotate(
                total_passed_count=(
                    Case(When(group_1_passed=True, then=Value(1)), default=Value(0))
                    + Case(When(group_2_passed=True, then=Value(1)), default=Value(0))
                    + Case(When(group_3_passed=True, then=Value(1)), default=Value(0))
                    + Case(When(group_4_passed=True, then=Value(1)), default=Value(0))
                    + Case(When(group_5_passed=True, then=Value(1)), default=Value(0))
                    + Case(When(group_6_passed=True, then=Value(1)), default=Value(0))
                ),
                student_first_name=F("student__first_name"),
                student_last_name=F("student__last_name"),
                student_profile_photo=F("student__profile_photo"),
                quiz_score=models.F("quiz__score_threshold"),
            )
            .annotate(
                score=Round(
                    (F("total_passed_count") * 100.0 / 6),
                    output_field=models.FloatField(),
                ),
                exceed_quiz_score=models.lookups.GreaterThanOrEqual(
                    F("score"), F("quiz_score")
                ),
            )
        )


class QMemoryMatchAttemptManager(models.Manager):
    use_in_migrations = True

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .annotate(
                quiz_score=models.F("quiz__score_threshold"),
                exceed_quiz_score=models.lookups.GreaterThanOrEqual(
                    models.F("score"), models.F("quiz_score")
                ),
            )
        )
