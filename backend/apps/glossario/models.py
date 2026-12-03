"""Glossário (Q10, F2-05, D-64): termos e descrições da empresa, pesquisáveis, com campos acrescentados e
disposição configuráveis."""

from django.conf import settings
from django.db import models
from simple_history.models import HistoricalRecords

from apps.configuracao.models import campo_lista
from apps.core.modelos_base import RegistoBase


class Termo(RegistoBase):
    PREFIXO_REFERENCIA = "GLO"

    termo = models.CharField(max_length=150)
    categoria = campo_lista("categorias_glossario", verbose_name="categoria")
    descricao = models.TextField("descrição", blank=True)
    observacoes = models.TextField(blank=True)

    responsavel = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    partilhada_com = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="+")

    historico = HistoricalRecords()

    class Meta:
        ordering = ["termo", "id"]
        verbose_name = "termo do glossário"
        verbose_name_plural = "glossário"
        indexes = [models.Index(fields=["termo"])]

    def __str__(self):
        return self.termo
