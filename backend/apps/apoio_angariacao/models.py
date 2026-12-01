"""Apoio à Angariação — biblioteca (Fase A, D-60).

Os textos são **dados**, editáveis no ecrã por quem tiver permissão (D-60 c, k): guiões, objeções, checklist da
reunião, treino e princípios do método. Cada alteração aumenta a `versao` e fica no histórico; o conteúdo importado
guarda o texto `original` para «Repor original». Nada se apaga: desativa-se.
"""

from django.conf import settings
from django.db import models
from simple_history.models import HistoricalRecords

from apps.configuracao.models import campo_lista, campo_lista_multipla
from apps.core.modelos_base import RegistoBase


class ConteudoBase(RegistoBase):
    # Identificador do conteúdo importado (estável); vazio nos textos novos.
    chave = models.SlugField(max_length=60, null=True, blank=True, unique=True)
    ativo = models.BooleanField(default=True)
    ordem = models.PositiveIntegerField(default=0)
    original = models.JSONField(null=True, blank=True, editable=False, help_text="Texto importado, para repor.")
    responsavel = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="+")  # fmt: skip

    class Meta:
        abstract = True
        ordering = ["ordem", "id"]


class Guiao(ConteudoBase):
    PREFIXO_REFERENCIA = "GUI"

    titulo = models.CharField("título", max_length=200)
    categoria = campo_lista("categorias_guiao")
    origem = campo_lista("origens_conteudo_angariacao")
    fontes = campo_lista_multipla("fontes_formacao")
    quando_usar = models.TextField("quando usar", blank=True)
    passos = models.JSONField(default=list, blank=True, help_text='[{"tipo": "fala"|"nota", "texto": "…"}]')
    texto_carta = models.TextField("texto da carta / mensagem", blank=True)
    se_recusar = models.TextField("se recusar", blank=True)
    pontos_chave = models.JSONField("pontos-chave", default=list, blank=True)
    cuidado = models.TextField(blank=True)
    alternativa_honesta = models.TextField("alternativa honesta", blank=True)

    historico = HistoricalRecords(m2m_fields=[fontes])

    class Meta(ConteudoBase.Meta):
        verbose_name = "guião"
        verbose_name_plural = "guiões"

    def __str__(self):
        return self.titulo


class Objecao(ConteudoBase):
    PREFIXO_REFERENCIA = "OBJ"

    objecao = models.TextField("o que o cliente diz")
    momento = campo_lista("momentos_objecao")
    origem = campo_lista("origens_conteudo_angariacao")
    fontes = campo_lista_multipla("fontes_formacao")
    resposta = models.TextField(blank=True)
    passos = models.JSONField(default=list, blank=True, help_text="Lista de textos.")
    caminhos = models.JSONField("caminhos por causa", default=list, blank=True,
                                help_text='[{"causa": "…", "passos": ["…"]}]')  # fmt: skip
    porque_funciona = models.TextField("porque funciona", blank=True)
    nota = models.TextField(blank=True)
    proximo_passo = models.TextField("próximo passo", blank=True)
    cuidado = models.TextField(blank=True)
    guiao_relacionado = models.ForeignKey(Guiao, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                          verbose_name="guião relacionado")  # fmt: skip

    historico = HistoricalRecords(m2m_fields=[fontes])

    class Meta(ConteudoBase.Meta):
        verbose_name = "objeção"
        verbose_name_plural = "objeções"

    def __str__(self):
        return self.objecao[:80]


class FaseChecklist(ConteudoBase):
    """Fase da reunião de angariação, com os seus itens (a reunião guardará uma fotografia, Fase C)."""

    PREFIXO_REFERENCIA = "CHK"

    nome = models.CharField(max_length=150)
    descricao = models.TextField("descrição", blank=True)
    itens = models.JSONField(default=list, blank=True,
                             help_text='[{"texto": "…", "detalhe": "…", "fonte": "…", "ativo": true}]')  # fmt: skip

    historico = HistoricalRecords()

    class Meta(ConteudoBase.Meta):
        verbose_name = "fase da checklist"
        verbose_name_plural = "fases da checklist"

    def __str__(self):
        return self.nome


class PerguntaTreino(ConteudoBase):
    PREFIXO_REFERENCIA = "TRP"

    situacao = models.TextField("situação")
    opcoes = models.JSONField("opções", default=list)
    certa = models.PositiveSmallIntegerField("opção certa (n.º, a contar de 0)", default=0)
    explicacao = models.TextField("explicação", blank=True)
    fonte = models.CharField(max_length=40, blank=True)

    historico = HistoricalRecords()

    class Meta(ConteudoBase.Meta):
        verbose_name = "pergunta de treino"
        verbose_name_plural = "perguntas de treino"

    def __str__(self):
        return self.situacao[:80]


class SimulacaoTreino(ConteudoBase):
    """Conversa simulada em árvore: nós (fala do proprietário + escolhas) e finais."""

    PREFIXO_REFERENCIA = "TRS"

    titulo = models.CharField("título", max_length=200)
    introducao = models.TextField("introdução", blank=True)
    inicio = models.CharField("nó inicial", max_length=40)
    nos = models.JSONField(default=dict)
    finais = models.JSONField(default=dict)

    historico = HistoricalRecords()

    class Meta(ConteudoBase.Meta):
        verbose_name = "simulação de treino"
        verbose_name_plural = "simulações de treino"

    def __str__(self):
        return self.titulo


class Principio(ConteudoBase):
    PREFIXO_REFERENCIA = "PRI"

    grupo = campo_lista("grupos_principio_angariacao")
    titulo = models.CharField("título", max_length=200)
    texto = models.TextField()
    fontes = campo_lista_multipla("fontes_formacao")

    historico = HistoricalRecords(m2m_fields=[fontes])

    class Meta(ConteudoBase.Meta):
        verbose_name = "princípio"
        verbose_name_plural = "princípios"

    def __str__(self):
        return self.titulo


