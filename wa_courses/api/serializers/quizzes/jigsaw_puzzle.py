import secrets
from django.db import transaction
from rest_framework import serializers
from wa_courses import models as courses_models, constants as courses_constants
from ..utils import SerializerContextType, UPDATE_METHODS


class QuizJigsawOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = courses_models.JigsawPuzzleQuestionOption
        fields = "__all__"


class QuizJigsawQuestionSerializer(serializers.ModelSerializer):
    options = QuizJigsawOptionSerializer(read_only=True, many=True)
    answers = QuizJigsawOptionSerializer(read_only=True, many=True)

    class Meta:
        model = courses_models.JigsawPuzzleQuestion
        fields = "__all__"


class JigsawImagePieceSerializer(serializers.ModelSerializer):
    context: SerializerContextType

    class Meta:
        model = courses_models.JigsawImagePiece
        fields = "__all__"

    def validate(self, attrs):
        """
        Validate that the piece's position is within the puzzle's grid boundaries.
        """
        attrs = super().validate(attrs)
        puzzle = attrs["jigsaw_puzzle"]
        position_x = attrs["position_x"]
        position_y = attrs["position_y"]

        if position_x >= puzzle.col_count or position_y >= puzzle.row_count:
            raise serializers.ValidationError(
                f"Position ({position_x}, {position_y}) is out of bounds for this puzzle's grid.\n"
                f"Allowed positions is (0, 0) and ({puzzle.row_count - 1}, {puzzle.col_count - 1})"
            )
        if puzzle.image_pieces.filter(position_x=position_x, position_y=position_y).exists():
            raise serializers.ValidationError("Piece with both position, exists")
        return attrs


class QuizJigsawPuzzleSerializer(serializers.ModelSerializer):
    context: SerializerContextType

    image_pieces = JigsawImagePieceSerializer(many=True, read_only=True)
    questions = QuizJigsawQuestionSerializer(read_only=True, many=True)

    class Meta:
        model = courses_models.QuizJigsawPuzzle
        fields = "__all__"

    def validate_quiz(self, value):
        if value.classification != courses_constants.JIGSAW_PUZZLE:
            raise serializers.ValidationError("Quiz is not for jigsaw puzzle")
        return value

    def validate_row_count(self, value):
        if value <= 0:
            raise serializers.ValidationError("Row should not be zero.")
        return value

    def validate_col_count(self, value):
        if value <= 0:
            raise serializers.ValidationError("Col should not be zero.")
        return value

    def validate_is_drafted(self, value: bool):
        req = self.context["request"]
        if req.method == "CREATE":
            if value is False:
                raise serializers.ValidationError("Puzzle has to be a draft at creation.")
        if req.method in UPDATE_METHODS:
            if value is False and self.instance.is_drafted:
                self.validate_puzzle_completeness(self.instance)
            if not self.instance.is_drafted:
                raise serializers.ValidationError("Puzzle is already completed")
        return value

    def validate_puzzle_completeness(self, puzzle):
        """
        Validates the completeness of a puzzle by ensuring:
        1. The number of pieces matches the expected total based on grid dimensions.
        2. All grid positions are filled.
        3. No extra or duplicate pieces exist. should be validated by the piece
        """
        # Fetch all pieces associated with the puzzle
        pieces = puzzle.image_pieces.all()
        positions = {(piece.position_x, piece.position_y) for piece in pieces}

        # Calculate the expected total number of pieces
        expected_count = puzzle.row_count * puzzle.col_count

        # Validate the total number of pieces
        if len(positions) != expected_count:
            raise serializers.ValidationError(
                f"Puzzle should have {expected_count} pieces, but {len(positions)} were found."
            )

        # Validate that all positions in the grid are filled
        for x in range(puzzle.col_count):
            for y in range(puzzle.row_count):
                if (x, y) not in positions:
                    raise serializers.ValidationError(f"Missing piece at position ({x}, {y}).")


