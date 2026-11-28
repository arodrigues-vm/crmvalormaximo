"""Modelos de relatório guardados (F4-08, D-58). Guardam só a definição (colunas, filtros, ordem): os dados são
sempre calculados no momento, com as permissões de quem abre o relatório."""

from django.conf import settings
from django.db import models
from simple_history.models import HistoricalRecords


class ModeloRelatorio(models.Model):
    nome = models.CharField(max_length=120)
    descricao = models.CharField("descrição", max_length=255, blank=True)
    ecra = models.SlugField(max_length=40, help_text="Módulo do relatório (igual ao ecrã).")
    colunas = models.JSONField(default=list)
    filtros = models.JSONField(default=dict, blank=True)
    ordem = models.JSONField(default=list, blank=True)
    responsavel = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    todos = models.BooleanField("partilhado com todos", default=False)
    partilhada_com = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="+")
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    historico = HistoricalRecords(m2m_fields=[partilhada_com])

    class Meta:
        ordering = ["nome", "id"]
        verbose_name = "modelo de relatório"
        verbose_name_plural = "modelos de relatório"

    def __str__(self):
        return self.nome
