from django.contrib import admin

from .models import Envio, Remetente


@admin.register(Remetente)
class RemetenteAdmin(admin.ModelAdmin):
    list_display = ["nome", "email", "tipo", "ativo", "verificacao"]


@admin.register(Envio)
class EnvioAdmin(admin.ModelAdmin):
    list_display = ["referencia", "tipo", "estado", "assunto", "responsavel"]
    readonly_fields = [f.name for f in Envio._meta.fields]
