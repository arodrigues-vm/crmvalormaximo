"""Listas de valores editáveis pelo Administrador, sem programação.

Cada lista tem uma chave estável (usada pelo código) e um nome apresentado.
Os valores nunca são apagados: desativam-se, para preservar os registos que já
os usam (Especificação §37: personalização sem comprometer regras de negócio).
"""

from django.db import models
from simple_history.models import HistoricalRecords


class Lista(models.Model):
    chave = models.SlugField(max_length=60, unique=True)
    nome = models.CharField(max_length=100)
    modulo = models.CharField(max_length=40, help_text="Módulo onde a lista é usada.")
    descricao = models.CharField(max_length=255, blank=True)
    # Quando preenchido, cada valor tem de pertencer a uma destas categorias fixas, das quais
    # dependem regras da aplicação (ex.: operação venda/arrendamento). Formato: [{"valor", "nome"}].
    categorias = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["modulo", "nome"]
        verbose_name = "lista de valores"
        verbose_name_plural = "listas de valores"

    def __str__(self):
        return self.nome


class ValorLista(models.Model):
    lista = models.ForeignKey(Lista, on_delete=models.PROTECT, related_name="valores")
    nome = models.CharField(max_length=100)
    ordem = models.PositiveIntegerField(default=0)
    ativo = models.BooleanField(default=True)
    categoria = models.CharField(max_length=30, blank=True, help_text="Categoria fixa (ver Lista.categorias).")

    class Meta:
        ordering = ["lista", "ordem", "nome"]
        verbose_name = "valor de lista"
        verbose_name_plural = "valores de lista"
        constraints = [models.UniqueConstraint(fields=["lista", "nome"], name="valor_lista_unico")]

    def __str__(self):
        return self.nome


def campo_lista(chave: str, **kwargs):
    """ForeignKey para um valor de uma lista concreta."""
    kwargs.setdefault("null", True)
    kwargs.setdefault("blank", True)
    return models.ForeignKey(
        ValorLista,
        on_delete=models.PROTECT,
        related_name="+",
        limit_choices_to={"lista__chave": chave},
        **kwargs,
    )


def campo_lista_multipla(chave: str, **kwargs):
    kwargs.setdefault("blank", True)
    return models.ManyToManyField(ValorLista, related_name="+", limit_choices_to={"lista__chave": chave}, **kwargs)


class MenuLateral(models.Model):
    """Menu lateral configurado pelo Administrador (D-44): grupos, ordem, nomes e módulos escondidos. Igual para todos
    (cada pessoa só vê o que as permissões deixam). Um só registo; sem registo = menu de origem. Esconder um módulo
    só o tira do menu: não muda permissões.

    `estrutura` = {"grupos": [{"nome": "Comercial", "modulos": ["entidades", ...]}], "ocultos": ["glossario"],
                   "nomes": {"visitas": "Visitas a imóveis"}}
    """

    estrutura = models.JSONField(default=dict)
    atualizado_em = models.DateTimeField(auto_now=True)
    atualizado_por = models.ForeignKey(
        "contas.Utilizador", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )

    historico = HistoricalRecords()

    class Meta:
        verbose_name = "menu lateral"
        verbose_name_plural = "menu lateral"

    def __str__(self):
        return "Menu lateral"