class BulkJigsawPuzzleQuestionAttemptListSerializer(serializers.ListSerializer):
    @transaction.atomic
    def create(self, validated_data):
        if isinstance(validated_data, list):
            ret = []
            for data in validated_data:
                ret.append(self.child.create(data))
            return ret
        return super().create(validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        from django.db import models

        if isinstance(instance, models.Queryset):
            ret = []
            data_mapping = {data.pop("id", secrets.token_hex(20)): data for data in validated_data}
            instance_mapping = {ins.pk: ins for ins in instance}
            for pk, data in data_mapping.items():
                update_ins = instance_mapping.get(pk, None)
                if update_ins:
                    ret.append(self.child.update(update_ins, data))
                else:
                    ret.append(self.child.create(data))
            return ret
        return super().update(instance, validated_data)


class QuizJigsawPuzzleQuestionAttemptSerializer(serializers.ModelSerializer):
    context: SerializerContextType

    class Meta:
        model = courses_models.JigsawPuzzleQuestionAttempt
        fields = "__all__"
        extra_kwargs = {
            "passed": {"read_only": True},
            "student": {"read_only": True},
            "quiz": {"required": True},
            "time_taken": {"required": True},
        }

    def create(self, validated_data):
        student = self.context["request"].user
        validated_data["student"] = student
        validated_data = self.extend_validated_data(validated_data)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data = self.extend_validated_data(validated_data)
        return super().update(instance, validated_data)

    def validate_answers(self, values):

        student = self.context["request"].user
        req = self.context["request"]
        if req.method in UPDATE_METHODS:
            pass
        else:
            for value in values:
                check = self.Meta.model.objects.filter(student=student, question=value.question, answers=value)
                if check.exists():
                    raise serializers.ValidationError("Option %s has been attempted by you." % value)
        return values

    def validate(self, attrs):
        from rest_framework.exceptions import PermissionDenied

        student = self.context["request"].user
        req = self.context["request"]
        if req.method in UPDATE_METHODS:
            if student != self.instance.student:
                raise PermissionDenied("Student Object Does Not Belong To You")
        self.handle_quiz_belong_to_question(attrs)
        return super().validate(attrs)

    def validate_quiz(self, quiz):
        student = self.context["request"].user
        registration = courses_models.CourseRegistration.objects.filter(course=quiz.course, student=student)
        if registration.exists():
            return quiz
        raise serializers.ValidationError("You've not registered for the course quiz is attached to.")

    def handle_quiz_belong_to_question(self, attrs):
        quiz = attrs["quiz"]
        question = attrs["question"]
        if question.quiz != quiz:
            raise serializers.ValidationError("Question Does Not Belong To Quiz")
        return attrs

    def extend_validated_data(self, validated_data):
        """
        Extends the validated data by checking if it option chosen passed or not
        then updates the validated_data.
        """
        from collections import Counter

        options = validated_data["answers"]
        question = validated_data["question"]
        answers_options = [answer for answer in question.answers.all()]
        passed = Counter(options) == Counter(answers_options)
        validated_data["passed"] = passed
        return validated_data


class BulkCreateJigsawPuzzleAttemptSerializer(QuizJigsawPuzzleQuestionAttemptSerializer):
    class Meta(QuizJigsawPuzzleQuestionAttemptSerializer.Meta):
        list_serializer_class = BulkJigsawPuzzleQuestionAttemptListSerializer


class BulkUpdateJigsawPuzzleAttemptSerializer(QuizJigsawPuzzleQuestionAttemptSerializer):
    class Meta(QuizJigsawPuzzleQuestionAttemptSerializer.Meta):
        list_serializer_class = BulkJigsawPuzzleQuestionAttemptListSerializer
        extra_kwargs = {
            "id": {"required": True, "read_only": False},
            **QuizJigsawPuzzleQuestionAttemptSerializer.Meta.extra_kwargs,
        }


class JigsawTemplateAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = courses_models.JigsawPuzzleAttemptTemplate
        fields = "__all__"

    def validate_course(self, course):
        student = self.context["request"]
        registration = course.student_registrations.all().filter(student=student).first()
        if not registration:
            raise serializers.ValidationError("You've not registered for this course")
        return course
    
    def create(self, validated_data):
        request = self.context["request"]
        if request.method == "POST":
            attempted = self.Meta.model.objects.filter(student=request.user, jigsaw=validated_data.get("jigsaw"))
            if attempted.exists():
                return super().update(attempted.first(), validated_data)
        return super().create(validated_data)
