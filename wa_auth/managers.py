from django.utils import timezone
from dateutil.relativedelta import relativedelta
from django.db import models
from django.contrib.auth.base_user import BaseUserManager
from django.utils.translation import gettext_lazy as _


class CustomUserManager(BaseUserManager):
    def get_queryset(self):
        return super().get_queryset().prefetch_related("course_registrations")

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError(_("The Email Must Be Set"))
        email = self.normalize_email(email)

        user = self.model(email=email, **extra_fields)

        user.set_password(password)
        user.save()
        role = self.get_or_create_user_role(name=user.role)
        user.user_roles.add(role)
        user.save()
        return user

    def create_user(self, email, password, **extra_fields):
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_student", True)
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        extra_fields.setdefault("is_admin", False)
        user = self._create_user(email, password, **extra_fields)
        return user

    def create_superuser(self, email, password, **extra_fields):
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", "Admin")

        if extra_fields.get("is_staff") is not True:
            raise ValueError(_("Superuser must have is_staff=True."))
        if extra_fields.get("is_superuser") is not True:
            raise ValueError(_("Superuser must have is_superuser=True."))
        user = self._create_user(email, password, **extra_fields)
        return user

    def get_or_create_user_role(self, name="student"):
        role = {"student": "student", "admin": "admin"}
        from wa_auth.models import UserRole

        user_role = UserRole.objects.get_or_create(name=role.get(name, "student"))[0]
        return user_role


class ForgotPasswordOTPManager(models.Manager):
    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .annotate(
                expired=models.lookups.GreaterThanOrEqual(
                    timezone.now() - relativedelta(minutes=5), models.F("created_at")
                )
            )
        )


class UserTokenQuerySet(models.QuerySet):
    def active(self):
        """Tokens that are not cancelled and not expired."""
        now = timezone.now()
        return self.filter(is_cancelled=False).filter(
            models.Q(expires_at__isnull=True) | models.Q(expires_at__gt=now)
        )

    def expired(self):
        now = timezone.now()
        return self.filter(expires_at__isnull=False, expires_at__lte=now)

    def cancelled(self):
        return self.filter(is_cancelled=True)

    def for_user(self, user):
        return self.filter(user=user)

    def for_purpose(self, purpose):
        return self.filter(purpose=purpose)

    def cleanup(self):
        """
        Delete tokens that are either cancelled or expired.
        Returns count of deleted rows.
        """
        now = timezone.now()
        return self.filter(
            models.Q(is_cancelled=True) | models.Q(expires_at__lte=now)
        ).delete()


class UserTokenManager(models.Manager):
    """Manager exposing queryset utility methods at model level."""

    def get_queryset(self):
        return UserTokenQuerySet(self.model, using=self._db)

    def active(self):
        return self.get_queryset().active()

    def expired(self):
        return self.get_queryset().expired()

    def cancelled(self):
        return self.get_queryset().cancelled()

    def for_user(self, user):
        return self.get_queryset().for_user(user)

    def for_purpose(self, purpose):
        return self.get_queryset().for_purpose(purpose)

    def cleanup(self):
        return self.get_queryset().cleanup()
