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

from .ficheiros import LOGOTIPO, _texto

SECCOES = {
    "imovel": "O imóvel",
    "contrato": "O contrato e o consultor",
    "resumo": "Resumo em números",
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


def _d(m):
    """Data civil (Lisboa) de um momento ou data."""
    if m is None:
        return None
    return timezone.localtime(m).date() if hasattr(m, "hour") else m


def _no_periodo(d, de, ate):
    return d is not None and de <= d <= ate


def _origem(agente):
    """(texto, é partilha?) do lado do comprador: agente de outra agência = partilha."""
    if agente is None or not agente.agencia_id:
        return "Própria", False
    ag = agente.agencia
    if ag.tipo_id and ag.tipo.categoria == "propria":
        return "Própria", False
    return f"Partilha — {ag.nome}", True


def dados(angariacao, de: date, ate: date, seccoes, mensagem="", anonimo=False) -> Relatorio:
    """`anonimo=True` troca os nomes dos interessados por «Interessado 1», «Interessado 2»… (pela ordem do
    primeiro contacto), iguais em todas as secções (D-71)."""
    from apps.propostas.models import Proposta
    from apps.tarefas.models import Tarefa
    from apps.visitas.models import Interesse, Visita

    from .catalogo import colunas
    from .ficha_imovel import CARACTERISTICAS, _valor

    im = angariacao.imovel
    hoje = timezone.localdate()
    r = Relatorio(angariacao, de, ate, [s for s in SECCOES if s in seccoes], (mensagem or "").strip())

    # O imóvel
    nomes = {k: c.nome for k, c in colunas("imoveis").items()}
    designacao = " ".join(x for x in [getattr(im.tipo, "nome", ""), getattr(im.tipologia, "nome", "")] if x)
    local = " · ".join(x for x in [im.localidade, str(im.freguesia) if im.freguesia_id else ""] if x)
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

    def pessoa(ent, quando, agente=None):
        k = pessoas.get(ent.pk)
        if k is None:
            k = pessoas[ent.pk] = Contacto(ent.nome_completo, quando)
            k.chave = ent.pk
        k.primeiro = min(k.primeiro, quando)
        texto, partilha = _origem(agente)
        if partilha and not k.partilha:
            k.origem, k.partilha = texto, True
        return k

    for i in interesses:
        k = pessoa(i.entidade, _d(i.criado_em))
        if i.estado_id:
            k.interesse = "Sim" if i.estado.categoria == "ativo" else "Não"
        k.grau = i.grau.nome if i.grau_id else ""
    for v in visitas:
        k = pessoa(v.entidade, v.data, v.agente_comprador)
        realizada = v.estado_id and v.estado.categoria == "realizada"
        if v.estado_id and v.estado.categoria in ("agendada", "confirmada") and v.data >= hoje:
            agendadas += 1
        if realizada:
            k.visitas += 1
        if _no_periodo(v.data, de, ate):
            r.visitas.append({
                "data": v.data, "nome": v.entidade.nome_completo, "entidade": v.entidade_id,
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
        k = pessoa(p.entidade, inicio, p.agente_comprador)
        k.proposta = True
        if p.estado_id and p.estado.categoria == "negociacao" and k.interesse != "Sim":
            k.interesse = "Sim"
        ultima = rondas[-1] if rondas else None
        if _no_periodo(inicio, de, ate) or any(_no_periodo(x.data, de, ate) for x in rondas):
            r.propostas.append({
                "data": inicio, "nome": p.entidade.nome_completo, "entidade": p.entidade_id,
                "estado": p.estado.nome if p.estado_id else "—",
                "estado_categoria": p.estado.categoria if p.estado_id else None,
                "valor": _texto(ultima.valor, "moeda") if ultima else "—",
                "valor_num": ultima.valor if ultima else None,
                "ultima": (f"{ultima.get_autor_display()}, {ultima.data:%d/%m/%Y}" if ultima else ""),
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
        "dias_para_fim": (c.data_fim_vigente - hoje).days if c.data_fim_vigente else None,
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
    concelho = im.freguesia.concelho if im.freguesia_id else None
    if not im.tipo_id or concelho is None:
        return {"disponivel": False,
                "motivo": "Para comparar, o imóvel precisa de ter o tipo e a freguesia preenchidos."}  # fmt: skip
    area = im.area_bruta_privativa
    qs = Imovel.objects.ativos().exclude(pk=im.pk).filter(tipo_id=im.tipo_id, freguesia__concelho=concelho)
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
        "de": r.de, "ate": r.ate, "seccoes": r.seccoes,
        "titulo": {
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


def gerar(r: Relatorio) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    azul, dourado, cinza = colors.HexColor("#0B1F3A"), colors.HexColor("#9A7B2F"), colors.HexColor("#D0D5DD")
    base = ParagraphStyle("b", fontName="Helvetica", fontSize=9, leading=12)
    peq = ParagraphStyle("p", parent=base, fontSize=8, leading=10.5, textColor=colors.HexColor("#5B6676"))
    neg = ParagraphStyle("n", parent=base, fontName="Helvetica-Bold")
    titulo = ParagraphStyle("t", parent=base, fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=azul)
    sub = ParagraphStyle("s", parent=base, fontName="Helvetica-Bold", fontSize=11.5, leading=15, textColor=azul,
                         spaceBefore=10, spaceAfter=4)  # fmt: skip
    largura = A4[0] - 24 * mm
    e = []

    def P(t, estilo=base):  # noqa: N802
        return Paragraph(escape(str(t if t not in (None, "") else "—")).replace("\n", "<br/>"), estilo)

    def tabela(cabecalho, linhas, larguras):
        t = Table([[P(c, neg) for c in cabecalho], *[[P(x) for x in ln] for ln in linhas]],
                  colWidths=[largura * f for f in larguras], repeatRows=1)  # fmt: skip
        t.setStyle(TableStyle([
            ("LINEBELOW", (0, 0), (-1, -1), 0.25, cinza), ("LINEBELOW", (0, 0), (-1, 0), 0.8, azul),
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

    def vazio(texto):
        return P(texto, peq)

    a = r.angariacao
    cab = [Image(str(LOGOTIPO), width=30 * mm, height=23.7 * mm)] if LOGOTIPO.exists() else [""]
    cab.append(Paragraph(
        f"Relatório da angariação<br/><font size=9 color='#5B6676'>{escape(a.imovel.referencia or '')} · "
        f"de {r.de:%d/%m/%Y} a {r.ate:%d/%m/%Y}</font>", titulo))  # fmt: skip
    t = Table([cab], colWidths=[36 * mm, None])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    e += [t, Spacer(1, 4 * mm)]
    proprietarios = [i.entidade.nome_completo for i in a.intervenientes.select_related("entidade").order_by("ordem")]
    if proprietarios:
        e.append(P("Para: " + ", ".join(proprietarios), base))
    if r.mensagem:
        e += [Spacer(1, 3 * mm), P(r.mensagem, base)]

    for s in r.seccoes:
        if s == "graficos":  # os gráficos só existem no ecrã (D-71); o PDF simples mostra o resumo em números
            continue
        bloco = [Paragraph(escape(SECCOES[s]), sub)]
        if s == "imovel":
            bloco.append(pares(r.imovel))
        elif s == "contrato":
            bloco.append(pares(r.contrato))
        elif s == "resumo":
            bloco.append(pares([(n, str(v)) for n, v in r.resumo]))
        elif s == "comparacao":
            bloco.append(pares(_pares_comparacao(r.comparacao)))
        elif s == "marketing":
            bloco.append(tabela(["Data", "Ação"], [(f"{d:%d/%m/%Y}", t) for d, t in r.marketing], (0.15, 0.85))
                         if r.marketing else vazio("Nenhuma ação concluída neste período."))  # fmt: skip
        elif s == "proximas":
            bloco.append(tabela(["Prevista para", "Ação"], [(f"{d:%d/%m/%Y}", t) for d, t in r.proximas], (0.15, 0.85))
                         if r.proximas else vazio("Sem ações previstas."))  # fmt: skip
        elif s == "tarefas":
            linhas = [(f"{d:%d/%m/%Y}" if d else "—", t, est) for d, t, est in r.tarefas]
            bloco.append(tabela(["Data", "Tarefa", "Estado"], linhas, (0.15, 0.65, 0.2))
                         if linhas else vazio("Sem outras tarefas neste período."))  # fmt: skip
        elif s == "contactos":
            linhas = [(k.nome, k.origem, f"{k.primeiro:%d/%m/%Y}", str(k.visitas), "Sim" if k.proposta else "Não",
                       k.interesse + (f" ({k.grau})" if k.grau and k.interesse == "Sim" else ""))
                      for k in r.contactos]  # fmt: skip
            bloco.append(tabela(["Nome", "Origem", "1.º contacto", "Visitas", "Proposta", "Mantém interesse"],
                                linhas, (0.25, 0.22, 0.13, 0.09, 0.1, 0.21))
                         if linhas else vazio("Nenhum contacto novo neste período."))  # fmt: skip
        elif s == "visitas":
            linhas = [(f"{v['data']:%d/%m/%Y}", v["nome"], v["estado"], v["compraria"] or "—") for v in r.visitas]
            bloco.append(tabela(["Data", "Visitante", "Estado", "Compraria"], linhas, (0.15, 0.45, 0.2, 0.2))
                         if linhas else vazio("Nenhuma visita neste período."))  # fmt: skip
        elif s == "opiniao":
            com = [v for v in r.visitas if v["realizada"] and (v["avaliacao"] or v["mais"] or v["menos"])]
            if not com:
                bloco.append(vazio("Sem opiniões registadas neste período."))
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
            linhas = [(f"{p['data']:%d/%m/%Y}", p["nome"], p["valor"], p["ultima"], p["estado"]) for p in r.propostas]
            bloco.append(tabela(["Data", "Proponente", "Último valor", "Última ronda", "Estado"], linhas,
                                (0.13, 0.3, 0.17, 0.22, 0.18))
                         if linhas else vazio("Nenhuma proposta neste período."))  # fmt: skip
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
    doc = SimpleDocTemplate(saida, pagesize=A4, title=f"Relatório da angariação {a.referencia}",
                            author="Valor Máximo", **margens)  # fmt: skip
    doc.build(e, onFirstPage=rodape, onLaterPages=rodape)
    return saida.getvalue()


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