class Disposicao(models.Model):
    """Disposição dos ecrãs de um módulo (D-43): ordem dos separadores, campos de cada separador e a sua
    ordem. Igual para todos os utilizadores; só o Administrador altera. Sem registo = disposição de origem.

    `blocos` = [{"chave": "comercializacao", "titulo": "Comercialização", "campos": ["operacao", ...]}, ...]
    """

    modulo = models.SlugField(max_length=40, unique=True)
    blocos = models.JSONField(default=list)
    # Nomes alterados pelo Administrador (D-44): {chave_do_campo: "novo nome"}. A chave nunca muda.
    rotulos = models.JSONField(default=dict, blank=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    atualizado_por = models.ForeignKey(
        "contas.Utilizador", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )

    historico = HistoricalRecords()

    class Meta:
        verbose_name = "disposição de ecrã"
        verbose_name_plural = "disposições de ecrã"

    def __str__(self):
        return self.modulo


class CampoPersonalizado(models.Model):
    """Campo acrescentado pelo Administrador a um ecrã (D-44), sem alterar a base de dados.

    A `chave` é estável (gerada a partir do nome na criação e nunca muda); o `nome` pode mudar à vontade.
    O tipo e o módulo relacionado não mudam depois de criado (para não invalidar valores já gravados).
    Nunca se apaga um campo com valores: desativa-se (os valores ficam guardados e voltam se o reativar).
    """

    TIPOS = [
        ("texto", "Texto"),
        ("texto_longo", "Texto longo"),
        ("inteiro", "Número inteiro"),
        ("decimal", "Número decimal"),
        ("moeda", "Valor em euros"),
        ("data", "Data"),
        ("email", "Email"),
        ("url", "Link (endereço de site)"),
        ("telefone", "Telefone"),
        ("lista", "Lista suspensa (uma opção)"),
        ("lista_multipla", "Lista suspensa (várias opções)"),
        ("sim_nao", "Sim / Não"),
        ("relacao", "Ligação a um registo de outro módulo"),
        ("relacao_multipla", "Ligação a vários registos de outro módulo"),
        ("calculado", "Calculado (fórmula)"),
    ]

    ecra = models.SlugField(max_length=40, help_text="Ecrã/módulo onde o campo aparece (igual à disposição).")
    chave = models.SlugField(max_length=60)
    nome = models.CharField(max_length=80)
    tipo = models.CharField(max_length=20, choices=TIPOS)
    obrigatorio = models.BooleanField(default=False)
    ajuda = models.CharField(max_length=200, blank=True)
    ativo = models.BooleanField(default=True)
    lista = models.ForeignKey(Lista, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    modulo_relacao = models.SlugField(max_length=40, blank=True)
    # D-67: mostrar como coluna nas listas e usar nos filtros; fórmula dos campos calculados.
    na_lista = models.BooleanField(default=False)
    nos_filtros = models.BooleanField(default=False)
    formula = models.CharField(max_length=500, blank=True)
    formato = models.CharField(max_length=10, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    criado_por = models.ForeignKey("contas.Utilizador", null=True, on_delete=models.PROTECT, related_name="+")

    historico = HistoricalRecords()

    class Meta:
        ordering = ["ecra", "criado_em"]
        verbose_name = "campo personalizado"
        verbose_name_plural = "campos personalizados"
        constraints = [models.UniqueConstraint(fields=["ecra", "chave"], name="campo_personalizado_unico")]

    def __str__(self):
        return f"{self.ecra}: {self.nome}"


class Parametro(models.Model):
    """Parâmetro de funcionamento editável pelo Administrador (ex.: limiares de aviso)."""

    chave = models.SlugField(max_length=60, unique=True)
    nome = models.CharField(max_length=120)
    descricao = models.CharField(max_length=255, blank=True)
    modulo = models.CharField(max_length=40)
    valor = models.JSONField()

    class Meta:
        ordering = ["modulo", "nome"]
        verbose_name = "parâmetro"
        verbose_name_plural = "parâmetros"

    def __str__(self):
        return self.nome


PARAMETROS = {
    # chave: (nome, módulo, descrição, valor inicial)
    "cmi_taxa_iva_omissao": (
        "Taxa de IVA por omissão nos CMI (%)",
        "angariacoes",
        "Taxa de IVA que aparece já preenchida num CMI novo (pode ser mudada em cada CMI). Inicial: 23%.",
        23,
    ),
    "cmi_alertas_dias": (
        "Avisos de expiração do CMI (dias antes do fim)",
        "angariacoes",
        "Limiares de aviso; aprovados inicialmente: 120, 60 e 30 dias.",
        [120, 60, 30],
    ),
    "comissao_reparticao_angariacao": (
        "Repartição da comissão: % do lado da angariação",
        "faturacao",
        "Percentagem da comissão total que o CRM propõe para o lado da angariação (o resto é do lado da venda). "
        "Pode ser mudada em cada comissão.",
        50,
    ),
    "agenda_aviso_compromisso_horas": (
        "Agenda: aviso dos compromissos (horas antes)",
        "agenda",
        "Quanto tempo antes de um compromisso aparece o aviso no sino. Aprovado inicialmente: 24 horas (1 dia).",
        24,
    ),
    "agenda_aviso_visita_minutos": (
        "Agenda: aviso das visitas (minutos antes)",
        "agenda",
        "Quanto tempo antes da hora de entrada de uma visita aparece o aviso (só visitas com hora). "
        "Aprovado inicialmente: 60 minutos.",
        60,
    ),
    "painel_leads_dias": (
        "Dashboard: leads por contactar (dias sem contacto)",
        "dashboard",
        "Uma oportunidade aberta aparece em «Leads por contactar» se não tiver nenhum contacto registado nos "
        "últimos N dias (ou nenhum contacto). Valor inicial: 7 dias.",
        7,
    ),
    "email_limite_empresa_dia": (
        "Emails: limite diário da empresa",
        "comunicacao",
        "Máximo de emails por dia enviados pelo CRM, somando todos. Acima disto, só com autorização. "
        "Valor inicial: 300 (plano gratuito do Brevo).",
        300,
    ),
    "email_limite_empresa_mes": (
        "Emails: limite mensal da empresa",
        "comunicacao",
        "Máximo de emails por mês, somando todos. Acima disto, só com autorização. Valor inicial: 9000.",
        9000,
    ),
    "email_limite_utilizador_dia": (
        "Emails: limite diário de cada utilizador",
        "comunicacao",
        "Máximo por pessoa e por dia (pode haver exceções por pessoa em Configurações → Emails). Valor inicial: 50.",
        50,
    ),
    "email_limite_utilizador_mes": (
        "Emails: limite mensal de cada utilizador",
        "comunicacao",
        "Máximo por pessoa e por mês (pode haver exceções por pessoa). Valor inicial: 1000.",
        1000,
    ),
    "email_limite_fornecedor_dia": (
        "Emails: limite diário do plano Brevo",
        "comunicacao",
        "O limite real do seu plano no Brevo. Nunca é ultrapassado, nem com autorização. Vazio = o plano não tem "
        "limite diário. Plano gratuito: 300.",
        300,
    ),
    "email_limite_fornecedor_mes": (
        "Emails: limite mensal do plano Brevo",
        "comunicacao",
        "O limite mensal real do seu plano no Brevo (ex.: Starter 5000). Nunca é ultrapassado. Vazio = sem limite "
        "mensal (plano gratuito).",
        "",
    ),
    "email_alerta_percentagem": (
        "Emails: aviso de consumo (%)",
        "comunicacao",
        "Quando o uso de um limite chega a esta percentagem, aparece um aviso no Dashboard. Valor inicial: 80%.",
        80,
    ),
    "email_tentativas_max": (
        "Emails: tentativas por destinatário",
        "comunicacao",
        "Quantas vezes, no máximo, se tenta enviar o mesmo email quando o Brevo falha temporariamente.",
        3,
    ),
    "email_rodape_campanhas": (
        "Emails: texto no fim das campanhas",
        "comunicacao",
        "Acrescentado a todas as campanhas (ex.: como deixar de receber). Validar com o responsável de proteção "
        "de dados. Vazio = sem texto.",
        "Se não quiser receber mais comunicações nossas, responda a este email com a palavra «Remover».",
    ),
    "notificacoes_max_dia": (
        "Notificações: máximo por pessoa e por dia (email e telemóvel, cada um)",
        "notificacoes",
        "Proteção contra excesso de mensagens. As do sino não têm limite. Valor inicial: 30.",
        30,
    ),
    "angariacao_dias_recontacto": (
        "Apoio à Angariação: dias até voltar a contactar após recusa",
        "apoio-angariacao",
        "Data proposta para o próximo contacto quando o proprietário recusa (as gravações usam 30 dias). O consultor "
        "pode mudar.",
        30,
    ),
    "angariacao_confirmar_reuniao": (
        "Apoio à Angariação: criar a tarefa «Confirmar reunião» no turno anterior",
        "apoio-angariacao",
        "Quando se marca uma reunião de angariação, o CRM cria uma tarefa para a confirmar por telefone e mensagem no "
        "turno anterior (método das formações).",
        True,
    ),
    "angariacao_hora_tarde": (
        "Apoio à Angariação: hora a partir da qual uma reunião é «de tarde»",
        "apoio-angariacao",
        "Reunião de tarde → confirmar de manhã no próprio dia; reunião de manhã → confirmar na tarde anterior.",
        13,
    ),
    "angariacao_racio_min_reuniao": (
        "Apoio à Angariação: rácio mínimo contacto → reunião (%)",
        "apoio-angariacao",
        "Abaixo deste valor, as estatísticas da angariação mostram um aviso (as formações usam 20 %).",
        20,
    ),
    "angariacao_racio_min_acordo": (
        "Apoio à Angariação: rácio mínimo reunião → acordo (%)",
        "apoio-angariacao",
        "Abaixo deste valor, as estatísticas da angariação mostram um aviso (as formações usam 30 %).",
        30,
    ),
    "angariacao_meta_exclusivos": (
        "Apoio à Angariação: meta de exclusivos residenciais em carteira (por consultor)",
        "apoio-angariacao",
        "Número de CMI exclusivos de imóveis residenciais em vigor que cada consultor deve ter (as formações usam 10).",
        10,
    ),
    "preco_alvo_dias_minimos": (
        "Ferramentas de preço: dias de CMI antes de sugerir um ajuste",
        "apoio-angariacao",
        "Antes destes dias desde o início do CMI, o «alvo de ajuste de preço» diz só que ainda é cedo. 0 = sempre.",
        30,
    ),
    "preco_alvo_visitas_muitas": (
        "Ferramentas de preço: visitas realizadas que contam como «muitas»",
        "apoio-angariacao",
        "A partir deste número de visitas realizadas sem propostas, usa-se a faixa «muitas visitas». De 1 até este "
        "número menos 1 é «poucas visitas».",
        10,
    ),
    "preco_alvo_pct_muitas": (
        "Ferramentas de preço: ajuste sugerido com muitas visitas e nenhuma proposta (%)",
        "apoio-angariacao",
        "Percentagem ou intervalo (ex.: 5 ou 5 a 8). As gravações usam cerca de 5 %. É só uma indicação.",
        "5",
    ),
    "preco_alvo_pct_poucas": (
        "Ferramentas de preço: ajuste sugerido com poucas visitas e nenhuma proposta (%)",
        "apoio-angariacao",
        "Percentagem ou intervalo. As gravações usam 5 a 8 %. É só uma indicação.",
        "5 a 8",
    ),
    "preco_alvo_pct_nenhuma": (
        "Ferramentas de preço: ajuste sugerido sem visitas (%)",
        "apoio-angariacao",
        "Percentagem ou intervalo. As gravações usam 10 a 12 %. É só uma indicação.",
        "10 a 12",
    ),
    "preco_valorizacao_anual": (
        "Ferramentas de preço: valorização anual do mercado (%)",
        "apoio-angariacao",
        "Usada no «tempo até ao valor pedido». Vazio = sem valor: o consultor escreve a taxa em cada cálculo. "
        "Indique a fonte no parâmetro seguinte.",
        "",
    ),
    "preco_valorizacao_fonte": (
        "Ferramentas de preço: fonte da valorização anual",
        "apoio-angariacao",
        "De onde vem a taxa (ex.: INE, índice de preços da habitação, 3.º trimestre). Aparece junto ao cálculo.",
        "",
    ),
    "comparacao_meses": (
        "Relatório para proprietários: meses de vendas usados na comparação",
        "angariacoes",
        "A comparação com imóveis semelhantes conta as vendas (CPCV, escritura ou concluídas) destes últimos meses. "
        "Valor inicial: 24.",
        24,
    ),
    "comparacao_margem_area": (
        "Relatório para proprietários: margem de área dos imóveis semelhantes (%)",
        "angariacoes",
        "Semelhante = mesmo tipo de imóvel e operação, no mesmo concelho, com área bruta privativa até esta "
        "percentagem maior ou menor (decisão de 07/12/2026: 25%).",
        25,
    ),
    "comparacao_minimo": (
        "Relatório para proprietários: mínimo de imóveis para mostrar uma média",
        "angariacoes",
        "Abaixo deste número a média não aparece, para nunca revelar o preço de um imóvel concreto. Mínimo 3.",
        3,
    ),
    "relatorio_titulo": (
        "Relatório para proprietários: título",
        "angariacoes",
        "Título no topo do relatório, na ligação de consulta e no PDF (decisão de 07/12/2026).",
        "Relatório de atividade",
    ),
    "relatorio_recentes": (
        "Relatório para proprietários: registos mais recentes na síntese",
        "angariacoes",
        "Quantos registos de cada lista (marketing, tarefas, visitas…) aparecem na síntese; os restantes ficam nos "
        "anexos. Valor inicial: 5. Com 0 aparecem só os totais e os gráficos.",
        5,
    ),
    "rgpd_anonimizacao_ativa": (
        "Proteção de dados: permitir anonimizar entidades",
        "configuracoes",
        "Só ligar depois de os procedimentos de eliminação/anonimização terem sido validados juridicamente (F5-05). "
        "Mesmo ligado, só o Administrador anonimiza, com confirmação, e nunca quando há obrigação de conservar.",
        False,
    ),
    "mfa_obrigatoria": (
        "Exigir início de sessão em dois passos aos Administradores",
        "contas",
        "Se escolher «Não», os Administradores deixam de ser obrigados a usar o código do telemóvel e podem "
        "desligá-lo na sua conta. Recomendado: «Sim».",
        True,
    ),
}


def parametro(chave: str):
    p = Parametro.objects.filter(chave=chave).values_list("valor", flat=True).first()
    return p if p is not None else PARAMETROS[chave][3]
