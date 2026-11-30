import random
import uuid
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.utils.translation import gettext_lazy as _
from django.db import models
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AbstractUser
from wa_gateway.utils import thumbnail_image
from wa_auth.managers import CustomUserManager, ForgotPasswordOTPManager, UserTokenManager
from .generics import GenericModel


class UserRole(GenericModel):
    CHOICES = (("student", "student"), ("admin", "admin"), ("superuser", "superuser"))
    name = models.CharField(
        max_length=50, choices=CHOICES, default="student", unique=True
    )

    class Meta(GenericModel.Meta):
        abstract = False

    def __str__(self):
        return self.name.title()


class CustomUser(AbstractUser):
    ROLES_CHOICES = (
        ("student", "student"),
        ("admin", "admin"),
    )
    GENDER_CHOICES = (
        ("male", "male"),
        ("female", "female"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(_("Email Address"), unique=True)
    first_name = models.CharField(max_length=50, blank=True, null=True)
    last_name = models.CharField(max_length=50, blank=True, null=True)
    username = None
    role = models.CharField(
        max_length=255, default="student", null=True, choices=ROLES_CHOICES
    )
    gender = models.CharField(
        max_length=255, blank=True, null=True, choices=GENDER_CHOICES
    )
    address = models.TextField(blank=True, null=True)
    phone_number = models.CharField(max_length=100, null=True, blank=True)
    country = models.CharField(max_length=100, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    profile_photo = models.ImageField(upload_to="profile_pic", null=True, blank=True)
    is_admin = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    is_student = models.BooleanField(default=False)
    student_id = models.CharField(max_length=50, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    last_seen = models.DateTimeField("User Last Seen", null=True)
    allow_updates_email = models.BooleanField(
        default=False,
        help_text="This fields specify that the user wants to receive email about new update.",
    )
    allow_push_notification = models.BooleanField(
        default=False,
        help_text="This fields specify that the user wants to receive push notification.",
    )
    age_range = models.CharField(max_length=15, null=True, blank=True)
    user_roles = models.ManyToManyField(UserRole, related_name="users")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["password"]

    objects = CustomUserManager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("User")

        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["is_admin"]),
            models.Index(fields=["last_seen"]),
            models.Index(fields=["password", "email"]),
        ]

    def __str__(self) -> str:
        return (
            self.email.lower()
            if self.is_admin
            else (
                (self.first_name.title() + " " + self.last_name.title())
                if (self.first_name and self.last_name)
                else self.email.lower()
            )
        )

    def save(self, *args, **kwargs):
        # Generate a unique student ID if is_student is True and student_id is not set
        if self.is_student and not self.student_id:
            self.student_id = self.generate_unique_student_id()
        elif not self.is_student:
            self.student_id = None

        super().save(*args, **kwargs)

    def convert_profile_photo(self, opt_img=None):
        """Converts The Instance Profile Photo"""
        if img := (opt_img or self.profile_photo):
            self.profile_photo = thumbnail_image(img)

    def generate_unique_student_id(self):
        """Generate a unique student ID starting with 'WA-'."""
        while True:
            random_number = random.randint(100000, 999999)
            student_id = f"WA-{random_number}"
            if not CustomUser.objects.filter(student_id=student_id).exists():
                return student_id

    @classmethod
    def get_overview(cls, **filters):
        """
        The total overview for students

        :param cls: Description
        :param filters: Description
        """
        return cls.objects.filter(is_student=True).aggregate(
            total_number_of_users=models.functions.Coalesce(models.Count("id"), 0)
        )

    @property
    def notifications_details(self):
        return {
            "total_notifications": self.user_notifications.count(),
            "unread_notifications": self.user_notifications.filter(
                is_read=False
            ).count(),
        }


class Certificate(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        CustomUser, related_name="certificates", on_delete=models.CASCADE
    )
    name = models.CharField(max_length=255)
    issued_by = models.CharField(max_length=255)
    issue_date = models.DateField()
    expiration_date = models.DateField(blank=True, null=True)
    certificate_file = models.FileField(
        upload_to="certificates/", blank=True, null=True
    )
    course = models.ForeignKey(
        "wa_courses.Course",
        on_delete=models.CASCADE,
        null=False,
        related_name="certificates",
    )

    def __str__(self):
        return f"{self.name} - {self.user.email}"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["course", "user"], name="unique_user_course_certificate"
            )
        ]


class Badge(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        CustomUser, related_name="badges", on_delete=models.CASCADE
    )
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    awarded_date = models.DateField()

    def __str__(self):
        return f"{self.name} - {self.user.email}"


class VerificationCode(models.Model):
    code = models.CharField(max_length=6, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_used = models.BooleanField(default=False)

    def is_valid(self):
        # Returns True is the code is still valid
        valid = (
            self.created_at >= timezone.now() - timezone.timedelta(hours=1)
            and not self.is_used
        )
        self.is_used = True
        self.save()
        return valid

    @classmethod
    def generate_code(cls):
        # Generates a random 6-character verification code
        code = get_random_string(length=6, allowed_chars="0123456789")
        return cls.objects.create(code=code)


class ContactUs(GenericModel):
    full_name = models.CharField(max_length=255, unique=False)
    email = models.EmailField(max_length=255, unique=False)
    contact_replied = models.BooleanField(default=False)
    message = models.TextField()
    response = models.TextField(null=True)
    replied_by = models.ForeignKey(
        get_user_model(),
        on_delete=models.CASCADE,
        null=True,
        related_name="contact_messages_i_replied",
    )
    response_sent = models.BooleanField(default=False)

    class Meta(GenericModel.Meta):
        abstract = False


class ForgotPasswordOTP(GenericModel):
    user = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="forgot_password_otps"
    )
    otp = models.CharField(max_length=6, unique=False)
    consumed_at = models.DateTimeField(null=True, blank=True)
    objects = ForgotPasswordOTPManager()

    class Meta(GenericModel.Meta):
        abstract = False

    def __str__(self):
        return self.otp


class UserSecurityQuestion(GenericModel):
    user = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="security_questions"
    )
    question = models.CharField(max_length=255)
    answer = models.CharField(max_length=255)

    class Meta(GenericModel.Meta):
        abstract = False
        unique_together = ("user", "question")

    def __str__(self):
        return f"{self.user.email} - {self.question}"


class UserToken(GenericModel):
    """
    Stores tokens tied to users so they can be validated, expired,
    or cancelled (revoked). Useful for password resets, email verification,
    2FA, etc.
    """

    
    user = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="in_tokens"
    )

    token = models.TextField(blank=False)

    purpose = models.CharField(max_length=50, default="password_reset")

    
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    is_cancelled = models.BooleanField(default=False)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    
    objects = UserTokenManager()

    class Meta(GenericModel.Meta):
        abstract = False
        indexes = [
            models.Index(fields=["token"]),
            models.Index(fields=["purpose"]),
            models.Index(fields=["user"]),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.purpose}"

    def cancel(self):
        """Marks the token as cancelled."""
        self.is_cancelled = True
        self.cancelled_at = timezone.now()
        self.save(update_fields=["is_cancelled", "cancelled_at"])

    def is_expired(self):
        """Checks if token has passed its expiry time."""
        if self.expires_at is None:
            return False
        return timezone.now() > self.expires_at

    def is_valid(self):
        """
        Checks token validity:
        - Not cancelled
        - Not expired
        """
        return not self.is_cancelled and not self.is_expired()
