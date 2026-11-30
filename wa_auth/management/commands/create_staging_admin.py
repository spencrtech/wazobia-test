"""Create an administrator in the isolated staging database."""

import getpass
import os
from hmac import compare_digest

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.db import transaction


class Command(BaseCommand):
    help = "Create a staging administrator, prompting for a password without echoing it."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)

    def handle(self, *args, **options):
        if os.environ.get("STAGING") != "1":
            raise CommandError("This command is available only with STAGING=1.")

        email = options["email"].strip().lower()
        try:
            validate_email(email)
        except ValidationError as exc:
            raise CommandError("Enter a valid email address.") from exc

        User = get_user_model()
        if User.objects.filter(email__iexact=email).exists():
            raise CommandError("An account with this email already exists; no changes made.")

        password = getpass.getpass("Staging admin password: ")
        confirmation = getpass.getpass("Confirm password: ")
        if not compare_digest(password, confirmation):
            raise CommandError("Passwords do not match; no account created.")

        candidate = User(email=email, role="admin", is_admin=True)
        try:
            validate_password(password, user=candidate)
        except ValidationError as exc:
            raise CommandError("Password validation failed: " + "; ".join(exc.messages)) from exc

        with transaction.atomic():
            User.objects.create_superuser(
                email=email,
                password=password,
                role="admin",
                is_admin=True,
                is_student=False,
            )

        self.stdout.write(self.style.SUCCESS(f"Staging admin created: {email}"))
