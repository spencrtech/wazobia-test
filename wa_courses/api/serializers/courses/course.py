from django.db import models
from django.contrib.auth import get_user_model
from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from wa_courses import models as courses_models
from ..others import ReadOnlyUserSerializer
from .category import CourseCategorySerializer
from .comments import CourseCommentSerializer
from .modules import CourseModuleSerializer
from .cert_temp import CourseCertificateTemplateSerializer

User = get_user_model()


class AuthorSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    first_name = serializers.CharField(read_only=True)
    last_name = serializers.CharField(read_only=True)
    profile_photo = serializers.ImageField(read_only=True)


class MinifiedCourseSerializer(serializers.ModelSerializer):
    price = serializers.DecimalField(max_digits=10, decimal_places=2, required=True)
    image_filename = serializers.SerializerMethodField()
    total_ratings = serializers.FloatField(read_only=True)
    is_drafted = serializers.BooleanField(default=False, required=False)
    category = CourseCategorySerializer(read_only=True)
    student_registrations_count = serializers.IntegerField(read_only=True)
    total_module_content = serializers.IntegerField(read_only=True)
    certificate = CourseCertificateTemplateSerializer(read_only=True)
    author = AuthorSerializer(read_only=True)
    total_enrolled_students = serializers.IntegerField(read_only=True)

    class Meta:
        model = courses_models.Course
        fields = "__all__"

    @extend_schema_field(OpenApiTypes.STR)
    def get_image_filename(self, obj):
        return obj.image.name


class ReadOnlyCourseCommentSerializer(serializers.ModelSerializer):
    user_ratings = serializers.FloatField(read_only=True)
    user = ReadOnlyUserSerializer(read_only=True)
    course = MinifiedCourseSerializer(read_only=True)
    certificate = CourseCertificateTemplateSerializer(read_only=True)

    class Meta:
        model = courses_models.CourseComment
        fields = "__all__"


class CourseSerializer(serializers.ModelSerializer):
    modules = CourseModuleSerializer(read_only=True, many=True)
    comments = CourseCommentSerializer(read_only=True, many=True)
    price = serializers.DecimalField(max_digits=10, decimal_places=2, required=True)
    image_filename = serializers.SerializerMethodField()
    total_ratings = serializers.FloatField(read_only=True)
    is_drafted = serializers.BooleanField(default=False, required=False)
    student_registrations_count = serializers.IntegerField(read_only=True)
    total_module_content = serializers.IntegerField(read_only=True)
    certificate = CourseCertificateTemplateSerializer(read_only=True)
    author = AuthorSerializer(read_only=True)
    total_enrolled_students = serializers.IntegerField(read_only=True)
    free_list = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), many=True, required=False
    )

    class Meta:
        model = courses_models.Course
        fields = [
            "id",
            "name",
            "description",
            "code",
            "course_type",
            "image",
            "created_at",
            "updated_at",
            "modules",
            "comments",
            "is_available",
            "price",
            "total_ratings",
            "image_filename",
            "duration",
            "max_exam_retries",
            "exam_can_attempt_threshold",
            "category",
            "is_drafted",
            "video_preview",
            "student_registrations_count",
            "total_module_content",
            "use_custom_certificate",
            "is_free",
            "certificate",
            "author",
            "total_enrolled_students",
            "free_list",
        ]
        read_only_fields = ["total_ratings"]
        ordering = ["-created_at"]

    @extend_schema_field(OpenApiTypes.STR)
    def get_image_filename(self, obj):
        return obj.image.name

    def to_internal_value(self, data):
        # free_list is a list of user ids. multipart/form-data can't represent an
        # empty array, so a client clears the list by sending free_list="" or
        # free_list="[]". Omitting the field entirely leaves it unchanged.
        self._clear_free_list = False
        if hasattr(data, "getlist") and "free_list" in data:
            values = data.getlist("free_list")
            if values and all(str(v).strip() in ("", "[]") for v in values):
                data = data.copy()
                data.setlist("free_list", [])  # avoid parsing "" as a pk
                self._clear_free_list = True
        return super().to_internal_value(data)

    def update(self, instance, validated_data):
        # Explicit clear (JSON free_list: [] or the multipart sentinel) empties
        # the list; an omitted field leaves it untouched (partial update).
        free_list = validated_data.pop("free_list", None)
        instance = super().update(instance, validated_data)
        if free_list is not None:
            instance.free_list.set(free_list)
        elif getattr(self, "_clear_free_list", False):
            instance.free_list.clear()
        return instance

    def validate(self, attrs):
        validated_data = super().validate(attrs)
        if self.instance:
            if (
                self.instance.is_available
                and (not self.instance.is_drafted)
                and self.instance.has_student_registrations()
            ):
                is_drafted = validated_data.get("is_drafted", False)
                if not is_drafted:
                    raise serializers.ValidationError(
                        "You can't un-publish course that has registrations."
                    )
        return validated_data

    def create(self, validated_data):
        author = self.context["request"].user
        validated_data["author"] = author
        category = validated_data.get("category")
        if not category:
            model_cat = courses_models.CourseCategory.objects.first()
            if model_cat:
                validated_data["category"] = model_cat
        return super().create(validated_data)


