from django.apps import AppConfig


class ApoioAngariacaoConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.apoio_angariacao"
    verbose_name = "Apoio à Angariação"

    def ready(self):
        from django.db.models.signals import post_migrate

        from .importacao import importar_apos_migrar

        post_migrate.connect(importar_apos_migrar, sender=self)
