import secrets
from django.db import transaction
from django.contrib.auth import get_user_model
from rest_framework import serializers, exceptions
from drf_spectacular.utils import extend_schema_field
from wa_courses import models as courses_models
from ..utils import ObjectInstance

USER = get_user_model()


class ExamCourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = courses_models.Course
        fields = "__all__"


class CreateCourseExamQuestionAnswerSerializer(serializers.ModelSerializer):

    class Meta:
        model = courses_models.CourseExamQuestionAnswer
        fields = [
            "id",
            "option",
            "question",
        ]
        read_only_fields = ["id"]
        instance = ObjectInstance(model)
        list_serializer_class = instance

    def validate_question(self, instance):
        data = self.context["request"].data
        if not instance.has_multiple_answers and len(data) > 1:
            raise exceptions.ValidationError("Question Was Set To Not Have Multiple Answers")
        return instance

    def validate(self, attrs):
        question = attrs["question"]
        option = attrs["option"]
        if not question.options.filter(pk=option.pk).exists():
            raise exceptions.ValidationError("The Option Used Must Be Related To The Question added")
        return super().validate(attrs)


class ModifyExamAnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = courses_models.CourseExamQuestionAnswer
        fields = "__all__"

    def validate(self, attrs):
        req = self.context["request"]
        if req.method != "PATCH":
            question = attrs["question"]
            option = attrs["option"]
            if not question.options.filter(pk=option.pk).exists():
                raise exceptions.ValidationError("The Option Used Must Be Related To The Question added")
        return super().validate(attrs)


class CreateCourseExamQuestionOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = courses_models.CourseExamQuestionOption
        fields = [
            "id",
            "text",
            "question",
        ]
        instance = ObjectInstance(model)
        read_only_fields = ["id"]
        list_serializer_class = instance


class ModifyExamQuestionOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = courses_models.CourseExamQuestionOption
        fields = "__all__"
        read_only_fields = ["question", "id"]


class CreateCourseExamQuestionSerializer(serializers.ModelSerializer):
    # answers = CreateCourseExamQuestionAnswerSerializer(required=False)
    has_multiple_answers = serializers.BooleanField(required=False)
    options = CreateCourseExamQuestionOptionSerializer(many=True, read_only=True)
    answers = CreateCourseExamQuestionAnswerSerializer(many=True, read_only=True)

    class Meta:
        model = courses_models.CourseExamQuestion
        fields = ["id", "title", "exam", "has_multiple_answers", "options", "answers"]
        read_only_fields = ["options", "id"]


class ModifyCourseExamQuestionSerializer(serializers.ModelSerializer):
    has_multiple_answers = serializers.BooleanField(required=False)
    options = CreateCourseExamQuestionOptionSerializer(many=True, read_only=True)
    answers = CreateCourseExamQuestionAnswerSerializer(many=True, read_only=True)

    class Meta:
        model = courses_models.CourseExamQuestion
        fields = ["id", "title", "exam", "has_multiple_answers", "options", "answers"]
        read_only_fields = ["options", "id", "exam"]


class CreateCourseExamSerializer(serializers.ModelSerializer):
    # questions = CreateCourseExamQuestionSerializer(required=False)

    class Meta:
        model = courses_models.CourseExam
        fields = ["id", "title", "course"]
        read_only_fields = ["id"]

    def validate_course(self, value):
        exam = self.Meta.model.objects.filter(course=value)
        if exam.exists():
            raise serializers.ValidationError("This Course has an Exam")
        return value


class CourseExamSerializer(serializers.ModelSerializer):
    questions = CreateCourseExamQuestionSerializer(many=True, read_only=True)

    class Meta:
        model = courses_models.CourseExam
        fields = "__all__"


class ExamScoreOverviewSerializer(serializers.Serializer):
    exam = serializers.PrimaryKeyRelatedField(queryset=courses_models.CourseExamQuestionAttempt.objects.all())
    student = serializers.UUIDField()
    total_attempts = serializers.IntegerField()
    passed_attempts = serializers.IntegerField()
    total_questions = serializers.IntegerField()
    failed_attempts = serializers.IntegerField()
    score = serializers.FloatField()