class SugestaoGuiao(models.Model):
    """Tabela configurável (D-60 d): que guião o CRM sugere, pelo estado da oportunidade e pelo último resultado.
    Vazio = qualquer. O consultor pode sempre escolher outro. Os «não recomendados» nunca entram (D-60 h)."""

    estado = campo_lista("estados_oportunidade", verbose_name="estado da oportunidade")
    ultimo_resultado = campo_lista("resultados_contacto", verbose_name="último resultado")
    com_comprador = models.BooleanField(
        "com comprador compatível", default=False,
        help_text="Só quando se contacta a partir da lista «Proprietários que recusaram» de uma Procura (Fase D).",
    )  # fmt: skip
    guiao = models.ForeignKey(Guiao, on_delete=models.PROTECT, related_name="sugestoes")
    ordem = models.PositiveIntegerField(default=0)
    ativo = models.BooleanField(default=True)

    historico = HistoricalRecords()

    class Meta:
        ordering = ["ordem", "id"]
        verbose_name = "sugestão de guião"
        verbose_name_plural = "sugestões de guião"

    def __str__(self):
        return f"{self.estado or 'Qualquer'} / {self.ultimo_resultado or 'qualquer'} → {self.guiao}"


class RegistoContacto(RegistoBase):
    """Contacto de angariação registado com «Contactar» (Fase B). Liga-se 1:1 à Interação do diário (a Interação
    é a fonte do «quando» e da anulação); guarda o guião e a **versão** usada (D-60 k), o resultado, as objeções e o
    próximo passo."""

    PREFIXO_REFERENCIA = "CNT"

    interacao = models.OneToOneField("core.Interacao", on_delete=models.PROTECT, related_name="registo_angariacao")
    oportunidade = models.ForeignKey("oportunidades.Oportunidade", null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="contactos_angariacao")  # fmt: skip
    entidade = models.ForeignKey("entidades.Entidade", on_delete=models.PROTECT, related_name="contactos_angariacao")
    guiao = models.ForeignKey(Guiao, null=True, blank=True, on_delete=models.PROTECT, related_name="usos")
    guiao_versao = models.PositiveIntegerField("versão do guião", null=True, blank=True)
    nao_recomendado_confirmado = models.BooleanField(default=False)
    resultado = campo_lista("resultados_contacto")
    objecoes = models.ManyToManyField(Objecao, blank=True, related_name="usos")
    causa = models.CharField(max_length=200, blank=True)
    reuniao_em = models.DateTimeField("reunião marcada para", null=True, blank=True)
    proximo_contacto = models.DateField("próximo contacto", null=True, blank=True)
    tarefa = models.ForeignKey("tarefas.Tarefa", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    tarefa_confirmacao = models.ForeignKey("tarefas.Tarefa", null=True, blank=True, on_delete=models.PROTECT,
                                           related_name="+", verbose_name="tarefa «confirmar a reunião»")  # fmt: skip
    compromisso = models.ForeignKey("agenda.Compromisso", null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="+")  # fmt: skip
    nota = models.TextField(blank=True)
    responsavel = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")

    historico = HistoricalRecords(m2m_fields=[objecoes])

    class Meta:
        ordering = ["-criado_em", "-id"]
        verbose_name = "contacto de angariação"
        verbose_name_plural = "contactos de angariação"

    def __str__(self):
        return self.referencia or f"Contacto {self.pk}"


class ReuniaoAngariacao(RegistoBase):
    """Reunião de angariação (Fase C, D-60) ligada à oportunidade. A checklist é uma **fotografia** tirada ao criar:
    mudar a biblioteca depois não altera reuniões passadas (como os participantes das propostas, AT-11)."""

    PREFIXO_REFERENCIA = "REU"

    oportunidade = models.ForeignKey("oportunidades.Oportunidade", on_delete=models.PROTECT,
                                     related_name="reunioes_angariacao")  # fmt: skip
    imovel = models.ForeignKey("imoveis.Imovel", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    data = models.DateTimeField("data e hora")
    # Proprietários e quem decide (o método pede que estejam todos).
    participantes = models.ManyToManyField("entidades.Entidade", blank=True, related_name="+")
    # [{"fase", "descricao", "itens": [{"texto", "detalhe", "feito"}]}]
    checklist = models.JSONField(default=list, blank=True)
    servicos = campo_lista_multipla("servicos_angariacao", verbose_name="serviços apresentados")
    regime_pretendido = campo_lista("regimes_cmi", verbose_name="regime pretendido pelo proprietário")
    objecoes = models.ManyToManyField(Objecao, blank=True, related_name="+", verbose_name="objeções ouvidas")
    causa = models.CharField(max_length=200, blank=True)
    resultado = campo_lista("resultados_reuniao")
    angariacao = models.ForeignKey("angariacoes.Angariacao", null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="+", verbose_name="CMI")  # fmt: skip
    compromisso = models.ForeignKey("agenda.Compromisso", null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="+")  # fmt: skip
    tarefa_confirmacao = models.ForeignKey("tarefas.Tarefa", null=True, blank=True, on_delete=models.PROTECT,
                                           related_name="+", verbose_name="tarefa «confirmar a reunião»")  # fmt: skip
    observacoes = models.TextField("observações", blank=True)
    responsavel = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    partilhada_com = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="+")

    historico = HistoricalRecords(m2m_fields=[participantes, servicos, objecoes])

    class Meta:
        ordering = ["-data", "-id"]
        verbose_name = "reunião de angariação"
        verbose_name_plural = "reuniões de angariação"

    def __str__(self):
        return self.referencia or f"Reunião {self.pk}"
