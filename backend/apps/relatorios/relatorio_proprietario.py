"""Relatório da angariação para os proprietários (D-70): o que foi feito pelo imóvel num período.

Decisão do proprietário (06/12/2026): os interessados aparecem com o **nome completo**, mas **nunca** com contactos
(telefone, email, NIF, morada); as propostas aparecem com o valor; o consultor escolhe o período, as secções e
pode escrever uma mensagem. Os dados lêem-se sempre da origem (nada é copiado nem gravado), e o documento não
mostra observações internas, comissões nem a avaliação (ACM).

`dados()` monta tudo em estruturas simples (testáveis); `gerar()` desenha o PDF a partir delas.
"""

import io
from dataclasses import dataclass, field
from datetime import date
from xml.sax.saxutils import escape

from django.db.models import Q
from django.utils import timezone

from apps.localizacao.morada import texto_localizacao
from apps.procuras.correspondencias import local_do_imovel

from .ficheiros import LOGOTIPO, _texto

SECCOES = {
    "imovel": "O imóvel",
    "contrato": "O contrato e o consultor",
    "resumo": "Resumo",
    "graficos": "Gráficos da atividade",
    "comparacao": "Comparação com imóveis semelhantes",
    "marketing": "Ações de marketing realizadas",
    "proximas": "Próximas ações de marketing",
    "tarefas": "Outras tarefas",
    "contactos": "Contactos gerados",
    "visitas": "Visitas",
    "opiniao": "Opinião dos visitantes",
    "propostas": "Propostas recebidas",
}
# D-73: secções da síntese (1.ª página); as restantes, e as listas completas, vão para os anexos.
SINTESE = ("resumo", "graficos", "comparacao", "marketing", "proximas", "tarefas", "visitas", "propostas")
LISTAS_DESTAQUE = ("marketing", "proximas", "tarefas", "visitas", "propostas")
EXTENSOES = {"completo": "Síntese e anexos", "sintese": "Só a síntese (1.ª página)"}
# Quadros do Resumo (D-73): o consultor escolhe quais aparecem, a ordem e a cor de fundo.
QUADROS = {
    "dias_no_mercado": "Dias no mercado",
    "contactos": "Contactos gerados",
    "mantem_interesse": "Mantêm interesse",
    "visitas": "Visitas realizadas",
    "propostas": "Propostas",
    "melhor_proposta": "Melhor proposta",
    "marketing": "Ações de marketing",
    "proximas": "Próximas ações de marketing",
    "preco": "Preço atual",
}
QUADROS_PADRAO = [
    ("dias_no_mercado", "marinho"), ("contactos", "azul"), ("visitas", "verde"), ("propostas", "dourado"),
    ("mantem_interesse", "verde_claro"), ("melhor_proposta", "dourado_claro"), ("marketing", "azul_claro"),
    ("preco", "branco"),
]  # fmt: skip
# Cartões da «Atividade em destaque» (D-74): o consultor escolhe quais aparecem, a ordem e a cor de fundo.
DESTAQUES = {
    "marketing": "Ações de marketing realizadas",
    "proximas": "Próximas ações de marketing",
    "tarefas": "Outras tarefas",
    "visitas": "Visitas",
    "propostas": "Propostas recebidas",
}
DESTAQUES_PADRAO = [
    ("marketing", "azul_claro"), ("proximas", "dourado_claro"), ("visitas", "verde_claro"), ("propostas", "branco"),
    ("tarefas", "branco"),
]  # fmt: skip
# Cor real de cada categoria da lista «Cores dos quadros do relatório»: (fundo, texto). Contraste ≥ 4,5:1.
CORES = {
    "marinho": ("#0b1f3a", "#ffffff"), "azul": ("#2f6bbf", "#ffffff"), "verde": ("#0f7a60", "#ffffff"),
    "dourado": ("#8f6a0e", "#ffffff"), "bordeaux": ("#9b2c3a", "#ffffff"), "roxo": ("#5b4a9e", "#ffffff"),
    "cinzento": ("#4b5563", "#ffffff"), "azul_claro": ("#e6eefa", "#0b1f3a"), "verde_claro": ("#e2f3ee", "#0b3d30"),
    "dourado_claro": ("#fbf1da", "#5a420a"), "rosa_claro": ("#fbe7ea", "#6b1d28"), "branco": ("#ffffff", "#0b1f3a"),
}  # fmt: skip
MAX_GRUPOS = 5
MAX_MENSAGEM = 3000
MAX_PROXIMAS = 15
CRITERIOS = [
    ("av_localizacao", "Localização"), ("av_infraestruturas", "Infraestruturas"), ("av_construcao", "Construção"),
    ("av_acabamentos", "Acabamentos"), ("av_areas", "Áreas"), ("av_planta", "Planta"), ("av_vista", "Vista"),
    ("av_estacionamento", "Estacionamento"), ("av_preco", "Preço"),
]  # fmt: skip


@dataclass
class Contacto:
    nome: str
    primeiro: date
    origem: str = "Própria"
    partilha: bool = False
    visitas: int = 0
    proposta: bool = False
    interesse: str = "—"  # Sim / Não / —
    grau: str = ""
    chave: int = 0


@dataclass
class Relatorio:
    angariacao: object
    de: date
    ate: date
    seccoes: list
    mensagem: str = ""
    imovel: list = field(default_factory=list)  # [(rótulo, valor)]
    contrato: list = field(default_factory=list)
    resumo: list = field(default_factory=list)
    marketing: list = field(default_factory=list)  # [(data, título)]
    proximas: list = field(default_factory=list)  # [(prazo, título)]
    tarefas: list = field(default_factory=list)  # [(prazo, título, estado)]
    contactos: list = field(default_factory=list)  # [Contacto]
    visitas: list = field(default_factory=list)  # [dict]
    propostas: list = field(default_factory=list)  # [dict]
    # Para o ecrã (D-71): números do resumo, atividade mês a mês, funil e opinião média.
    indicadores: dict = field(default_factory=dict)
    mensal: list = field(default_factory=list)
    funil: list = field(default_factory=list)
    opiniao_media: list = field(default_factory=list)
    compraria: dict = field(default_factory=dict)
    preco: object = None
    comparacao: dict = field(default_factory=dict)
    # D-73: apresentação (quadros, cores, extensão), quadros já calculados e agrupamentos das listas.
    apresentacao: dict = field(default_factory=dict)
    quadros: list = field(default_factory=list)
    destaques: list = field(default_factory=list)
    grupos: dict = field(default_factory=dict)
    recentes: int = 5
    titulo: str = "Relatório de atividade"


def _d(m):
    """Data civil (Lisboa) de um momento ou data."""
    if m is None:
        return None
    return timezone.localtime(m).date() if hasattr(m, "hour") else m


def _no_periodo(d, de, ate):
    return d is not None and de <= d <= ate


def _cores():
    """{id do valor: categoria} da lista «Cores dos quadros do relatório» (também os desativados, para os relatórios
    já configurados continuarem iguais)."""
    from apps.configuracao.models import ValorLista

    return dict(ValorLista.objects.filter(lista__chave="cores_relatorio").values_list("pk", "categoria"))


