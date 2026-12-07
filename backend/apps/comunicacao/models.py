"""Comunicação: emails pelo Brevo, remetentes autorizados e limites internos (F4-07, Cap. 22, D-08, V03, D-57).

- **Remetentes:** um central (da empresa) e individuais (um por consultor), criados e desativados só pelo
  Administrador. Em modo real, só se envia de remetentes confirmados pelo fornecedor.
- **Envios:** cada envio (EML-) é individual (uma entidade) ou campanha (as inscrições ativas de um plano de
  Marketing de Entidades). Cada destinatário tem o seu estado: preparado → submetido → aceite → entregue (ou
  falhou / excluído). «Preparado» nunca é «enviado»; só o fornecedor confirma o aceite e a entrega.
- **Limites:** por dia e por mês, para a empresa e para cada utilizador. Exceder um limite interno exige
  autorização de quem tem a permissão «aprovar» (por omissão, só o Administrador). O limite do fornecedor nunca
  é ultrapassado, mesmo com autorização.
"""

from django.conf import settings
from django.db import models
from simple_history.models import HistoricalRecords

from apps.core.modelos_base import RegistoBase


class Remetente(models.Model):
    class Tipo(models.TextChoices):
        CENTRAL = "central", "Central (da empresa)"
        INDIVIDUAL = "individual", "Individual (de um consultor)"

    class Verificacao(models.TextChoices):
        POR_VERIFICAR = "por_verificar", "Por verificar"
        VERIFICADO = "verificado", "Confirmado pelo Brevo"
        NAO_VERIFICADO = "nao_verificado", "Não confirmado pelo Brevo"

    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    nome = models.CharField("nome apresentado", max_length=100)
    email = models.EmailField(unique=True)
    responder_para = models.EmailField("responder para", blank=True)
    utilizador = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="remetentes",
        help_text="Dono do remetente individual.",
    )  # fmt: skip
    todos = models.BooleanField("todos podem usar", default=False, help_text="Só no remetente central.")
    autorizados = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="+")
    ativo = models.BooleanField(default=True)
    verificacao = models.CharField(max_length=15, choices=Verificacao.choices, default=Verificacao.POR_VERIFICAR)
    verificado_em = models.DateTimeField(null=True, blank=True)
    detalhe_verificacao = models.CharField(max_length=255, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    historico = HistoricalRecords(m2m_fields=[autorizados])

    class Meta:
        ordering = ["tipo", "nome", "id"]
        verbose_name = "remetente"
        verbose_name_plural = "remetentes"

    def __str__(self):
        return f"{self.nome} <{self.email}>"

    def pode_usar(self, u) -> bool:
        if not self.ativo or not u.is_active:
            return False
        if self.tipo == self.Tipo.INDIVIDUAL:
            return self.utilizador_id == u.pk
        return self.todos or self.autorizados.filter(pk=u.pk).exists()


class LimiteUtilizador(models.Model):
    """Exceção ao limite geral por utilizador (vazio = usa o valor geral dos Parâmetros)."""

    utilizador = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="limite_email")
    dia = models.PositiveIntegerField("por dia", null=True, blank=True)
    mes = models.PositiveIntegerField("por mês", null=True, blank=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    historico = HistoricalRecords()

    class Meta:
        verbose_name = "limite de emails de um utilizador"
        verbose_name_plural = "limites de emails por utilizador"

    def __str__(self):
        return f"{self.utilizador}: {self.dia}/{self.mes}"


class Envio(RegistoBase):
    PREFIXO_REFERENCIA = "EML"

    class Tipo(models.TextChoices):
        INDIVIDUAL = "individual", "Individual"
        CAMPANHA = "campanha", "Campanha"

    class Estado(models.TextChoices):
        PREPARADO = "preparado", "Preparado (ainda não enviado)"
        AGUARDA = "aguarda_autorizacao", "À espera de autorização"
        AUTORIZADO = "autorizado", "Autorizado a exceder o limite"
        EM_ENVIO = "em_envio", "A enviar"
        SUBMETIDO = "submetido", "Submetido ao fornecedor"
        CANCELADO = "cancelado", "Cancelado"

    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PREPARADO)
    remetente = models.ForeignKey(Remetente, on_delete=models.PROTECT, related_name="envios")
    assunto = models.CharField(max_length=200)
    corpo = models.TextField(help_text="Texto simples; {nome} é trocado pelo nome do destinatário.")
    entidade = models.ForeignKey(
        "entidades.Entidade", null=True, blank=True, on_delete=models.PROTECT, related_name="emails"
    )
    plano = models.ForeignKey(
        "marketing_entidades.PlanoEntidades", null=True, blank=True, on_delete=models.PROTECT, related_name="envios"
    )
    fundamento = models.CharField(max_length=30, blank=True, help_text="Fundamento RGPD no momento da preparação.")
    # D-72: relatório para os proprietários enviado por este email (o PDF vai em anexo).
    relatorio = models.ForeignKey(
        "angariacoes.RelatorioEnviado", null=True, blank=True, on_delete=models.PROTECT, related_name="envios"
    )
    modo = models.CharField(max_length=10, blank=True, help_text="simulacao ou brevo, no momento do envio.")

    # Autorização para exceder um limite interno.
    motivo_pedido = models.TextField(blank=True)
    pedido_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    pedido_em = models.DateTimeField(null=True, blank=True)
    autorizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    autorizado_em = models.DateTimeField(null=True, blank=True)
    autorizado_n = models.PositiveIntegerField(null=True, blank=True, help_text="Destinatários autorizados.")
    motivo_decisao = models.TextField(blank=True)

    submetido_em = models.DateTimeField(null=True, blank=True)
    submetido_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    motivo_cancelamento = models.TextField(blank=True)

    responsavel = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    partilhada_com = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="+")

    historico = HistoricalRecords()

    class Meta:
        ordering = ["-criado_em", "-id"]
        verbose_name = "envio de email"
        verbose_name_plural = "envios de email"

    def __str__(self):
        return self.referencia or self.assunto


