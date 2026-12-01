"""F5-05 (Cap. 32): regras de conservação por categoria de dados.

**Sem prazos inventados:** os prazos começam vazios. Uma regra só se ativa com a base legal e a fonte da validação
(quem a validou, por exemplo o jurista ou o contabilista). Mesmo ativa, nunca apaga nada sozinha: dá um relatório do
que passou o prazo, para decisão caso a caso.
"""

from django.conf import settings
from django.db import models
from simple_history.models import HistoricalRecords


class RegraConservacao(models.Model):
    chave = models.SlugField(max_length=40, unique=True)
    nome = models.CharField(max_length=120)
    descricao = models.TextField("o que abrange")
    prazo_meses = models.PositiveIntegerField("prazo (meses)", null=True, blank=True)
    base_legal = models.TextField("base legal", blank=True)
    fonte_validacao = models.CharField("validado por / fonte", max_length=200, blank=True)
    ativa = models.BooleanField(default=False)
    validada_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+")  # fmt: skip
    validada_em = models.DateTimeField(null=True, blank=True)
    ordem = models.PositiveSmallIntegerField(default=0)

    historico = HistoricalRecords()

    class Meta:
        ordering = ["ordem", "id"]
        verbose_name = "regra de conservação"
        verbose_name_plural = "regras de conservação"

    def __str__(self):
        return self.nome
