"""Dashboard de cada utilizador (F4-06, Cap. 21, D-56).

Cada utilizador escolhe livremente os seus quadros (ligar/desligar, ordem, nome) e os contadores da grelha;
os valores mostrados ficam sempre limitados aos registos que pode consultar. Guarda-se só a preferência.
"""

from django.conf import settings
from django.db import models
from simple_history.models import HistoricalRecords


class PainelUtilizador(models.Model):
    utilizador = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="painel")
    # [{"chave": "o_meu_dia", "ativo": true, "titulo": ""}] pela ordem apresentada.
    widgets = models.JSONField(default=list, blank=True)
    # Chaves dos contadores da grelha, pela ordem apresentada.
    contadores = models.JSONField(default=list, blank=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    historico = HistoricalRecords()

    class Meta:
        verbose_name = "dashboard do utilizador"
        verbose_name_plural = "dashboards dos utilizadores"

    def __str__(self):
        return f"Dashboard de {self.utilizador}"


class PainelPerfil(models.Model):
    """Disposição de partida do Dashboard para um perfil, definida pelo Administrador. Quem ainda não personalizou
    o seu Dashboard (ou carregou em «Repor o inicial») vê esta disposição."""

    perfil = models.CharField(max_length=20, unique=True)
    widgets = models.JSONField(default=list, blank=True)
    contadores = models.JSONField(default=list, blank=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    atualizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )

    historico = HistoricalRecords()

    class Meta:
        verbose_name = "dashboard de partida do perfil"
        verbose_name_plural = "dashboards de partida dos perfis"

    def __str__(self):
        return f"Dashboard de partida — {self.perfil}"