class RegistrationCourseSerializer(serializers.ModelSerializer):
    total_module_content = serializers.SerializerMethodField()

    class Meta:
        model = courses_models.Course
        fields = "__all__"

    @extend_schema_field(OpenApiTypes.INT)
    def get_total_module_content(self, obj):
        return obj.modules.all().aggregate(
            content_count=models.functions.Coalesce(models.Count("contents"), 0)
        )["content_count"]


# ---------------------------------------------------------------------------
# Atomic nested course creation
# ---------------------------------------------------------------------------
# A single transactional endpoint that builds a whole course tree
# (modules -> contents, exams -> questions -> options -> answers) in one
# request. The write either fully commits or fully rolls back, so an
# interrupted create never leaves a half-built course. Binary media (images,
# videos) are uploaded afterwards via the per-object endpoints.


class _AtomicContentSerializer(serializers.Serializer):
    topic = serializers.CharField(max_length=150, required=False, allow_null=True, allow_blank=True)
    order = serializers.IntegerField(min_value=0)
    text = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    video_transcript = serializers.JSONField(required=False, allow_null=True)


class _AtomicModuleSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255)
    contents = _AtomicContentSerializer(many=True, required=False, default=list)


class _AtomicOptionSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=250)
    is_correct = serializers.BooleanField(default=False)


class _AtomicQuestionSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255)
    has_multiple_answers = serializers.BooleanField(default=False)
    options = _AtomicOptionSerializer(many=True)


class _AtomicExamSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255, required=False, default="Exam 1")
    duration = serializers.IntegerField(min_value=1, required=False, default=60)
    questions = _AtomicQuestionSerializer(many=True, required=False, default=list)


class AtomicCourseCreateSerializer(serializers.ModelSerializer):
    price = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    is_drafted = serializers.BooleanField(default=False, required=False)
    modules = _AtomicModuleSerializer(many=True, required=False, default=list)
    exams = _AtomicExamSerializer(many=True, required=False, default=list)

    class Meta:
        model = courses_models.Course
        fields = [
            "id",
            "name",
            "description",
            "code",
            "course_type",
            "price",
            "duration",
            "max_exam_retries",
            "exam_can_attempt_threshold",
            "is_drafted",
            "is_available",
            "category",
            "modules",
            "exams",
        ]
        read_only_fields = ["id"]

    def validate(self, attrs):
        # A published (non-draft) course must have real content.
        if not attrs.get("is_drafted", False) and not attrs.get("modules"):
            raise serializers.ValidationError(
                "A published course must have at least one module. Save it as a draft "
                "(is_drafted=true) to create it incomplete."
            )
        # Every exam question needs at least one correct option.
        for exam in attrs.get("exams", []):
            for question in exam.get("questions", []):
                if not any(opt.get("is_correct") for opt in question.get("options", [])):
                    raise serializers.ValidationError(
                        "Each exam question must have at least one correct option."
                    )
        return attrs

    def create(self, validated_data):
        from django.db import transaction, IntegrityError

        modules = validated_data.pop("modules", [])
        exams = validated_data.pop("exams", [])

        request = self.context.get("request")
        if request and getattr(request, "user", None) and request.user.is_authenticated:
            validated_data["author"] = request.user
        if not validated_data.get("category"):
            default_category = courses_models.CourseCategory.objects.first()
            if default_category:
                validated_data["category"] = default_category

        try:
            with transaction.atomic():
                course = courses_models.Course.objects.create(**validated_data)
                for module in modules:
                    contents = module.pop("contents", [])
                    module_obj = courses_models.Module.objects.create(course=course, **module)
                    for content in contents:
                        courses_models.ModuleContent.objects.create(module=module_obj, **content)
                for exam in exams:
                    questions = exam.pop("questions", [])
                    exam_obj = courses_models.CourseExam.objects.create(course=course, **exam)
                    for question in questions:
                        options = question.pop("options", [])
                        question_obj = courses_models.CourseExamQuestion.objects.create(
                            exam=exam_obj, **question
                        )
                        for option in options:
                            is_correct = option.pop("is_correct", False)
                            option_obj = courses_models.CourseExamQuestionOption.objects.create(
                                question=question_obj, **option
                            )
                            if is_correct:
                                courses_models.CourseExamQuestionAnswer.objects.create(
                                    question=question_obj, option=option_obj
                                )
        except IntegrityError as exc:
            # The whole transaction has rolled back (nothing persisted); surface
            # it as a 400 validation error instead of a 500. A duplicate module
            # title within the course is the common cause.
            raise serializers.ValidationError(
                "Could not create the course. Check for duplicate module titles "
                "or invalid values; no partial data was saved. (%s)" % str(exc)
            )
        return course

    def to_representation(self, instance):
        # Re-fetch through the default manager so the annotations CourseSerializer
        # expects (counts, ratings) are present, then return the full tree.
        course = courses_models.Course.objects.get(pk=instance.pk)
        return CourseSerializer(course, context=self.context).data
