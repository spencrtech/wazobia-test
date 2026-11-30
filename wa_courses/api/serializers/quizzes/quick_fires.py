import secrets
from django.db import transaction
from rest_framework import serializers
from wa_courses import models as courses_models, constants as courses_constants
from ..utils import UPDATE_METHODS


class QuickListSerializer(serializers.ListSerializer):
    @transaction.atomic
    def update(self, instance, validated_data):
        instances_mapping = {ins.pk: ins for ins in instance}
        data_mapping = {data.pop("id", None): data for data in validated_data}
        ret = []
        for pk, data in data_mapping.items():
            ins = instances_mapping.get(pk)
            if ins:
                ret.append(self.child.update(ins, data))
        return ret


class QuizQuickFireOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = courses_models.QuickFireOption
        fields = "__all__"


class BulkQuizQuickFireQuestionOptionUpdateSerializer(QuizQuickFireOptionSerializer):
    quick_fire_question = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta(QuizQuickFireOptionSerializer.Meta):
        list_serializer_class = QuickListSerializer
        extra_kwargs = {"id": {"required": True, "read_only": False}}


class QuizQuickFireQuestionSerializer(serializers.ModelSerializer):
    options = QuizQuickFireOptionSerializer(read_only=True, many=True)
    answers = QuizQuickFireOptionSerializer(read_only=True)

    class Meta:
        model = courses_models.QuickFireQuestion
        fields = "__all__"


class BulkQuizQuickFireQuestionUpdateSerializer(QuizQuickFireQuestionSerializer):
    quick_fire = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta(QuizQuickFireQuestionSerializer.Meta):
        list_serializer_class = QuickListSerializer
        extra_kwargs = {"id": {"required": True, "read_only": False}}


class QuizQuickFireQuestionAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = courses_models.QuickFireQuestionAttempt
        fields = "__all__"
        read_only_fields = ["student"]

    def create(self, validated_data):
        user = self.context["request"].user
        validated_data["student"] = user
        return super().create(validated_data)

    def validate_quiz(self, quiz: courses_models.Quiz):
        student = self.context["request"].user
        registration = courses_models.CourseRegistration.objects.filter(course=quiz.course, student=student)
        if registration.exists():
            return quiz
        raise serializers.ValidationError("You've not registered for the course quiz is attached to.")

    def validate_quick_fire_question(self, question: courses_models.QuickFireQuestion):
        student = self.context["request"].user
        req = self.context["request"]
        if req.method not in UPDATE_METHODS:
            has_attempted = self.Meta.model.objects.filter(student=student, quick_fire_question=question).exists()
            if has_attempted:
                raise serializers.ValidationError("Question has been attempted.")
        return question

    def validate(self, attrs):
        self.validate_answers_and_options(attrs)
        return super().validate(attrs)

    def validate_answers_and_options(self, attrs):
        quick_fire_question = attrs["quick_fire_question"]
        answers_pk = [answer.pk for answer in attrs["answers"]]
        options = quick_fire_question.options.filter(id__in=answers_pk)
        if not options.exists():
            raise serializers.ValidationError("Option chosen does not belong to question")

        if options.count() != len(answers_pk):
            raise serializers.ValidationError("One of the options chosen does not belong to question")
        return attrs


class BulkQuickFireQuestionListAttemptSerializer(serializers.ListSerializer):
    @transaction.atomic
    def create(self, validated_data):
        if isinstance(validated_data, list):
            ret = []
            for data in validated_data:
                extended_data = self.extend_validated_data(data)
                ret.append(self.child.create(extended_data))
            return ret

        return super().create(validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):

        if isinstance(validated_data, list):
            instances = {ins.pk: ins for ins in instance}
            # Token hex was used here so that data won't be lost.
            data_mapping = {data.pop("id", secrets.token_hex()): data for data in validated_data}
            ret = []
            for pk, data in data_mapping.items():
                ins = instances.get(pk, None)
                if ins is None:
                    ret.append(self.child.create(data))
                else:
                    ret.append(self.child.update(ins, data))
            return ret
        return super().update(instance, validated_data)

    def extend_validated_data(self, validated_data):
        """
        Extends the validated data by checking if it option chosen passed or not
        then updates the validated_data.
        """
        from collections import Counter

        options = validated_data["answers"]
        question = validated_data["quick_fire_question"]
        # since quick fire answers is the options
        answers_options = [answer for answer in question.answers.all()]
        passed = Counter(options) == Counter(answers_options)
        validated_data["passed"] = passed
        return validated_data


class BulkQuizQuickFireQuestionAttemptSerializer(QuizQuickFireQuestionAttemptSerializer):
    class Meta(QuizQuickFireQuestionAttemptSerializer.Meta):
        list_serializer_class = BulkQuickFireQuestionListAttemptSerializer
        read_only_fields = ["student", "passed"]


class BulkQuizQuickFireQuestionAttemptUpdateSerializer(BulkQuizQuickFireQuestionAttemptSerializer):
    class Meta(BulkQuizQuickFireQuestionAttemptSerializer.Meta):
        extra_kwargs = {"id": {"read_only": False, "required": True}}


class QuizQuickFireSerializer(serializers.ModelSerializer):
    questions = QuizQuickFireQuestionSerializer(read_only=True, many=True)
    image = serializers.ImageField(required=False)

    class Meta:
        model = courses_models.QuizQuickFire
        fields = "__all__"

    def validate_quiz(self, value: courses_models.Quiz):
        if value.classification != courses_constants.QUICK_FIRE:
            raise serializers.ValidationError("Quiz Must Be Quick Fire")
        return value


class QuickFireAttemptOverviewSerializer(serializers.Serializer):
    student = serializers.UUIDField(read_only=True)
    quiz = serializers.IntegerField(read_only=True)
    student_name = serializers.CharField()
    student_last_name = serializers.CharField()
    score = serializers.FloatField()
    passed_attempts = serializers.IntegerField()
    failed_attempts = serializers.IntegerField()
    total_attempts = serializers.IntegerField()


class QuickFireQuestionTemplateAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = courses_models.QuickFireQuestionTemplateAttempt
        fields = "__all__"
        read_only_fields = ["student"]

    def create(self, validated_data):
        user = self.context["request"].user
        validated_data["student"] = user
        return super().create(validated_data)

    def validate_quiz(self, value: courses_models.Quiz):
        request = self.context["request"]
        if request.method == "POST":
            attempted = self.Meta.model.objects.filter(student=request.user, quiz=value)
            if attempted.exists():
                self.handle_attempt_deletion(attempted.first())

        if value.classification != courses_constants.QUICK_FIRE:
            raise serializers.ValidationError("Quiz Must Be Quick Fire")
        student = self.context["request"].user
        registration = courses_models.CourseRegistration.objects.filter(course=value.course, student=student)
        if not registration.exists():
            raise serializers.ValidationError("You've not registered for the course quiz is attached to.")

        return value

    def handle_attempt_deletion(self, attempt):
        """
        Handle The Attempt Deletion Because Of The Mobile Developer Request
        """
        try:
            return attempt.delete()
        except Exception as e:
            print(str(e))

        return attempt
