from django.apps import AppConfig


class WaCoursesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "wa_courses"

    def ready(self):
        from wa_courses import signals  # noqa