def apresentacao_padrao() -> dict:
    from apps.configuracao.models import ValorLista

    por_cat = {}
    for pk, cat in (
        ValorLista.objects.filter(lista__chave="cores_relatorio", ativo=True).order_by("ordem", "id").values_list(
            "pk", "categoria")
    ):  # fmt: skip
        por_cat.setdefault(cat, pk)
    return {
        "quadros": [{"chave": k, "cor": por_cat.get(c)} for k, c in QUADROS_PADRAO],
        "destaques": [{"chave": k, "cor": por_cat.get(c)} for k, c in DESTAQUES_PADRAO],
        "extensao": "completo",
    }


def _blocos(lista, catalogo, cores, nome) -> list:
    """Valida uma lista de blocos [{chave, cor}] por ordem (só os visíveis), sem repetidos, cor da lista."""
    if not isinstance(lista, list) or len(lista) > len(catalogo):
        raise ValueError(f"Lista de {nome} inválida.")
    vistos, saida = set(), []
    for q in lista:
        chave = q.get("chave") if isinstance(q, dict) else None
        if chave not in catalogo or chave in vistos:
            raise ValueError(f"{nome.capitalize()}: elemento desconhecido ou repetido.")
        cor = q.get("cor")
        if cor is not None and (not isinstance(cor, int) or isinstance(cor, bool) or cor not in cores):
            raise ValueError("Escolha a cor na lista «Cores dos quadros do relatório».")
        vistos.add(chave)
        saida.append({"chave": chave, "cor": cor})
    return saida


def normalizar_apresentacao(entrada) -> dict:
    """Valida a apresentação escolhida pelo consultor (D-73, D-74): quadros do Resumo e cartões da «Atividade em
    destaque» (por ordem, só os visíveis, cada um com a cor da lista configurável) e a extensão do PDF/impressão.
    Levanta ValueError com a mensagem."""
    if entrada in (None, ""):
        return apresentacao_padrao()
    if not isinstance(entrada, dict):
        raise ValueError("Apresentação inválida.")
    padrao = apresentacao_padrao()
    extensao = entrada.get("extensao", "completo")
    if extensao not in EXTENSOES:
        raise ValueError("Escolha uma extensão válida.")
    cores = _cores()
    quadros = _blocos(entrada.get("quadros", padrao["quadros"]), QUADROS, cores, "quadros")
    destaques = _blocos(entrada.get("destaques", padrao["destaques"]), DESTAQUES, cores, "destaques")
    return {"quadros": quadros, "destaques": destaques, "extensao": extensao}


def _inteiro(n):
    return "—" if n is None else f"{n:,}".replace(",", "\u00a0")


def _euros(v):
    from decimal import ROUND_HALF_UP, Decimal

    if v is None:
        return "—"
    return _inteiro(int(Decimal(v).quantize(Decimal(1), rounding=ROUND_HALF_UP))) + "\u00a0€"


def _quadros(r) -> list:
    """Os quadros do Resumo, já com o valor, o pormenor e as cores (D-73)."""
    i = r.indicadores
    pct = i.get("melhor_proposta_pct")
    textos = {
        "dias_no_mercado": (_inteiro(i.get("dias_no_mercado")), ""),
        "contactos": (_inteiro(i["contactos"]), f"{i['proprios']} da nossa agência · {i['partilha']} de parceiras"),
        "mantem_interesse": (_inteiro(i["mantem_interesse"]), "dos contactos gerados"),
        "visitas": (_inteiro(i["visitas_realizadas"]),
                    f"{i['visitas_agendadas']} agendadas" if i.get("visitas_agendadas") else ""),
        "propostas": (_inteiro(i["propostas"]),
                      f"melhor: {_euros(i['melhor_proposta'])}" if i.get("melhor_proposta") else ""),
        "melhor_proposta": (_euros(i.get("melhor_proposta")),
                            f"{pct.replace('.', ',')}% do preço pedido" if pct else ""),
        "marketing": (_inteiro(i["marketing_realizadas"]),
                      f"{i['marketing_previstas_feitas']} de {i['marketing_previstas']} previstas"
                      if i["marketing_previstas"] else ""),
        "proximas": (_inteiro(len(r.proximas)), "já planeadas"),
        "preco": (_euros(i.get("preco")), ""),
    }  # fmt: skip
    cores = _cores()
    saida = []
    for q in r.apresentacao["quadros"]:
        fundo, texto = CORES.get(cores.get(q["cor"]) or "branco", CORES["branco"])
        valor, detalhe = textos[q["chave"]]
        saida.append({"chave": q["chave"], "nome": QUADROS[q["chave"]], "valor": valor, "detalhe": detalhe,
                      "cor": q["cor"], "fundo": fundo, "texto": texto})  # fmt: skip
    return saida


MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
         "novembro", "dezembro"]  # fmt: skip


def _por_mes(datas) -> list:
    """Totais por mês, pela ordem do calendário (próximas ações: quando vão acontecer)."""
    contagem = {}
    for d in datas:
        if d:
            contagem[(d.year, d.month)] = contagem.get((d.year, d.month), 0) + 1
    return [{"nome": f"{MESES[m - 1]} {a}", "total": n} for (a, m), n in sorted(contagem.items())]


def _destaques(r) -> list:
    """Os cartões da «Atividade em destaque», por ordem, com as cores (D-74)."""
    cores = _cores()
    saida = []
    for q in r.apresentacao.get("destaques", []):
        fundo, texto = CORES.get(cores.get(q["cor"]) or "branco", CORES["branco"])
        saida.append({"chave": q["chave"], "nome": DESTAQUES[q["chave"]], "cor": q["cor"], "fundo": fundo,
                      "texto": texto})  # fmt: skip
    return saida


def _agrupar(nomes) -> list:
    """Totais por nome (sem distinguir maiúsculas nem espaços), do maior para o menor; acima de MAX_GRUPOS, o resto
    junta-se em «Outras» (D-73: agrupar em vez de listar)."""
    contagem, rotulo = {}, {}
    for n in nomes:
        k = " ".join(str(n or "—").split()).casefold()
        contagem[k] = contagem.get(k, 0) + 1
        rotulo.setdefault(k, " ".join(str(n or "—").split()))
    ordem = sorted(contagem, key=lambda k: (-contagem[k], rotulo[k]))
    grupos = [{"nome": rotulo[k], "total": contagem[k]} for k in ordem[:MAX_GRUPOS]]
    resto = sum(contagem[k] for k in ordem[MAX_GRUPOS:])
    if resto:
        grupos.append({"nome": "Outras", "total": resto})
    return grupos


def _origem(agente):
    """(texto, é partilha?) do lado do comprador: agente de outra agência = partilha."""
    if agente is None or not agente.agencia_id:
        return "Própria", False
    ag = agente.agencia
    if ag.tipo_id and ag.tipo.categoria == "propria":
        return "Própria", False
    return f"Partilha — {ag.nome}", True


