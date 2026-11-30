import os
import io
import magic
import uuid
from typing import Tuple, IO, ByteString
from threading import Thread
from django.core import mail
from django.conf import settings
from django.template.loader import render_to_string
from django.core.files.base import ContentFile
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _
from PIL import Image


def send_mail(
    to: list | str,
    title,
    body="Empty Template",
    cc=[],
    bcc=[],
    file_data: None | dict[str, str] = None,
    template="",
    files_data=[],
    **context,
):
    """
    Sends mail to an email address

    :param to: The email or list of email to send to.
    :type to: str|list

    :param title: The mail title
    :type title: str

    :param body: the text content
    :type body: str

    :param **context: The context to pass in to mail template renderer
    :type **context: any


    :return: An integer to signify mail statu
    :rtype: int
    """
    text = "Empty Template" if not body else body
    template = render_to_string(template, context=context) if template else "Empty Template"
    mail_obj = mail.EmailMultiAlternatives(
        title,
        body=text,
        to=to if isinstance(to, list) or isinstance(to, tuple) else [to],
        cc=cc,
        bcc=bcc,
        alternatives=[(template, "text/html")],
    )
    if file_data:
        mail_obj.attach(filename=file_data["filename"], content=file_data["data"], mimetype=file_data["mimetype"])
    if files_data:
        for file_data in files_data:
            mail_obj.attach(filename=file_data["filename"], content=file_data["data"], mimetype=file_data["mimetype"])
    return mail_obj.send()


def send_threaded_mail(*args, **kwargs):
    """
    Sends mail to an email address in a threaded context

    :param to: The email or list of email to send to.
    :type to: str|list

    :param title: The mail title
    :type title: str

    :param body: the text content
    :type body: str

    :param **context: The context to pass in to mail template renderer
    :type **context: any


    :return: An integer to signify mail statu
    :rtype: int
    """
    t = Thread(target=send_mail, args=args, kwargs=kwargs)
    t.start()


def validate_video(value):
    if os.name == "nt":
        magic_object = magic.Magic(magic_file="magic", mime=True)
        mime = magic_object.from_buffer(value.file.read(1024))
    else:
        mime = magic.from_buffer(value.file.read(1024), mime=True)
    value.file.seek(0)
    if not mime.startswith("video/"):
        raise ValidationError(_("Invalid Video Type"))


def thumbnail_image(fp: IO[ByteString], size: Tuple[int, int] = (250, 250)) -> ContentFile:
    buffer = io.BytesIO()
    im = Image.open(fp)
    im.thumbnail(size)
    im.save(buffer, format=im.format)
    buffer.seek(0)
    filename = f"{uuid.uuid4().hex}.png"
    return ContentFile(buffer.getvalue(), filename)

def get_db_name():
    db_name = 'default'
    # if instance._state.db is not None:
    #     db_name = instance._state.db
    db_backend = settings.DATABASES[db_name]['ENGINE'].split('.')[-1]
    return db_backend