class CourseExamQuestionAttemptSerializer(serializers.ModelSerializer):
    passed = serializers.BooleanField(read_only=True)

    class Meta:
        model = courses_models.CourseExamQuestionAttempt
        fields = "__all__"
        read_only_fields = ["student"]

    def update(self, instance, validated_data):
        updated_instance = super().update(instance, validated_data)
        if instance.question.pk == instance.exam.questions.last().pk:
            self.update_exam_retries(updated_instance.exam)
        return updated_instance

    def create(self, validated_data):
        from collections import Counter

        student = self.context["request"].user
        exam = validated_data["exam"]
        question = validated_data["question"]
        options = validated_data["options"]
        validated_data["student"] = student
        # Assuming options and answers_options are lists of options
        answers_options = [answer.option for answer in question.answers.all()]
        passed = Counter(options) == Counter(answers_options)
        validated_data["passed"] = passed
        attempted = self.Meta.model.objects.filter(student=student, exam=exam, question=question)
        if attempted.exists():
            return self.update(attempted.first(), validated_data)
        instance = super().create(validated_data)
        return instance

    def validate(self, attrs):
        exam = attrs["exam"]
        student = self.context["request"].user
        question = attrs["question"]
        req = self.context["request"]

        if not exam.questions.filter(id=question.id).exists():
            raise exceptions.ValidationError("Question %r does not belong to this exam %r" % (question.title, exam))
        # if req.method == "POST":
        #     attempted = self.Meta.model.objects.filter(student=student, exam=exam, question=question)
        #     if attempted.exists() and not question.has_multiple_answers:
        #         raise exceptions.ValidationError(
        #             "Question you wished to attempt is already completed", code="question_attempted"
        #         )

        # attempted_questions = exam.questions_attempted_by_student.filter(student=student)
        # questions = [attempted_question.question for attempted_question in attempted_questions]
        # if len(questions) == exam.questions.count():
        #     raise exceptions.PermissionDenied(
        #         "You've attempted all question by course", code="all_question_attempted"
        #     )

        course_progress = courses_models.CourseProgress.objects.filter(course=exam.course, student=student).first()
        if not course_progress:
            raise exceptions.ValidationError("Student Has No Progress On This Course.")
        
        if course_progress and course_progress.exam_attempt_count >= exam.course.max_exam_retries:
            raise exceptions.ValidationError(
                "You've attempted this exam more than three times please start from the beginning"
            )
        return super().validate(attrs)

    def to_representation(self, instance):
        if not isinstance(instance, self.Meta.model):
            s = self.__class__(data=instance, many=True)
            s.is_valid()
            return {"data": s.data}
        return super().to_representation(instance)

    def update_exam_retries(self, exam):
        from django.db.models import F

        user = self.context["request"].user
        course_progress = courses_models.CourseProgress.objects.filter(course=exam.course, student=user).first()
        course_progress.exam_attempt_count = F("exam_attempt_count") + 1
        course_progress.save()


class BulkAttemptListSerializer(serializers.ListSerializer):
    @transaction.atomic
    def update(self, instance, validated_data):
        exam_attempt_mapping = {attempt.id: attempt for attempt in instance}
        data_mapping = {
            data.pop("id", secrets.token_hex()): self.extend_validated_data(data) for data in validated_data
        }
        ret = []
        for attempt_id, attempts in data_mapping.items():
            exam_attempt = exam_attempt_mapping.get(attempt_id, None)
            if exam_attempt is None:
                ret.append(self.child.create(attempts))
            else:
                ret.append(self.child.update(exam_attempt, attempts))
        return ret

    def extend_validated_data(self, validated_data):
        """
        Extends the validated data by checking if it option chosen passed or not
        then updates the validated_data.
        """
        from collections import Counter

        options = validated_data["options"]
        question = validated_data["question"]
        # Assuming options and answers_options are lists of options
        answers_options = [answer.option for answer in question.answers.all()]
        passed = Counter(options) == Counter(answers_options)
        validated_data["passed"] = passed
        return validated_data


class BulkCourseExamQuestionAttemptSerializer(CourseExamQuestionAttemptSerializer):

    class Meta(CourseExamQuestionAttemptSerializer.Meta):
        pass


class BulkCourseExamQuestionAttemptUpdateSerializer(CourseExamQuestionAttemptSerializer):

    class Meta(CourseExamQuestionAttemptSerializer.Meta):
        list_serializer_class = BulkAttemptListSerializer
        extra_kwargs = {"id": {"read_only": False}}


class CourseExamAttemptedSerializer(serializers.ModelSerializer):
    """Uses The CourseExam Serializer To Filter Student Exam"""

    questions_attempted_by_student = serializers.SerializerMethodField()
    questions = CreateCourseExamQuestionSerializer(many=True, read_only=True)

    class Meta:
        model = courses_models.CourseExam
        fields = ["questions_attempted_by_student", "questions"]

    @extend_schema_field(serializers.ListSerializer(child=CourseExamQuestionAttemptSerializer()))
    def get_questions_attempted_by_student(self, instance):
        student = self.context["view"].kwargs["student_id"]
        return CourseExamQuestionAttemptSerializer(
            instance.questions_attempted_by_student.filter(student=student), many=True
        ).data


class ExamOverviewSerializer(serializers.Serializer):
    exam = serializers.IntegerField()
    student = serializers.UUIDField()
    total_questions = serializers.IntegerField()
    total_attempts = serializers.IntegerField()
    passed_attempts = serializers.IntegerField()
    failed_attempts = serializers.IntegerField()
    score = serializers.DecimalField(max_digits=5, decimal_places=2)
    completed_on = serializers.DateTimeField()
    course = serializers.SerializerMethodField()

    @extend_schema_field(serializers.IntegerField())
    def get_exam(self, obj):
        return obj

    @extend_schema_field(serializers.UUIDField())
    def get_student(self, obj):
        return obj

    @extend_schema_field(ExamCourseSerializer())
    def get_course(self, obj):
        exam = courses_models.CourseExam.objects.filter(pk=obj["exam"]).first()
        return ExamCourseSerializer(exam.course).data if hasattr(exam, "course") else {}