def dados(angariacao, de: date, ate: date, seccoes, mensagem="", anonimo=False, apresentacao=None) -> Relatorio:
    """`anonimo=True` troca os nomes dos interessados por «Interessado 1», «Interessado 2»… (pela ordem do
    primeiro contacto), iguais em todas as secções (D-71)."""
    from apps.propostas.models import Proposta
    from apps.tarefas.models import Tarefa
    from apps.visitas.models import Interesse, Visita

    from .catalogo import colunas
    from .ficha_imovel import CARACTERISTICAS, _valor

    im = angariacao.imovel
    hoje = timezone.localdate()
    from apps.configuracao.models import parametro

    r = Relatorio(angariacao, de, ate, [s for s in SECCOES if s in seccoes], (mensagem or "").strip())
    r.apresentacao = normalizar_apresentacao(apresentacao)
    r.titulo = str(parametro("relatorio_titulo") or "Relatório de atividade")
    r.recentes = int(parametro("relatorio_recentes"))

    # O imóvel
    nomes = {k: c.nome for k, c in colunas("imoveis").items()}
    designacao = " ".join(x for x in [getattr(im.tipo, "nome", ""), getattr(im.tipologia, "nome", "")] if x)
    local = " · ".join(x for x in [im.localidade, texto_localizacao(im.concelho, im.freguesia)] if x)
    r.imovel = [("Imóvel", designacao or "—"), ("Referência", im.referencia or "—"), ("Localização", local or "—")]
    if im.preco is not None:
        r.imovel.append(("Preço atual", _texto(im.preco, "moeda")))
    for k in CARACTERISTICAS:
        v = _valor(im, k)
        if v is not None:
            r.imovel.append((nomes.get(k, k), v))

    # O contrato e o consultor
    c = angariacao
    cons = c.responsavel
    r.contrato = [
        ("Contrato", " · ".join(x for x in [c.referencia, c.numero_contrato] if x)),
        ("Tipo", getattr(c.operacao, "nome", "") or "—"),
        ("Regime", getattr(c.regime, "nome", "") or "—"),
        ("Início", c.data_inicio.strftime("%d/%m/%Y") if c.data_inicio else "—"),
        ("Fim", c.data_fim_vigente.strftime("%d/%m/%Y") if c.data_fim_vigente else "—"),
        ("Consultor", " · ".join(x for x in [cons.nome, cons.email, cons.telefone] if x)),
    ]

    # Tarefas do plano de marketing (todos os ciclos desta angariação) e outras tarefas do imóvel/contrato.
    mk = (
        Tarefa.objects.ativos()
        .filter(plano__angariacao=c, incluida=True)
        .exclude(estado__categoria__in=("cancelada", "substituida"))
        .select_related("estado")
    )
    for t in mk.order_by("concluida_em", "prazo", "id"):
        cat = t.estado.categoria if t.estado_id else None
        if cat == "concluida" and _no_periodo(_d(t.concluida_em), de, ate):
            r.marketing.append((_d(t.concluida_em), t.titulo))
        elif cat != "concluida" and t.prazo and t.prazo >= hoje and len(r.proximas) < MAX_PROXIMAS:
            r.proximas.append((t.prazo, t.titulo))
    r.proximas.sort(key=lambda x: x[0])
    outras = (
        Tarefa.objects.ativos()
        .filter(plano__isnull=True)
        .filter(Q(origem_modulo="angariacoes", origem_id=c.pk) | Q(origem_modulo="imoveis", origem_id=im.pk))
        .exclude(estado__categoria__in=("cancelada", "substituida"))
        .select_related("estado")
        .order_by("prazo", "id")
    )
    for t in outras:
        feita = _d(t.concluida_em)
        if _no_periodo(feita, de, ate) or _no_periodo(t.prazo, de, ate) or (not feita and t.prazo and t.prazo > ate):
            r.tarefas.append((feita or t.prazo, t.titulo, t.estado.nome if t.estado_id else "—"))

    # Contactos: quem mostrou interesse, visitou ou fez proposta para o imóvel (um por pessoa).
    interesses = Interesse.objects.ativos().filter(imovel=im).select_related("entidade", "estado", "grau")
    visitas = (
        Visita.objects.ativos()
        .filter(imovel=im)
        .select_related(
            "entidade", "estado", "compraria", "agente_comprador__agencia__tipo", *[k for k, _ in CRITERIOS]
        )
        .order_by("data", "hora_entrada", "id")
    )
    propostas = (
        Proposta.objects.ativos()
        .filter(imovel=im)
        .select_related("entidade", "estado", "agente_comprador__agencia__tipo")
        .prefetch_related("rondas")
    )
    pessoas: dict[int, Contacto] = {}
    agendadas = 0

    def chave_de(o):
        """Ficha em Entidades ou, para o cliente da Rede/externo (D-77), o nome escrito."""
        return o.entidade_id if o.entidade_id else f"fora:{(o.cliente_nome or '').strip().lower()}"

    def nome_de(o):
        return o.entidade.nome_completo if o.entidade_id else o.cliente_nome

    def pessoa(o, quando, agente=None):
        chave = chave_de(o)
        k = pessoas.get(chave)
        if k is None:
            k = pessoas[chave] = Contacto(nome_de(o), quando)
            k.chave = chave
        k.primeiro = min(k.primeiro, quando)
        texto, partilha = _origem(agente)
        if partilha and not k.partilha:
            k.origem, k.partilha = texto, True
        return k

    for i in interesses:
        k = pessoa(i, _d(i.criado_em))
        if i.estado_id:
            k.interesse = "Sim" if i.estado.categoria == "ativo" else "Não"
        k.grau = i.grau.nome if i.grau_id else ""
    for v in visitas:
        k = pessoa(v, v.data, v.agente_comprador)
        realizada = v.estado_id and v.estado.categoria == "realizada"
        if v.estado_id and v.estado.categoria in ("agendada", "confirmada") and v.data >= hoje:
            agendadas += 1
        if realizada:
            k.visitas += 1
        if _no_periodo(v.data, de, ate):
            r.visitas.append({
                "data": v.data, "nome": nome_de(v), "entidade": chave_de(v),
                "estado": v.estado.nome if v.estado_id else "—",
                "estado_cat": v.estado.categoria if v.estado_id else None,
                "compraria": v.compraria.nome if v.compraria_id else "",
                "avaliacao": [(n, getattr(v, a).nome) for a, n in CRITERIOS if getattr(v, f"{a}_id")],
                "notas": {n: getattr(v, f"{a}_id") for a, n in CRITERIOS if getattr(v, f"{a}_id")},
                "compraria_cat": v.compraria.nome if v.compraria_id else "",
                "mais": v.mais_gostou, "menos": v.menos_gostou, "realizada": bool(realizada),
            })  # fmt: skip
    for p in propostas:
        rondas = sorted(p.rondas.all(), key=lambda x: x.numero)
        inicio = rondas[0].data if rondas else _d(p.criado_em)
        k = pessoa(p, inicio, p.agente_comprador)
        k.proposta = True
        if p.estado_id and p.estado.categoria == "negociacao" and k.interesse != "Sim":
            k.interesse = "Sim"
        ultima = rondas[-1] if rondas else None
        if _no_periodo(inicio, de, ate) or any(_no_periodo(x.data, de, ate) for x in rondas):
            r.propostas.append({
                "data": inicio, "nome": nome_de(p), "entidade": chave_de(p),
                "estado": p.estado.nome if p.estado_id else "—",
                "estado_categoria": p.estado.categoria if p.estado_id else None,
                "valor": _texto(ultima.valor, "moeda") if ultima else "—",
                "valor_num": ultima.valor if ultima else None,
                "ultima": (f"{ultima.designacao} ({ultima.get_autor_display().lower()}), {ultima.data:%d/%m/%Y}"
                           if ultima else ""),
                "rondas": len(rondas),
            })  # fmt: skip
    r.contactos = sorted((k for k in pessoas.values() if _no_periodo(k.primeiro, de, ate)), key=lambda k: k.primeiro)
    r.propostas.sort(key=lambda x: x["data"])

    realizadas = [v for v in r.visitas if v["realizada"]]
    _extras(r, c, im, mk, realizadas, hoje)
    r.indicadores["visitas_agendadas"] = agendadas
    if "comparacao" in r.seccoes:
        r.comparacao = comparacao(im, c, hoje)
    if anonimo:
        _anonimizar(r)
    r.quadros = _quadros(r)
    r.destaques = _destaques(r)
    r.grupos = {
        "marketing": _agrupar(t for _, t in r.marketing),
        "proximas": _por_mes(d for d, _ in r.proximas),
        "tarefas": _agrupar(e for _, _, e in r.tarefas),
        "visitas": _agrupar(v["estado"] for v in r.visitas),
        "propostas": _agrupar(p["estado"] for p in r.propostas),
    }
    r.resumo = [
        ("Contactos gerados", len(r.contactos)),
        ("… da nossa agência", sum(1 for k in r.contactos if not k.partilha)),
        ("… de agências parceiras (partilha)", sum(1 for k in r.contactos if k.partilha)),
        ("Mantêm interesse", sum(1 for k in r.contactos if k.interesse == "Sim")),
        ("Visitas realizadas", len(realizadas)),
        ("Propostas recebidas", len(r.propostas)),
        ("Ações de marketing realizadas", len(r.marketing)),
    ]
    return r


