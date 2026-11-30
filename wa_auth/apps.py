from django.apps import AppConfig


class MainConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "wa_auth"

    def ready(self):
        from . import signals  # noqa

        return super().ready()
