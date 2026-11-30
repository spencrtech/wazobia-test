import datetime
from django.template.loader import render_to_string
from django.core import mail
from django.conf import settings
import jwt
import secrets


def generate_email_token(
    expires: datetime.datetime = None,
    **payloads,
):
    payloads["exp"] = expires or datetime.datetime.now(
        datetime.UTC
    ) + datetime.timedelta(days=1)
    payloads["random"] = secrets.token_hex()
    return jwt.encode(payloads, settings.SECRET_KEY, algorithm="HS512")


def decode_email_token(token):
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=["HS512"])
    except Exception as e:
        return e


def send_staff_creation_email_async(*args, **kwargs):
    from .tasks import send_staff_creation_email_c_async

    send_staff_creation_email_c_async.apply_async(
        args=args, kwargs=kwargs, serializer="pickle"
    )


def send_staff_creation_email(email, bypassed=False, site="", first_name="", last_name=""):
    msg_data = {
        "email": email,
        "first_name": first_name,
        "last_name": last_name,
        "is_staff": True,
        "is_admin": False,
        "is_superuser": False,
        "bypassed_existed_user": bypassed,
    }
    template = render_to_string(
        "admin-dashboard/staff-creation.html",
        context={
            "token": generate_email_token(**msg_data),
            "email": email,
            "role": "Staff",
            "site": site,
        },
    )
    mail.EmailMultiAlternatives(
        "Staff Creation Email From Wazobia Academy",
        body=template,
        to=[email],
        alternatives=[(template, "text/html")],
    ).send()


def send_admin_creation_email_async(*args, **kwargs):
    from .tasks import send_admin_creation_email_c_async

    send_admin_creation_email_c_async.apply_async(
        args=args, kwargs=kwargs, serializer="pickle"
    )


def send_admin_creation_email(email, bypassed=False, site="", first_name="", last_name=""):
    msg_data = {
        "email": email,
        "first_name": first_name,
        "last_name": last_name,
        "is_staff": True,
        "is_admin": True,
        "is_superuser": False,
        "bypassed_existed_user": bypassed,
    }
    template = render_to_string(
        "admin-dashboard/staff-creation.html",
        context={
            "token": generate_email_token(**msg_data),
            "email": email,
            "role": "ADMIN",
            "site": site,
        },
    )
    mail.EmailMultiAlternatives(
        "Admin Creation Email From Wazobia Academy",
        body=template,
        to=[email],
        alternatives=[(template, "text/html")],
    ).send()


def send_superuser_creation_email_async(*args, **kwargs):
    from .tasks import send_superuser_creation_email_c_async

    send_superuser_creation_email_c_async.apply_async(
        args=args, kwargs=kwargs, serializer="pickle"
    )


def send_superuser_creation_email(email, bypassed=False, site="", first_name="", last_name=""):
    msg_data = {
        "email": email,
        "first_name": first_name,
        "last_name": last_name,
        "is_staff": True,
        "is_admin": True,
        "is_superuser": True,
        "bypassed_existed_user": bypassed,
    }
    template = render_to_string(
        "admin-dashboard/staff-creation.html",
        context={
            "token": generate_email_token(**msg_data),
            "email": email,
            "role": "SUPER USER",
            "site": site,
        },
    )
    mail.EmailMultiAlternatives(
        "SuperUser Creation Email From Wazobia Academy",
        body=template,
        to=[email],
        alternatives=[(template, "text/html")],
    ).send()


def send_password(user, password):
    from .tasks import call_send

    template = render_to_string(
        "admin-dashboard/send-password.html",
        context={"password": password, "user": user},
    )
    email = mail.EmailMultiAlternatives(
        "Password",
        body=f"Your Password: {password}",
        to=[user.email],
        alternatives=[(template, "text/html")],
    )
    call_send.apply_async(args=(email,), kwargs={}, serializer="pickle")