def _meses(de: date, ate: date, maximo=24):
    """Meses (AAAA-MM) do período; com mais de `maximo`, só os últimos."""
    saida, a, m = [], de.year, de.month
    while (a, m) <= (ate.year, ate.month):
        saida.append(f"{a:04d}-{m:02d}")
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)
    return saida[-maximo:]


def _extras(r, c, im, mk, realizadas, hoje):
    """Indicadores, atividade mês a mês, funil e opinião média para o ecrã (D-71). Valores em falta ficam None
    (desconhecido), nunca zero."""
    from apps.configuracao.models import ValorLista

    r.preco = im.preco
    contactos = r.contactos
    valores = [p["valor_num"] for p in r.propostas if p["valor_num"] is not None]
    melhor = max(valores) if valores else None
    previstas = [t for t in mk if t.prazo and r.de <= t.prazo <= r.ate]
    feitas_prev = [t for t in previstas if t.estado_id and t.estado.categoria == "concluida"]
    r.indicadores = {
        "dias_no_mercado": (hoje - c.data_inicio).days if c.data_inicio and c.data_inicio <= hoje else None,
        "preco": str(im.preco) if im.preco is not None else None,
        "contactos": len(contactos),
        "proprios": sum(1 for k in contactos if not k.partilha),
        "partilha": sum(1 for k in contactos if k.partilha),
        "mantem_interesse": sum(1 for k in contactos if k.interesse == "Sim"),
        "visitas_realizadas": len(realizadas),
        "propostas": len(r.propostas),
        "melhor_proposta": str(melhor) if melhor is not None else None,
        "melhor_proposta_pct": (str(round(melhor / im.preco * 100, 1)) if melhor is not None and im.preco else None),
        "marketing_realizadas": len(r.marketing),
        "marketing_previstas": len(previstas),
        "marketing_previstas_feitas": len(feitas_prev),
    }
    meses = {m: {"mes": m, "contactos": 0, "visitas": 0, "propostas": 0, "marketing": 0} for m in _meses(r.de, r.ate)}

    def soma(d, chave):
        m = meses.get(f"{d:%Y-%m}") if d else None
        if m:
            m[chave] += 1

    for k in contactos:
        soma(k.primeiro, "contactos")
    for v in realizadas:
        soma(v["data"], "visitas")
    for p in r.propostas:
        soma(p["data"], "propostas")
    for d, _ in r.marketing:
        soma(d, "marketing")
    r.mensal = list(meses.values())
    r.funil = [
        ("Contactos", len(contactos)),
        ("Visitaram", sum(1 for k in contactos if k.visitas)),
        ("Fizeram proposta", sum(1 for k in contactos if k.proposta)),
        ("Mantêm interesse", sum(1 for k in contactos if k.interesse == "Sim")),
    ]
    # Opinião: posição de cada valor na lista configurável «Avaliações da visita» (1 = pior … N = melhor).
    escala = list(ValorLista.objects.filter(lista__chave="avaliacoes_visita").order_by("ordem", "id"))
    pos = {x.pk: i + 1 for i, x in enumerate(escala)}
    for _, nome in CRITERIOS:
        notas = [pos[v["notas"][nome]] for v in realizadas if nome in v["notas"] and v["notas"][nome] in pos]
        if notas:
            media = sum(notas) / len(notas)
            r.opiniao_media.append({"criterio": nome, "media": round(media, 1), "respostas": len(notas)})
    r.opiniao_escala = [x.nome for x in escala]
    sim = sum(1 for v in realizadas if v["compraria_cat"].lower() == "sim")
    nao = sum(1 for v in realizadas if v["compraria_cat"].lower() in ("não", "nao"))
    r.compraria = {"sim": sim, "nao": nao, "sem_resposta": len(realizadas) - sim - nao}


def _mediana(valores):
    from statistics import median

    return median(valores) if valores else None


def _m2(preco, area):
    return preco / area if preco is not None and area else None


