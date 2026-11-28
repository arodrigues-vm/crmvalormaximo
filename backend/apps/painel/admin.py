from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import PainelUtilizador


@admin.register(PainelUtilizador)
class PainelUtilizadorAdmin(SimpleHistoryAdmin):
    list_display = ("utilizador", "atualizado_em")
