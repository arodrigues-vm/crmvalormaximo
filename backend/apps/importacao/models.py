"""Importação seletiva (F5-01, Cap. 28, D-09/Q08).

Um Lote guarda um ficheiro já lido (as linhas, não o ficheiro), o mapeamento de colunas → campos, os filtros
(categorias, períodos) e o resultado de cada linha. Nada se grava nos módulos sem confirmação expressa; os
duplicados nunca se fundem sozinhos; a importação nunca dá consentimento de marketing.
"""

from django.conf import settings
from django.db import models
from simple_history.models import HistoricalRecords

from apps.core.modelos_base import RegistoBase

DESTINOS = [
    ("entidades", "Entidades"),
    ("imoveis", "Imóveis"),
    ("oportunidades", "Oportunidades de Angariação"),
    ("procuras", "Procuras e Qualificação"),
    ("angariacoes", "Angariações (CMI)"),
    ("visitas", "Visitas"),
    ("propostas", "Propostas"),
]


class Lote(RegistoBase):
    PREFIXO_REFERENCIA = "IMP"

    class Estado(models.TextChoices):
        CARREGADO = "carregado", "Carregado (falta mapear)"
        EM_REVISAO = "em_revisao", "Em revisão (prévia)"
        A_EXECUTAR = "a_executar", "A importar"
        CONCLUIDO = "concluido", "Concluído"
        CANCELADO = "cancelado", "Cancelado"

    destino = models.CharField(max_length=20, choices=DESTINOS)
    nome_ficheiro = models.CharField("ficheiro", max_length=255)
    folhas = models.JSONField(default=list, blank=True)
    folha = models.CharField(max_length=120, blank=True)
    origem_descricao = models.CharField(
        "origem do lote", max_length=200, blank=True, help_text="De onde vêm os dados (ex.: Excel antigo 2019-2024)."
    )
    cabecalhos = models.JSONField(default=list, blank=True)
    mapeamento = models.JSONField(default=dict, blank=True)  # {"<n.º da coluna>": "<campo>"}
    fixos = models.JSONField(default=dict, blank=True)  # {"<campo>": "<texto>"} aplicado a todas as linhas
    filtros = models.JSONField(default=dict, blank=True)  # {"categoria": {...}, "periodo": {...}}
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.CARREGADO, db_index=True)
    validado_ate = models.PositiveIntegerField(default=0)
    executado_ate = models.PositiveIntegerField(default=0)
    total_linhas = models.PositiveIntegerField(default=0)
    resumo = models.JSONField(default=dict, blank=True)
    dados_limpos_em = models.DateTimeField(null=True, blank=True)
    responsavel = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")

    historico = HistoricalRecords(excluded_fields=["validado_ate", "executado_ate"])

    class Meta:
        ordering = ["-criado_em", "-id"]
        verbose_name = "lote de importação"
        verbose_name_plural = "lotes de importação"

    def __str__(self):
        return self.referencia or f"Lote {self.pk}"


class Linha(models.Model):
    class Estado(models.TextChoices):
        PENDENTE = "pendente", "Por validar"
        VALIDA = "valida", "Válida"
        INVALIDA = "invalida", "Com erros"
        DUPLICADO = "duplicado", "Possível duplicado"
        EXCLUIDA = "excluida", "Fora dos filtros"
        CRIADA = "criada", "Criada"
        COMPLETADA = "completada", "Existente completado"
        LIGADA = "ligada", "Ligada a um existente"
        IGNORADA = "ignorada", "Ignorada"
        REJEITADA = "rejeitada", "Rejeitada"

    class Decisao(models.TextChoices):
        CRIAR = "criar", "Criar mesmo assim"
        IGNORAR = "ignorar", "Não importar"
        LIGAR = "ligar", "Usar o existente (sem alterar)"
        COMPLETAR = "completar", "Completar o existente (só campos vazios)"

    lote = models.ForeignKey(Lote, on_delete=models.CASCADE, related_name="linhas")
    numero = models.PositiveIntegerField("n.º da linha no ficheiro")
    dados = models.JSONField(default=list, blank=True)  # valores das colunas, como texto
    chave_externa = models.CharField("id externo", max_length=120, blank=True, db_index=True)
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.PENDENTE, db_index=True)
    erros = models.JSONField(default=list, blank=True)
    avisos = models.JSONField(default=list, blank=True)
    duplicados = models.JSONField(default=list, blank=True)  # [{"id", "referencia", "nome", "motivos"}]
    decisao = models.CharField(max_length=10, choices=Decisao.choices, blank=True)
    existente_id = models.PositiveBigIntegerField(null=True, blank=True)  # para «ligar»/«completar»
    registo_id = models.PositiveBigIntegerField(null=True, blank=True)
    registo_referencia = models.CharField(max_length=20, blank=True)

    class Meta:
        ordering = ["lote", "numero"]
        constraints = [models.UniqueConstraint(fields=["lote", "numero"], name="linha_importacao_unica")]

    def __str__(self):
        return f"{self.lote} — linha {self.numero}"


class ModeloMapeamento(models.Model):
    """Mapeamento guardado para reutilizar (ex.: «Contactos do Outlook»): por nome de coluna, não por posição."""

    nome = models.CharField(max_length=120)
    destino = models.CharField(max_length=20, choices=DESTINOS)
    mapeamento = models.JSONField(default=dict)  # {"<nome da coluna>": "<campo>"}
    fixos = models.JSONField(default=dict, blank=True)
    criado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+")
    criado_em = models.DateTimeField(auto_now_add=True)

    historico = HistoricalRecords()

    class Meta:
        ordering = ["destino", "nome"]
        constraints = [models.UniqueConstraint(fields=["destino", "nome"], name="modelo_mapeamento_unico")]

    def __str__(self):
        return self.nome