def comparacao(im, cmi, hoje) -> dict:
    """Comparação com imóveis semelhantes do próprio CRM (D-72). Semelhante = mesmo tipo de imóvel e operação, no
    mesmo concelho, com área bruta privativa até ±`comparacao_margem_area` % (decisão de 07/12/2026). Só valores
    típicos (mediana) de grupos com pelo menos `comparacao_minimo` imóveis: nunca o preço de um imóvel concreto.
    Usa todos os imóveis do CRM (são números agregados, sem identificar ninguém)."""
    from datetime import timedelta
    from decimal import Decimal

    from apps.angariacoes.models import Angariacao
    from apps.configuracao.models import parametro
    from apps.imoveis.models import Imovel
    from apps.transacoes.models import Transacao

    minimo = max(3, int(parametro("comparacao_minimo")))
    meses = int(parametro("comparacao_meses"))
    margem = Decimal(int(parametro("comparacao_margem_area"))) / 100
    concelho = local_do_imovel(im)[0]
    if not im.tipo_id or concelho is None:
        return {"disponivel": False,
                "motivo": "Para comparar, o imóvel precisa de ter o tipo e o concelho preenchidos."}  # fmt: skip
    area = im.area_bruta_privativa
    qs = (
        Imovel.objects.ativos()
        .exclude(pk=im.pk)
        .filter(tipo_id=im.tipo_id)
        .filter(Q(concelho=concelho) | Q(concelho__isnull=True, freguesia__concelho=concelho))
    )
    criterios = [im.tipo.nome]
    if im.operacao_id:
        qs = qs.filter(operacao__categoria=im.operacao.categoria) if im.operacao.categoria else qs
        criterios.append(im.operacao.nome)
    criterios.append(f"concelho de {concelho.nome}")
    if area:
        lo, hi = area * (1 - margem), area * (1 + margem)
        qs = qs.filter(area_bruta_privativa__gte=lo, area_bruta_privativa__lte=hi)
        criterios.append(f"área entre {lo:.0f} e {hi:.0f} m²")
    ids = list(qs.values_list("pk", flat=True))

    vendas = Transacao.objects.ativos().filter(imovel_id__in=ids, estado__categoria__in=("cpcv", "escritura",
                                                                                      "concluida"))  # fmt: skip
    # À venda agora: imóveis semelhantes com um contrato em vigor hoje e ainda sem venda.
    em_vigor = (
        Angariacao.objects.ativos()
        .filter(
            imovel_id__in=ids, situacao=Angariacao.Situacao.EM_CURSO, data_inicio__lte=hoje, data_fim_vigente__gte=hoje
        )
        .exclude(imovel_id__in=vendas.values("imovel_id"))
    )
    a_venda = Imovel.objects.filter(pk__in=em_vigor.values("imovel_id"))
    precos = [x.preco for x in a_venda if x.preco is not None]
    por_m2 = [v for v in (_m2(x.preco, x.area_bruta_privativa) for x in a_venda) if v is not None]
    dias_mercado = [(hoje - a.data_inicio).days for a in em_vigor]

    # Vendidos nos últimos meses: transações com CPCV, escritura ou concluídas.
    desde = hoje - timedelta(days=round(meses * 30.44))
    vendidos = []
    for t in vendas.select_related("imovel", "angariacao"):
        acordo = t.data_cpcv or t.data_escritura
        if acordo is None or not (desde <= acordo <= hoje):
            continue
        a = t.angariacao
        if a is None or not a.data_inicio:
            a = (Angariacao.objects.ativos().filter(imovel_id=t.imovel_id, data_inicio__lte=acordo)
                 .order_by("-data_inicio").first())  # fmt: skip
        dias = (acordo - a.data_inicio).days if a and a.data_inicio else None
        vendidos.append({"valor": t.valor, "m2": _m2(t.valor, t.imovel.area_bruta_privativa), "dias": dias})

    def tipico(valores, casas=0):
        if len(valores) < minimo:
            return None
        v = _mediana(valores)
        return str(Decimal(v).quantize(Decimal(1) if casas == 0 else Decimal("0.01")))

    def tipico_dias(valores):
        return round(_mediana(valores)) if len(valores) >= minimo else None

    v_m2 = [v["m2"] for v in vendidos if v["m2"] is not None]
    v_dias = [v["dias"] for v in vendidos if v["dias"] is not None]
    este_m2 = _m2(im.preco, area)
    return {
        "disponivel": True,
        "criterios": " · ".join(criterios),
        "minimo": minimo,
        "meses": meses,
        "este": {
            "preco": str(im.preco) if im.preco is not None else None,
            "preco_m2": str(Decimal(este_m2).quantize(Decimal(1))) if este_m2 is not None else None,
            "dias": (hoje - cmi.data_inicio).days if cmi.data_inicio and cmi.data_inicio <= hoje else None,
        },
        "a_venda": {"n": a_venda.count(), "preco": tipico(precos), "preco_m2": tipico(por_m2),
                    "dias": tipico_dias(dias_mercado)},
        "vendidos": {"n": len(vendidos), "preco": tipico([v["valor"] for v in vendidos]), "preco_m2": tipico(v_m2),
                     "dias": tipico_dias(v_dias)},
    }  # fmt: skip


def _anonimizar(r):
    nomes = {}
    for k in sorted(r.contactos, key=lambda x: x.primeiro):
        nomes[k.chave] = f"Interessado {len(nomes) + 1}"
    for v in [*r.visitas, *r.propostas]:
        if v["entidade"] not in nomes:
            nomes[v["entidade"]] = f"Interessado {len(nomes) + 1}"
    for k in r.contactos:
        k.nome = nomes[k.chave]
    for v in [*r.visitas, *r.propostas]:
        v["nome"] = nomes[v["entidade"]]


def para_json(r: Relatorio) -> dict:
    """O relatório em JSON para o ecrã (D-71)."""
    a, im = r.angariacao, r.angariacao.imovel
    return {
        "de": r.de, "ate": r.ate, "seccoes": r.seccoes, "nome_relatorio": r.titulo, "apresentacao": r.apresentacao,
        "quadros": r.quadros, "destaques": r.destaques, "grupos": r.grupos, "recentes": r.recentes,
        "titulo": {
            "designacao": dict(r.imovel).get("Imóvel", ""), "local": dict(r.imovel).get("Localização", ""),
            "referencia_imovel": im.referencia, "referencia_cmi": a.referencia,
            "proprietarios": [i.entidade.nome_completo
                              for i in a.intervenientes.select_related("entidade").order_by("ordem")],
            "tem_fotografia": bool(im.fotografia),
            "imovel_id": im.pk,
        },
        "imovel": [{"rotulo": n, "valor": v} for n, v in r.imovel],
        "contrato": [{"rotulo": n, "valor": v} for n, v in r.contrato],
        "indicadores": r.indicadores,
        "mensal": r.mensal,
        "funil": [{"etapa": n, "total": v} for n, v in r.funil],
        "opiniao_media": r.opiniao_media,
        "opiniao_escala": getattr(r, "opiniao_escala", []),
        "compraria": r.compraria,
        "comparacao": r.comparacao or None,
        "marketing": [{"data": d, "titulo": t} for d, t in r.marketing],
        "proximas": [{"data": d, "titulo": t} for d, t in r.proximas],
        "tarefas": [{"data": d, "titulo": t, "estado": e} for d, t, e in r.tarefas],
        "contactos": [
            {"nome": k.nome, "origem": k.origem, "partilha": k.partilha, "primeiro": k.primeiro,
             "visitas": k.visitas, "proposta": k.proposta, "interesse": k.interesse, "grau": k.grau}
            for k in r.contactos
        ],
        "visitas": [
            {"data": v["data"], "nome": v["nome"], "estado": v["estado"], "compraria": v["compraria"],
             "realizada": v["realizada"], "avaliacao": [{"criterio": n, "valor": x} for n, x in v["avaliacao"]],
             "mais": v["mais"], "menos": v["menos"]}
            for v in r.visitas
        ],
        "propostas": [
            {"data": p["data"], "nome": p["nome"], "estado": p["estado"], "estado_categoria": p["estado_categoria"],
             "valor": str(p["valor_num"]) if p["valor_num"] is not None else None, "ultima": p["ultima"],
             "rondas": p["rondas"]}
            for p in r.propostas
        ],
    }  # fmt: skip


SERIES = ("#2f6bbf", "#c08a12", "#0f8a6c")
FUNDO_CABECALHO = "#000e29"  # o mesmo azul do fundo do logótipo


