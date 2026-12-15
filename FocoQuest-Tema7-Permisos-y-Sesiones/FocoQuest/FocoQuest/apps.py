from django.apps import AppConfig


class FocoquestConfig(AppConfig):
    name = 'FocoQuest'

    def ready(self):
        # Importamos las señales para que Django las registre al arrancar.
        from . import signals  # noqa: F401