class Destinatario(models.Model):
    class Estado(models.TextChoices):
        PREPARADO = "preparado", "Preparado"
        EXCLUIDO = "excluido", "Excluído"
        SUBMETIDO = "submetido", "Submetido (sem resposta do fornecedor)"
        ACEITE = "aceite", "Aceite pelo fornecedor"
        ENTREGUE = "entregue", "Entregue"
        FALHOU = "falhou", "Falhou"

    envio = models.ForeignKey(Envio, on_delete=models.PROTECT, related_name="destinatarios")
    entidade = models.ForeignKey("entidades.Entidade", on_delete=models.PROTECT, related_name="+")
    email = models.EmailField()
    nome = models.CharField(max_length=200)
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.PREPARADO)
    motivo_exclusao = models.CharField(max_length=200, blank=True)
    # Conta para os limites (submetido e não recusado pelo fornecedor).
    contabilizado = models.BooleanField(default=False)
    id_mensagem = models.CharField(max_length=200, blank=True, db_index=True)
    tentativas = models.PositiveIntegerField(default=0)
    ultimo_erro = models.TextField(blank=True)
    submetido_em = models.DateTimeField(null=True, blank=True, db_index=True)
    aceite_em = models.DateTimeField(null=True, blank=True)
    entregue_em = models.DateTimeField(null=True, blank=True)
    aberto_em = models.DateTimeField(null=True, blank=True, help_text="Abertura (informativa, não é entrega).")
    falhou_em = models.DateTimeField(null=True, blank=True)

    historico = HistoricalRecords()

    class Meta:
        ordering = ["envio", "nome", "id"]
        verbose_name = "destinatário"
        verbose_name_plural = "destinatários"
        constraints = [models.UniqueConstraint(fields=["envio", "entidade"], name="destinatario_unico_por_envio")]

    def __str__(self):
        return f"{self.envio} → {self.email}"


class Tentativa(models.Model):
    """Registo de cada pedido ao fornecedor (só se acrescenta; nunca se altera)."""

    destinatario = models.ForeignKey(Destinatario, on_delete=models.PROTECT, related_name="registo_tentativas")
    momento = models.DateTimeField(auto_now_add=True)
    modo = models.CharField(max_length=10)
    sucesso = models.BooleanField()
    detalhe = models.TextField(blank=True)

    class Meta:
        ordering = ["momento", "id"]
        verbose_name = "tentativa de envio"
        verbose_name_plural = "tentativas de envio"

    def __str__(self):
        return f"{self.destinatario} · {'ok' if self.sucesso else 'erro'}"


class EventoFornecedor(models.Model):
    """Aviso recebido do Brevo (entregue, devolvido, aberto…). Guardado tal como chegou."""

    recebido_em = models.DateTimeField(auto_now_add=True)
    evento = models.CharField(max_length=40)
    id_mensagem = models.CharField(max_length=200, blank=True, db_index=True)
    destinatario = models.ForeignKey(
        Destinatario, null=True, blank=True, on_delete=models.PROTECT, related_name="eventos"
    )
    dados = models.JSONField(default=dict)

    class Meta:
        ordering = ["-recebido_em", "-id"]
        verbose_name = "aviso do fornecedor"
        verbose_name_plural = "avisos do fornecedor"

    def __str__(self):
        return f"{self.evento} {self.id_mensagem}"


class ModeloMensagem(models.Model):
    """Mensagem-modelo para o WhatsApp (F4-08, D-58), configurada pelo Administrador. Não se apaga: desativa-se.

    Marcadores: {nome} (primeiro nome ou designação), {nome_completo} e {consultor} (quem envia)."""

    class Canal(models.TextChoices):
        WHATSAPP = "whatsapp", "WhatsApp"

    canal = models.CharField(max_length=10, choices=Canal.choices, default=Canal.WHATSAPP)
    nome = models.CharField(max_length=100)
    texto = models.TextField()
    ativo = models.BooleanField(default=True)
    ordem = models.PositiveIntegerField(default=0)
    criado_em = models.DateTimeField(auto_now_add=True)

    historico = HistoricalRecords()

    class Meta:
        ordering = ["canal", "ordem", "nome", "id"]
        verbose_name = "mensagem-modelo"
        verbose_name_plural = "mensagens-modelo"

    def __str__(self):
        return self.nome
