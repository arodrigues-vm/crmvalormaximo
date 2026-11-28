"""Notificações e automações (F4-09, Cap. 24, D-59).

- **Notificação:** um acontecimento para uma pessoa (uma só vez por chave: sem repetições). Aparece no sino e pode
  ainda seguir por email e para o telemóvel/computador (Web Push), conforme as preferências.
- **Entrega:** cada envio externo, com o seu estado: pendente → emitida (aceite pelo serviço) → entregue (só quando
  há prova). Falhas, limites e falta de meio ficam registados. Preparar não é emitir.
- **Automação:** «quando <gatilho> (e <condições>), <ação>», configurada pelo Administrador, ligada ou desligada.
  Cada execução fica registada com uma chave única: o mesmo acontecimento nunca dispara duas vezes.
"""

from django.conf import settings
from django.db import models
from simple_history.models import HistoricalRecords

CANAIS = [("sino", "Sino (no CRM)"), ("email", "Email"), ("push", "Telemóvel / computador")]


class ConfiguracaoNotificacao(models.Model):
    """Valores definidos pelo Administrador para um tipo de notificação."""

    tipo = models.SlugField(max_length=40, unique=True)
    ativo = models.BooleanField(default=True)
    sino = models.BooleanField(default=True)
    email = models.BooleanField(default=False)
    push = models.BooleanField(default=False)
    obrigatorio = models.BooleanField(default=False, help_text="As pessoas não podem mudar.")
    atualizado_em = models.DateTimeField(auto_now=True)

    historico = HistoricalRecords()

    class Meta:
        verbose_name = "configuração de notificação"
        verbose_name_plural = "configurações de notificação"

    def __str__(self):
        return self.tipo


class PreferenciaNotificacao(models.Model):
    utilizador = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    tipo = models.SlugField(max_length=40)
    canal = models.CharField(max_length=10, choices=CANAIS)
    ativo = models.BooleanField()
    atualizado_em = models.DateTimeField(auto_now=True)

    historico = HistoricalRecords()

    class Meta:
        verbose_name = "preferência de notificação"
        verbose_name_plural = "preferências de notificação"
        constraints = [models.UniqueConstraint(fields=["utilizador", "tipo", "canal"], name="preferencia_unica")]

    def __str__(self):
        return f"{self.utilizador} · {self.tipo} · {self.canal}"


class Notificacao(models.Model):
    utilizador = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notificacoes")
    tipo = models.SlugField(max_length=40)
    chave = models.CharField(max_length=120, help_text="Identifica o acontecimento: impede repetições.")
    titulo = models.CharField(max_length=200)
    texto = models.TextField(blank=True)
    caminho = models.CharField(max_length=300, blank=True)
    no_sino = models.BooleanField(default=True)
    criada_em = models.DateTimeField(auto_now_add=True, db_index=True)
    lida_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-criada_em", "-id"]
        verbose_name = "notificação"
        verbose_name_plural = "notificações"
        constraints = [models.UniqueConstraint(fields=["utilizador", "chave"], name="notificacao_unica")]

    def __str__(self):
        return f"{self.utilizador}: {self.titulo}"


class Entrega(models.Model):
    class Estado(models.TextChoices):
        PENDENTE = "pendente", "Por enviar"
        EMITIDA = "emitida", "Emitida (aceite pelo serviço)"
        ENTREGUE = "entregue", "Entregue (confirmado)"
        FALHOU = "falhou", "Falhou"
        SEM_MEIO = "sem_meio", "Sem meio de envio"
        LIMITE = "limite", "Não enviada (limite diário)"

    notificacao = models.ForeignKey(Notificacao, on_delete=models.CASCADE, related_name="entregas")
    canal = models.CharField(max_length=10, choices=CANAIS)
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.PENDENTE, db_index=True)
    tentativas = models.PositiveIntegerField(default=0)
    ultimo_erro = models.TextField(blank=True)
    id_mensagem = models.CharField(max_length=200, blank=True, db_index=True)
    criada_em = models.DateTimeField(auto_now_add=True)
    emitida_em = models.DateTimeField(null=True, blank=True)
    entregue_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-criada_em", "-id"]
        verbose_name = "entrega de notificação"
        verbose_name_plural = "entregas de notificação"
        constraints = [models.UniqueConstraint(fields=["notificacao", "canal"], name="entrega_unica")]

    def __str__(self):
        return f"{self.notificacao} · {self.canal} · {self.estado}"


class SubscricaoPush(models.Model):
    """Autorização dada num aparelho (telemóvel/computador) para receber notificações do CRM."""

    utilizador = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    endpoint = models.URLField(max_length=1000, unique=True)
    p256dh = models.CharField(max_length=200)
    auth = models.CharField(max_length=100)
    aparelho = models.CharField(max_length=200, blank=True)
    ativa = models.BooleanField(default=True)
    criada_em = models.DateTimeField(auto_now_add=True)
    ultima_falha = models.CharField(max_length=300, blank=True)

    class Meta:
        verbose_name = "aparelho com notificações"
        verbose_name_plural = "aparelhos com notificações"

    def __str__(self):
        return f"{self.utilizador} · {self.aparelho}"


class ChavesPush(models.Model):
    """Chaves do servidor para o Web Push (VAPID), criadas automaticamente na primeira utilização quando não estão
    no .env. A privada nunca sai do servidor."""

    privada = models.TextField()
    publica = models.CharField(max_length=200)
    criada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "chaves do Web Push"
        verbose_name_plural = "chaves do Web Push"

    def __str__(self):
        return f"VAPID {self.criada_em:%Y-%m-%d}"


class Automacao(models.Model):
    nome = models.CharField(max_length=150)
    descricao = models.TextField("descrição", blank=True)
    gatilho = models.SlugField(max_length=40)
    condicoes = models.JSONField(default=dict, blank=True)
    acao = models.SlugField(max_length=30)
    parametros = models.JSONField(default=dict, blank=True)
    ativo = models.BooleanField(default=False)
    ativada_em = models.DateTimeField(null=True, blank=True, help_text="Só reage ao que acontecer depois disto.")
    ordem = models.PositiveIntegerField(default=0)
    criado_em = models.DateTimeField(auto_now_add=True)

    historico = HistoricalRecords()

    class Meta:
        ordering = ["ordem", "id"]
        verbose_name = "automação"
        verbose_name_plural = "automações"

    def __str__(self):
        return self.nome


class ExecucaoAutomacao(models.Model):
    class Resultado(models.TextChoices):
        FEITA = "feita", "Feita"
        IGNORADA = "ignorada", "Ignorada"
        FALHOU = "falhou", "Falhou"

    automacao = models.ForeignKey(Automacao, on_delete=models.PROTECT, related_name="execucoes")
    chave = models.CharField(max_length=160)
    modulo = models.CharField(max_length=40)
    objeto_id = models.PositiveBigIntegerField()
    momento = models.DateTimeField(auto_now_add=True, db_index=True)
    resultado = models.CharField(max_length=10, choices=Resultado.choices)
    detalhe = models.TextField(blank=True)
    tarefa = models.ForeignKey("tarefas.Tarefa", null=True, blank=True, on_delete=models.PROTECT, related_name="+")

    class Meta:
        ordering = ["-momento", "-id"]
        verbose_name = "execução de automação"
        verbose_name_plural = "execuções de automações"
        constraints = [models.UniqueConstraint(fields=["automacao", "chave"], name="execucao_unica")]

    def __str__(self):
        return f"{self.automacao} · {self.chave} · {self.resultado}"
