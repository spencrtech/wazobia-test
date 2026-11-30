from django.contrib import admin  # noqa
from django.conf import settings

from . import models

# Register your models here.

if settings.DEBUG:
    admin.site.register(models.Payment)
