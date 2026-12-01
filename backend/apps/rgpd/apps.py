from django.apps import AppConfig


class RgpdConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.rgpd"
    verbose_name = "Proteção de dados (RGPD)"

    def ready(self):
        from django.db.models.signals import post_migrate

        from .servicos import semear_regras

        post_migrate.connect(semear_regras, sender=self)