def gerar(r: Relatorio) -> bytes:
    """PDF do relatório (D-73): 1.ª parte «síntese» (Resumo com quadros coloridos, gráficos, comparação e os
    destaques de cada lista: totais agrupados e os registos mais recentes); depois, com a extensão «completo», os
    anexos com os registos todos."""
    from reportlab.graphics.shapes import Drawing, Rect, String
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        Image,
        KeepTogether,
        PageBreak,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )  # fmt: skip

    cor = colors.HexColor
    azul, dourado, cinza, suave = cor("#0B1F3A"), cor("#9A7B2F"), cor("#E3E7ED"), cor("#5B6676")
    base = ParagraphStyle("b", fontName="Helvetica", fontSize=9, leading=12, textColor=cor("#1d2939"))
    peq = ParagraphStyle("p", parent=base, fontSize=8, leading=10.5, textColor=suave)
    neg = ParagraphStyle("n", parent=base, fontName="Helvetica-Bold")
    sub = ParagraphStyle("s", parent=base, fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=azul,
                         spaceBefore=12, spaceAfter=5)  # fmt: skip
    largura = A4[0] - 24 * mm
    e = []

    def P(t, estilo=base):  # noqa: N802
        return Paragraph(escape(str(t if t not in (None, "") else "—")).replace("\n", "<br/>"), estilo)

    def titulo(texto, anexo=False):
        return [Paragraph(escape(texto), sub)]

    def tabela(cabecalho, linhas, larguras):
        t = Table([[P(c, neg) for c in cabecalho], *[[P(x) for x in ln] for ln in linhas]],
                  colWidths=[largura * f for f in larguras], repeatRows=1)  # fmt: skip
        t.setStyle(TableStyle([
            ("LINEBELOW", (0, 0), (-1, -1), 0.25, cinza), ("LINEBELOW", (0, 0), (-1, 0), 0.8, azul),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, cor("#F7F8FA")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))  # fmt: skip
        return t

    def pares(lista):
        linhas = [[P(n, peq), P(v, neg)] for n, v in lista]
        metade = (len(linhas) + 1) // 2
        esq, dir_ = linhas[:metade], linhas[metade:]
        dados_ = [a + (dir_[i] if i < len(dir_) else ["", ""]) for i, a in enumerate(esq)]
        t = Table(dados_, colWidths=[largura * f for f in (0.2, 0.3, 0.2, 0.3)])
        t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.25, cinza), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return t

    def barras(linhas, w, cor_barra=SERIES[0], maximo=None, pista_cor="#EEF1F5", tinta="#1d2939"):
        """Barras horizontais: [(nome, valor, texto)]."""
        alt = 15
        d = Drawing(w, alt * max(len(linhas), 1))
        topo = max([maximo or 0, *[v for _, v, _ in linhas]]) or 1
        rot = w * 0.45
        for n, (nome, valor, texto) in enumerate(linhas):
            y = d.height - (n + 1) * alt + 4
            caber = max(int((rot - 6) / 3.7), 8)  # Helvetica 7,5 pt: ~3,7 pt por letra
            nome = nome if len(nome) <= caber else nome[: caber - 1] + "…"
            d.add(String(0, y + 1, nome, fontName="Helvetica", fontSize=7.5, fillColor=cor(tinta)))
            pista = w - rot - 30
            d.add(Rect(rot, y, pista, 7, rx=3.5, ry=3.5, fillColor=cor(pista_cor), strokeColor=None))
            if valor:
                d.add(Rect(rot, y, max(pista * valor / topo, 4), 7, rx=3.5, ry=3.5, fillColor=cor(cor_barra),
                           strokeColor=None))  # fmt: skip
            d.add(String(w, y + 1, texto, fontName="Helvetica-Bold", fontSize=7.5, textAnchor="end",
                         fillColor=cor(tinta)))  # fmt: skip
        return d

    def colunas(meses, w, h=110):
        """Atividade mês a mês: contactos, visitas e propostas em colunas lado a lado."""
        d = Drawing(w, h)
        chaves = (("contactos", "Contactos"), ("visitas", "Visitas"), ("propostas", "Propostas"))
        topo = max([1, *[m[k] for m in meses for k, _ in chaves]])
        base_y, alto = 16, h - 34
        x = 0
        for n, (_, nome) in enumerate(chaves):
            d.add(Rect(x, h - 8, 6, 6, fillColor=cor(SERIES[n]), strokeColor=None))
            d.add(String(x + 9, h - 7.5, nome, fontName="Helvetica", fontSize=7))
            x += 60
        for k in range(4):
            y = base_y + alto * k / 3
            d.add(Rect(0, y, w, 0.3, fillColor=cinza, strokeColor=None))
        passo = w / max(len(meses), 1)
        larg = min(7, passo / 4)
        meses_pt = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
        for i, m in enumerate(meses):
            x0 = i * passo + (passo - 3 * larg - 2) / 2
            for n, (k, _) in enumerate(chaves):
                if m[k]:
                    d.add(Rect(x0 + n * (larg + 1), base_y, larg, alto * m[k] / topo, fillColor=cor(SERIES[n]),
                               strokeColor=None))  # fmt: skip
            if len(meses) <= 12 or i % 2 == 0:
                a, mm_ = m["mes"].split("-")
                d.add(String(i * passo + passo / 2, 4, f"{meses_pt[int(mm_) - 1]} {a[2:]}", fontName="Helvetica",
                             fontSize=6.5, textAnchor="middle", fillColor=suave))  # fmt: skip
        return d

    def lado_a_lado(esq, dir_):
        t = Table([[esq, dir_]], colWidths=[largura / 2, largura / 2])
        t.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (0, -1), 10),
                    ("RIGHTPADDING", (1, 0), (1, -1), 0),
                ]
            )
        )
        return t

    def cartao(conteudo):
        t = Table([[conteudo]], colWidths=[largura])
        t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, cinza), ("LEFTPADDING", (0, 0), (-1, -1), 9),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 7),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))  # fmt: skip
        return t

    a, im = r.angariacao, r.angariacao.imovel
    meia = largura / 2 - 6

    # Cabeçalho: faixa azul com o logótipo, o título, o imóvel e os proprietários (sem datas, D-73).
    proprietarios = [i.entidade.nome_completo for i in a.intervenientes.select_related("entidade").order_by("ordem")]
    branco = ParagraphStyle("w", parent=base, textColor=colors.white, fontSize=9)
    linhas_cab = [Paragraph(escape(r.titulo), ParagraphStyle("t", parent=branco, fontName="Helvetica-Bold",
                                                            fontSize=19, leading=23))]  # fmt: skip
    imovel = dict(r.imovel)
    detalhe = " · ".join(x for x in [imovel.get("Imóvel"), imovel.get("Localização"), im.referencia] if x and x != "—")
    linhas_cab.append(Paragraph(escape(detalhe), ParagraphStyle("d", parent=branco, textColor=cor("#E9D9A8"))))
    if proprietarios:
        linhas_cab.append(Paragraph("Para: " + escape(", ".join(proprietarios)), branco))
    logo = Image(str(LOGOTIPO), width=30 * mm, height=23.7 * mm) if LOGOTIPO.exists() else ""
    foto = ""
    if im.fotografia_miniatura:
        try:
            with im.fotografia_miniatura.open("rb") as f:
                foto = Image(io.BytesIO(f.read()), width=34 * mm, height=25 * mm)
        except Exception:  # noqa: BLE001 — sem fotografia legível, o cabeçalho continua sem ela
            foto = ""
    cab = Table([[logo, linhas_cab, foto]], colWidths=[36 * mm, None, 38 * mm])
    cab.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), cor(FUNDO_CABECALHO)), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW", (0, 0), (-1, -1), 2.5, cor("#c08a12")), ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8), ("LEFTPADDING", (0, 0), (0, -1), 8),
    ]))  # fmt: skip
    e += [cab, Spacer(1, 4 * mm)]
    if r.mensagem:
        m = Table([[P(r.mensagem, base)]], colWidths=[largura])
        m.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), cor("#FBF6EA")),
                               ("LINEBEFORE", (0, 0), (0, -1), 3, cor("#c08a12")),
                               ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 7),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))  # fmt: skip
        e += [m, Spacer(1, 2 * mm)]

    tem = set(r.seccoes)
    i = r.indicadores
    if "resumo" in tem and r.quadros:
        celulas, estilos = [], []
        for n, q in enumerate(r.quadros):
            fundo, texto = cor(q["fundo"]), cor(q["texto"])
            grande = ParagraphStyle(f"v{n}", parent=base, fontName="Helvetica-Bold", fontSize=17 if len(q["valor"]) < 10
                                    else 12.5, leading=21, textColor=texto)  # fmt: skip
            nome = ParagraphStyle(f"q{n}", parent=base, fontSize=8.5, leading=10.5, textColor=texto)
            det = ParagraphStyle(f"x{n}", parent=nome, fontSize=7, leading=9)
            conteudo = [Paragraph(escape(q["valor"]), grande), Paragraph(escape(q["nome"]), nome)]
            if q["detalhe"]:
                conteudo.append(Paragraph(escape(q["detalhe"]), det))
            celulas.append(conteudo)
            linha, coluna = divmod(n, 4)
            estilos.append(("BACKGROUND", (coluna, linha), (coluna, linha), fundo))
            if q["fundo"].lower() == "#ffffff":
                estilos.append(("BOX", (coluna, linha), (coluna, linha), 0.6, cinza))
        grelha = [celulas[k : k + 4] + [""] * (4 - len(celulas[k : k + 4])) for k in range(0, len(celulas), 4)]
        t = Table(grelha, colWidths=[largura / 4] * 4, rowHeights=[21 * mm] * len(grelha))
        t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6), ("GRID", (0, 0), (-1, -1), 3, colors.white), *estilos,
        ]))  # fmt: skip
        e.append(KeepTogether([*titulo(SECCOES["resumo"]), t]))

    if "graficos" in tem:
        funil = barras([(n, v, str(v)) for n, v in r.funil], meia)
        origem = barras([("Nossa agência", i["proprios"], str(i["proprios"])),
                         ("Agências parceiras", i["partilha"], str(i["partilha"]))], meia, SERIES[1])  # fmt: skip
        e.append(KeepTogether([
            *titulo(SECCOES["graficos"]),
            lado_a_lado([P("Atividade mês a mês", neg), Spacer(1, 2), colunas(r.mensal, meia)],
                        [P("Do contacto à proposta", neg), Spacer(1, 4), funil, Spacer(1, 8),
                         P("De onde vieram os contactos", neg), Spacer(1, 4), origem]),
        ]))  # fmt: skip

    # Destaques das listas: total, agrupamento e os mais recentes; o resto fica nos anexos.
    n_recentes = r.recentes
    destaques = {
        "marketing": (len(r.marketing), "ações realizadas",
                      [(f"{d:%d/%m/%Y}", t) for d, t in reversed(r.marketing)]),
        "proximas": (len(r.proximas), "ações previstas", [(f"{d:%d/%m/%Y}", t) for d, t in r.proximas]),
        "tarefas": (len(r.tarefas), "tarefas",
                    [(f"{d:%d/%m/%Y}" if d else "—", f"{t} ({e_})") for d, t, e_ in reversed(r.tarefas)]),
        "visitas": (len(r.visitas), "visitas no período",
                    [(f"{v['data']:%d/%m/%Y}", f"{v['nome']} · {v['estado']}") for v in reversed(r.visitas)]),
        "propostas": (len(r.propostas), "propostas no período",
                      [(f"{p['data']:%d/%m/%Y}", f"{p['nome']} · {p['valor']} · {p['estado']}")
                       for p in reversed(r.propostas)]),
    }  # fmt: skip
    pequeno = ParagraphStyle("pq", parent=base, fontSize=7.5, leading=9.5)
    titulo_cartao = ParagraphStyle("tc", parent=neg, fontSize=10, leading=13, textColor=azul)
    cartoes = []
    for n, dq in enumerate(r.destaques):
        s = dq["chave"]
        total, legenda, linhas = destaques[s]
        grupos = r.grupos.get(s, [])
        claro = dq["fundo"].lower() == "#ffffff"
        tinta = dq["texto"]
        suave_ = "#5B6676" if claro else tinta
        e_tit = ParagraphStyle(f"tc{n}", parent=titulo_cartao, textColor=cor(tinta))
        e_peq = ParagraphStyle(f"pq{n}", parent=peq, textColor=cor(suave_))
        e_txt = ParagraphStyle(f"tx{n}", parent=pequeno, textColor=cor(tinta))
        c = [Paragraph(escape(dq["nome"]), e_tit),
             Paragraph(f"<font size=18><b>{total}</b></font>&nbsp;&nbsp;{escape(legenda)}",
                       ParagraphStyle(f"tt{n}", parent=base, leading=22, textColor=cor(tinta)))]  # fmt: skip
        if not total:
            c.append(P(VAZIOS[s], e_peq))
        if grupos and total:
            barra = SERIES[n % 3] if claro else tinta
            pista = "#EEF1F5" if claro else ("#ffffff" if tinta != "#ffffff" else "#5b6b85")
            c += [Spacer(1, 2), barras([(g["nome"], g["total"], str(g["total"])) for g in grupos], meia - 18,
                                       barra, pista_cor=pista, tinta=tinta)]  # fmt: skip
        if linhas and n_recentes:
            c += [Spacer(1, 4), P("Próximas" if s == "proximas" else "Mais recentes", e_peq)]
            for d, t in linhas[:n_recentes]:
                c.append(Paragraph(f"<font color='{suave_}'>{d}</font>&nbsp; {escape(t)}", e_txt))
            if len(linhas) > n_recentes:
                mais = len(linhas) - n_recentes
                c.append(P(f"… e mais {mais}" + (" nos anexos." if r.apresentacao["extensao"] == "completo"
                                                  else "."), e_peq))  # fmt: skip
        cartoes.append((c, dq["fundo"], claro, n))
    if cartoes:
        celulas = [c for c, _, _, _ in cartoes]
        grelha = [celulas[k : k + 2] + [""] * (2 - len(celulas[k : k + 2])) for k in range(0, len(celulas), 2)]
        t = Table(grelha, colWidths=[largura / 2] * 2)
        estilos = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 9),
                   ("RIGHTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 7),
                   ("BOTTOMPADDING", (0, 0), (-1, -1), 9)]  # fmt: skip
        for k, (_, fundo, claro, n) in enumerate(cartoes):
            linha, coluna = divmod(k, 2)
            estilos.append(("BACKGROUND", (coluna, linha), (coluna, linha), cor(fundo)))
            # Linha branca entre cartões para os separar; os brancos têm contorno e a risca de cor.
            estilos.append(("BOX", (coluna, linha), (coluna, linha), 3, colors.white))
            if claro:
                estilos += [("BOX", (coluna, linha), (coluna, linha), 0.6, cinza),
                            ("LINEABOVE", (coluna, linha), (coluna, linha), 2.5, cor(SERIES[n % 3]))]  # fmt: skip
        t.setStyle(TableStyle(estilos))
        e += [Paragraph("Atividade em destaque", sub), t]

    if "comparacao" in tem and r.comparacao:
        e.append(KeepTogether([*titulo(SECCOES["comparacao"]), pares(_pares_comparacao(r.comparacao))]))

    # Anexos: as listas completas e as secções de consulta.
    if r.apresentacao["extensao"] == "completo":
        anexos = [s for s in SECCOES if s in tem and (s not in SINTESE or s in LISTAS_DESTAQUE)]
        if anexos:
            e.append(PageBreak())
            e.append(Paragraph("Anexos — registos completos", ParagraphStyle(
                "ax", parent=sub, fontSize=15, leading=19, spaceBefore=0)))  # fmt: skip
        for s in anexos:
            bloco = titulo(SECCOES[s], anexo=True)
            if s == "imovel":
                bloco.append(pares(r.imovel))
            elif s == "contrato":
                bloco.append(pares(r.contrato))
            elif s == "marketing":
                bloco.append(tabela(["Data", "Ação"], [(f"{d:%d/%m/%Y}", t) for d, t in r.marketing], (0.15, 0.85))
                             if r.marketing else P(VAZIOS[s], peq))  # fmt: skip
            elif s == "proximas":
                bloco.append(tabela(["Prevista para", "Ação"], [(f"{d:%d/%m/%Y}", t) for d, t in r.proximas],
                                    (0.15, 0.85)) if r.proximas else P(VAZIOS[s], peq))  # fmt: skip
            elif s == "tarefas":
                linhas = [(f"{d:%d/%m/%Y}" if d else "—", t, est) for d, t, est in r.tarefas]
                bloco.append(tabela(["Data", "Tarefa", "Estado"], linhas, (0.15, 0.65, 0.2))
                             if linhas else P(VAZIOS[s], peq))  # fmt: skip
            elif s == "contactos":
                linhas = [(k.nome, k.origem, f"{k.primeiro:%d/%m/%Y}", str(k.visitas), "Sim" if k.proposta else "Não",
                           k.interesse + (f" ({k.grau})" if k.grau and k.interesse == "Sim" else ""))
                          for k in r.contactos]  # fmt: skip
                bloco.append(tabela(["Nome", "Origem", "1.º contacto", "Visitas", "Proposta", "Mantém interesse"],
                                    linhas, (0.25, 0.22, 0.13, 0.09, 0.1, 0.21))
                             if linhas else P(VAZIOS[s], peq))  # fmt: skip
            elif s == "visitas":
                linhas = [(f"{v['data']:%d/%m/%Y}", v["nome"], v["estado"], v["compraria"] or "—") for v in r.visitas]
                bloco.append(tabela(["Data", "Visitante", "Estado", "Compraria"], linhas, (0.15, 0.45, 0.2, 0.2))
                             if linhas else P(VAZIOS[s], peq))  # fmt: skip
            elif s == "opiniao":
                com = [v for v in r.visitas if v["realizada"] and (v["avaliacao"] or v["mais"] or v["menos"])]
                if not com:
                    bloco.append(P(VAZIOS[s], peq))
                for v in com:
                    partes = [f"<b>{v['data']:%d/%m/%Y} · {escape(v['nome'])}</b>"]
                    if v["avaliacao"]:
                        partes.append(escape(" · ".join(f"{n}: {x}" for n, x in v["avaliacao"])))
                    if v["mais"]:
                        partes.append(f"<b>Mais gostou:</b> {escape(v['mais'])}")
                    if v["menos"]:
                        partes.append(f"<b>Menos gostou:</b> {escape(v['menos'])}")
                    bloco += [Paragraph("<br/>".join(partes), base), Spacer(1, 2 * mm)]
            elif s == "propostas":
                linhas = [(f"{p['data']:%d/%m/%Y}", p["nome"], p["valor"], p["ultima"], p["estado"])
                          for p in r.propostas]  # fmt: skip
                bloco.append(tabela(["Data", "Proponente", "Último valor", "Última negociação", "Estado"], linhas,
                                    (0.13, 0.3, 0.17, 0.22, 0.18)) if linhas else P(VAZIOS[s], peq))  # fmt: skip
            e.append(KeepTogether(bloco[:2]))
            e += bloco[2:]

    def rodape(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(dourado)
        canvas.drawString(12 * mm, 8 * mm, f"Valor Máximo — Soluções Imobiliárias · {timezone.localdate():%d/%m/%Y}")
        canvas.drawRightString(A4[0] - 12 * mm, 8 * mm, f"Página {doc.page}")
        canvas.restoreState()

    saida = io.BytesIO()
    margens = {"leftMargin": 12 * mm, "rightMargin": 12 * mm, "topMargin": 12 * mm, "bottomMargin": 16 * mm}
    doc = SimpleDocTemplate(saida, pagesize=A4, title=f"{r.titulo} {a.referencia}", author="Valor Máximo",
                            **margens)  # fmt: skip
    doc.build(e, onFirstPage=rodape, onLaterPages=rodape)
    return saida.getvalue()


VAZIOS = {
    "marketing": "Nenhuma ação concluída neste período.",
    "proximas": "Sem ações previstas.",
    "tarefas": "Sem outras tarefas neste período.",
    "contactos": "Nenhum contacto novo neste período.",
    "visitas": "Nenhuma visita neste período.",
    "opiniao": "Sem opiniões registadas neste período.",
    "propostas": "Nenhuma proposta neste período.",
}


def _pares_comparacao(c: dict) -> list:
    """Linhas (rótulo, valor) da comparação para o PDF simples."""
    if not c.get("disponivel"):
        return [("Comparação", c.get("motivo") or "Sem dados.")]

    from decimal import Decimal

    def eur(v, sufixo=""):
        return (_texto(Decimal(v), "moeda") + sufixo) if v is not None else "Dados insuficientes"

    def dias(v):
        return f"{v} dias" if v is not None else "Dados insuficientes"

    e, av, vd = c["este"], c["a_venda"], c["vendidos"]
    return [
        ("Critérios", c["criterios"]),
        ("Este imóvel: preço por m²", eur(e["preco_m2"], "/m²") if e["preco_m2"] is not None else "—"),
        ("Este imóvel: dias no mercado", dias(e["dias"]) if e["dias"] is not None else "—"),
        (f"Semelhantes à venda ({av['n']}): preço por m² típico", eur(av["preco_m2"], "/m²")),
        (f"Semelhantes vendidos em {c['meses']} meses ({vd['n']}): preço por m² típico", eur(vd["preco_m2"], "/m²")),
        ("Tempo típico até vender", dias(vd["dias"])),
        ("Nota", f"Valores típicos (mediana) só com {c['minimo']} ou mais imóveis do CRM."),
    ]
