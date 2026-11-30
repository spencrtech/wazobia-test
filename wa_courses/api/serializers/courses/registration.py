from rest_framework import serializers, exceptions
from wa_courses import models as courses_models
from wa_payments import models as payment_models
from wa_payments.constants import SUCCESS
from .progress import ModifyCourseProgressSerializer
from .course import RegistrationCourseSerializer


class ExplicitCourseRegistrationSerializer(serializers.ModelSerializer):
    course_progress = ModifyCourseProgressSerializer(
        read_only=True, source="real_course_progress"
    )
    course = RegistrationCourseSerializer(read_only=True)

    class Meta:
        model = courses_models.CourseRegistration
        fields = [
            "student",
            "course",
            "course_progress",
            "payment",
            "id",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["student", "id", "created_at", "updated_at"]


class CourseRegistrationSerializer(serializers.ModelSerializer):
    course_progress = ModifyCourseProgressSerializer(read_only=True)

    class Meta:
        model = courses_models.CourseRegistration
        fields = [
            "student",
            "course",
            "course_progress",
            "payment",
            "id",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["student", "id", "created_at", "updated_at"]

    def validate_payment(self, instance):
        if instance.status != SUCCESS:
            raise exceptions.NotAcceptable(
                detail="The Payment You're trying to use is not valid",
                code="payment_not_successful",
            )

        if instance.student != self.context["request"].user:
            raise exceptions.ValidationError(
                detail="The user who made payment is different from you.",
                code="payment_not_matched",
            )

        return instance

    def validate(self, attrs):
        validated_data = super().validate(attrs)
        payment = validated_data.get("payment")
        course = validated_data.get("course")
        user = self.context["request"].user

        if courses_models.CourseRegistration.objects.filter(
            course=course, student=user
        ).exists():
            raise serializers.ValidationError("You've registered for this course")
        if course and not course.is_free and payment:
            if course.price != payment.amount:
                raise exceptions.ValidationError(
                    "Amount paid:<{amount} does not match course price {price}>".format(
                        amount=payment.amount, price=course.price
                    )
                )
            return validated_data  # Since Proof Are Provided Others Aren't necessary anymore

        if (
            course
            and not course.is_free
            and int(course.price) != 0
            and not course.free_list.all().filter(id=user.id).exists()
        ):
            raise serializers.ValidationError("Course Is Not Marked As Free")

        if not course and not payment:
            raise exceptions.ValidationError("No Valid Data Given.")

        return validated_data

    def create(self, validated_data):
        user = self.context["request"].user
        validated_data["student"] = user
        course = validated_data.get("course")
        # This is the payment is created because a payment required to create a registration
        if not validated_data.get("payment") and (
            (course and course.is_free)  # free for all
            # free for specified users
            or (course and course.free_list.all().filter(id=user.id).exists())
        ):
            validated_data["payment"] = self.create_payment_for_free_course(
                validated_data
            )
        instance = super().create(validated_data)

        if (
            not validated_data.get("payment")
            or (course and course.is_free)
            or (course and course.free_list.all().filter(id=user.id).exists())
        ):
            courses_models.CourseProgress.objects.get_or_create(
                student=instance.student,
                course=instance.course,
                course_registration=instance,
            )
        return instance

    def create_payment_for_free_course(self, validated_data):
        course = validated_data["course"]
        student = validated_data["student"]

        payment = payment_models.Payment.objects.create(
            student=student, course=course, status=SUCCESS
        )
        return payment
