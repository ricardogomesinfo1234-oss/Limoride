from django.apps import AppConfig


class OjekConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'Ojek'

    def ready(self):
        from . import signals  # noqa: F401  Web Push automátiku
