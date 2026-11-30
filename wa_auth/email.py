from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.core.mail import EmailMultiAlternatives
from .tasks import call_send


def send_message(email_subject, email_body, user_email, html_content):
    from_email = "Wazobia Academy <no-reply@wazobiaacademy.com>"
    to_user_list = [user_email]
    msg = EmailMultiAlternatives(email_subject, email_body, from_email, to_user_list)
    msg.attach_alternative(html_content, "text/html")
    call_send.apply_async(args=(msg,), kwargs={}, serializer="pickle")


def message_to_user(email: str, subject: str, html_template: str, data: dict) -> None:
    # print(content)
    subject = subject
    html_message = render_to_string(html_template, {"data": data})
    text_content = strip_tags(html_message)

    send_message(subject, text_content, email, html_message)
