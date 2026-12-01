"""Quadros (widgets), contadores e contagens das Estatísticas (F4-06, Cap. 21, D-56).

Cada quadro lê a origem em cada pedido, com as regras de acesso dessa origem (como a Agenda): o Dashboard
nunca mostra números de registos que o utilizador não pode consultar. Quadros sem acesso não aparecem.
"""

from datetime import timedelta

from django.contrib.contenttypes.models import ContentType
from django.db.models import Count, Exists, OuterRef, Q
from django.utils import timezone

from apps.configuracao.models import parametro
from apps.contas.models import Ambito, Operacao, Perfil
from apps.contas.permissoes import ambito_efetivo, filtrar

ABERTA = ("aberta", "em_curso")


def _pode(u, modulo, op=Operacao.CONSULTAR) -> bool:
    return ambito_efetivo(u, modulo, op) != Ambito.NENHUM


def _vis(u, modulo, modelo, op=Operacao.CONSULTAR, **kw):
    kw.setdefault("campo_partilhas", "partilhada_com")
    return filtrar(u, modulo, op, modelo.objects.ativos(), **kw)


def _pode_tarefas(u) -> bool:
    from apps.tarefas.servicos import pode_algum

    return pode_algum(u, Operacao.CONSULTAR)


def _minhas_tarefas(u):
    from apps.tarefas.models import Tarefa
    from apps.tarefas.servicos import visiveis

    qs = visiveis(u, Operacao.CONSULTAR, Tarefa.objects.ativos().exclude(incluida=False))
    qs = qs.filter(Q(responsavel=u) | Q(partilhada_com=u)).distinct()
    return qs.filter(Q(estado__categoria__in=ABERTA) | Q(estado__isnull=True))


def _tarefa(t) -> dict:
    from apps.agenda.servicos import caminho_tarefa

    return {
        "titulo": t.titulo,
        "data": t.prazo.isoformat() if t.prazo else None,
        "caminho": caminho_tarefa(t),
        "detalhe": t.estado.nome if t.estado else "",
    }


def oportunidades_por_contactar(u, hoje=None):
    """Oportunidades abertas sem contacto registado nos últimos N dias (ou sem nenhum)."""
    from apps.core.models import Interacao
    from apps.oportunidades.models import Oportunidade

    dias = int(parametro("painel_leads_dias"))
    desde = timezone.now() - timedelta(days=dias)
    tipo = ContentType.objects.get_for_model(Oportunidade)
    recente = Interacao.objects.filter(
        tipo_conteudo=tipo, objeto_id=OuterRef("pk"), anulada_em__isnull=True, momento__gte=desde
    )
    qs = _vis(u, "oportunidades", Oportunidade).filter(estado__categoria="aberta")
    return qs.annotate(_recente=Exists(recente)).filter(_recente=False), dias


def _cmi_a_expirar(u):
    from apps.angariacoes.models import Angariacao
    from apps.angariacoes.servicos import filtro_estado

    return filtro_estado(_vis(u, "angariacoes", Angariacao), "a_expirar")


def _visitas_futuras(u, hoje):
    from apps.agenda.servicos import FORA_DE_AVISO
    from apps.visitas.models import Visita

    qs = _vis(u, "visitas", Visita).filter(data__gte=hoje).exclude(estado__categoria__in=FORA_DE_AVISO)
    return qs.exclude(estado__categoria="cancelada")


# ---------------------------------------------------------------------------------------------------------------
# Quadros


def w_o_meu_dia(u, hoje, **_):
    from apps.agenda.servicos import eventos

    atrasadas = _minhas_tarefas(u).filter(prazo__lt=hoje).count() if _pode_tarefas(u) else 0
    evs = eventos(u, hoje, hoje, pessoa=u.pk)
    return {
        "itens": [
            {
                "titulo": e["titulo"],
                "data": e["data"],
                "inicio": e["inicio"],
                "caminho": e["caminho"],
                "detalhe": e["detalhe"],
                "origem": e["origem"],
            }
            for e in evs
        ],  # fmt: skip
        "contadores": [
            {"nome": "Acontecimentos hoje", "n": len(evs), "caminho": "/agenda?vista=dia"},
            {"nome": "Tarefas atrasadas", "n": atrasadas, "caminho": "/tarefas?vista=atrasadas"},
        ],
    }


def w_tarefas(u, hoje, **_):
    qs = _minhas_tarefas(u)
    return {
        "contadores": [
            {"nome": "Atrasadas", "n": qs.filter(prazo__lt=hoje).count(), "caminho": "/tarefas?vista=atrasadas"},
            {"nome": "Para hoje", "n": qs.filter(prazo=hoje).count(), "caminho": "/tarefas"},
            {
                "nome": "Próximos 7 dias",
                "n": qs.filter(prazo__gt=hoje, prazo__lte=hoje + timedelta(days=7)).count(),
                "caminho": "/tarefas",
            },
            {"nome": "Por fazer", "n": qs.count(), "caminho": "/tarefas"},
        ],  # fmt: skip
        "itens": [_tarefa(t) for t in qs.select_related("estado").order_by("prazo", "id")[:5]],
    }


def w_agenda(u, hoje, **_):
    from apps.agenda.servicos import eventos

    evs = eventos(u, hoje, hoje + timedelta(days=6), pessoa=u.pk)
    return {
        "contadores": [{"nome": "Próximos 7 dias", "n": len(evs), "caminho": "/agenda?vista=semana"}],
        "itens": [
            {
                "titulo": e["titulo"],
                "data": e["data"],
                "inicio": e["inicio"],
                "caminho": e["caminho"],
                "detalhe": e["detalhe"],
                "origem": e["origem"],
            }
            for e in evs[:8]
        ],  # fmt: skip
    }


def w_cmi_a_expirar(u, hoje, **_):
    qs = _cmi_a_expirar(u).select_related("imovel").order_by("data_fim_vigente", "id")
    return {
        "contadores": [{"nome": "A expirar", "n": qs.count(), "caminho": "/angariacoes?estado=a_expirar"}],
        "itens": [
            {
                "titulo": f"{a.referencia} · {a.imovel.referencia}",
                "data": a.data_fim_vigente.isoformat(),
                "caminho": f"/angariacoes/{a.pk}",
                "detalhe": f"faltam {(a.data_fim_vigente - hoje).days} dias",
            }
            for a in qs[:5]
        ],  # fmt: skip
    }


def w_visitas_futuras(u, hoje, **_):
    from apps.propostas.serializers import descricao_imovel

    qs = _visitas_futuras(u, hoje).select_related("entidade", "imovel__tipo", "imovel__tipologia")
    qs = qs.order_by("data", "hora_entrada", "id")
    return {
        "contadores": [{"nome": "Próximas visitas", "n": qs.count(), "caminho": "/visitas"}],
        "itens": [
            {
                "titulo": v.entidade.nome_completo if v.entidade_id else v.referencia,
                "data": v.data.isoformat(),
                "hora": v.hora_entrada.strftime("%H:%M") if v.hora_entrada else None,
                "caminho": f"/visitas/{v.pk}",
                "detalhe": descricao_imovel(v),
            }
            for v in qs[:5]
        ],  # fmt: skip
    }


def w_leads(u, hoje, **_):
    qs, dias = oportunidades_por_contactar(u, hoje)
    qs = qs.select_related("entidade", "estado").order_by("criado_em", "id")
    return {
        "dias": dias,
        "contadores": [
            {"nome": f"Sem contacto há {dias} dias", "n": qs.count(), "caminho": "/oportunidades?sem_contacto=1"}
        ],  # fmt: skip
        "itens": [
            {
                "titulo": o.entidade.nome_completo,
                "data": None,
                "caminho": f"/oportunidades/{o.pk}",
                "detalhe": " · ".join(filter(None, [o.referencia, o.estado.nome if o.estado else ""])),
            }
            for o in qs[:5]
        ],  # fmt: skip
    }


def w_resumo_financeiro(u, hoje, inicio=None, fim=None, **_):
    from .metricas import metricas

    inicio = inicio or hoje.replace(month=1, day=1)
    fim = fim or hoje
    return metricas(u, "dashboard", inicio, fim, hoje=hoje)


def w_marketing(u, hoje, **_):
    from apps.marketing.models import PedidoRecalculo, PlanoMarketing
    from apps.marketing_entidades.models import Inscricao

    contadores = []
    if _pode(u, "marketing-imoveis"):
        planos = _vis(u, "marketing-imoveis", PlanoMarketing).filter(ativo=True)
        contadores.append({"nome": "Planos de imóveis ativos", "n": planos.count(), "caminho": "/marketing-imoveis"})
        if _pode_tarefas(u):
            atrasadas = _minhas_tarefas(u).filter(plano__in=planos, prazo__lt=hoje).count()
            contadores.append({"nome": "Tarefas de marketing atrasadas (minhas)", "n": atrasadas,
                               "caminho": "/tarefas?tipo=marketing&vista=atrasadas"})  # fmt: skip
        pend = PedidoRecalculo.objects.filter(plano__in=planos, estado=PedidoRecalculo.Estado.PENDENTE).count()
        contadores.append({"nome": "Recálculos pendentes", "n": pend, "caminho": "/marketing-imoveis"})
    if _pode(u, "marketing-entidades"):
        ins = _vis(u, "marketing-entidades", Inscricao).filter(estado=Inscricao.Estado.ATIVA)
        contadores.append({"nome": "Inscrições ativas (entidades)", "n": ins.count(),
                           "caminho": "/marketing-entidades"})  # fmt: skip
    return {"contadores": contadores}


def w_alertas(u, hoje, **_):
    """Situações que pedem atenção do próprio utilizador (só as que pode ver ou decidir)."""
    from apps.angariacoes.models import Angariacao
    from apps.angariacoes.servicos import filtro_estado
    from apps.comissoes.models import Comissao, ExcecaoComissao
    from apps.faturacao.models import DocumentoConsultor, Movimento
    from apps.marketing.models import PedidoRecalculo, PlanoMarketing

    itens = []

    def junta(nome, n, caminho):
        if n:
            itens.append({"nome": nome, "n": n, "caminho": caminho})

    if _pode_tarefas(u):
        junta("Tarefas atrasadas", _minhas_tarefas(u).filter(prazo__lt=hoje).count(), "/tarefas?vista=atrasadas")
    if _pode(u, "angariacoes"):
        junta("CMI a expirar", _cmi_a_expirar(u).count(), "/angariacoes?estado=a_expirar")
        expirados = filtro_estado(_vis(u, "angariacoes", Angariacao), "expiradas").count()
        junta("CMI expirados ainda em curso", expirados, "/angariacoes?estado=expiradas")
    if _pode(u, "oportunidades"):
        junta("Leads por contactar", oportunidades_por_contactar(u, hoje)[0].count(), "/oportunidades?sem_contacto=1")
    if _pode(u, "faturacao", Operacao.APROVAR):
        com = _vis(u, "faturacao", Comissao, Operacao.APROVAR)
        excecoes = ExcecaoComissao.objects.filter(comissao__in=com, estado=ExcecaoComissao.Estado.PENDENTE)
        excecoes = excecoes.exclude(requerente=u).exclude(comissao__beneficiarios__utilizador=u)
        junta("Exceções de comissão por decidir", excecoes.distinct().count(), "/faturacao")
        docs = _vis(u, "faturacao", DocumentoConsultor, Operacao.APROVAR)
        estornos = (
            Movimento.objects.filter(documento__in=docs, tipo=Movimento.Tipo.ESTORNO, estado=Movimento.Estado.PENDENTE)
            .exclude(criado_por=u)
            .exclude(documento__consultor=u)
        )
        junta("Estornos por decidir", estornos.count(), "/faturacao/documentos")
    if _pode(u, "marketing-imoveis", Operacao.APROVAR):
        planos = _vis(u, "marketing-imoveis", PlanoMarketing, Operacao.APROVAR)
        pedidos = PedidoRecalculo.objects.filter(plano__in=planos, estado=PedidoRecalculo.Estado.PENDENTE)
        junta("Recálculos de marketing por decidir", pedidos.exclude(pedido_por=u).count(), "/marketing-imoveis")
    if _pode(u, "comunicacao", Operacao.APROVAR):
        from apps.comunicacao.models import Envio

        envios = _vis(u, "comunicacao", Envio, Operacao.APROVAR).filter(estado=Envio.Estado.AGUARDA)
        junta("Envios de email à espera de autorização", envios.exclude(pedido_por=u).exclude(responsavel=u).count(),
              "/comunicacao?estado=aguarda_autorizacao")  # fmt: skip
    if _pode(u, "comunicacao"):
        from apps.comunicacao.servicos import alertas_consumo

        for aviso in alertas_consumo(u):
            junta(aviso["nome"], aviso["n"], "/comunicacao")
    if u.perfil == Perfil.ADMINISTRADOR:
        from apps.core.copias import dias_sem_copia

        dias = dias_sem_copia(hoje)
        if dias is not None and dias >= 2:  # só depois de as cópias automáticas estarem a funcionar (F5-04)
            junta(f"Sem cópia de segurança há {dias} dias", 1, "/configuracoes")
    return {"itens": itens}


def w_contadores(u, hoje, escolhidos=(), **_):
    saida = []
    for chave in escolhidos:
        c = CONTADORES.get(chave)
        if c and all(_pode(u, m) for m in c["modulos"]):
            saida.append({"chave": chave, "nome": c["nome"], "n": c["contar"](u, hoje), "caminho": c["caminho"]})
    return {"contadores": saida}


def _contar(modulo, caminho_modelo, filtro=None):
    def contar(u, hoje):
        from django.apps import apps

        qs = _vis(u, modulo, apps.get_model(caminho_modelo))
        return (filtro(qs, hoje) if filtro else qs).count()

    return contar


def _contar_cmi(u, hoje):
    from apps.angariacoes.models import Angariacao
    from apps.angariacoes.servicos import filtro_estado

    return filtro_estado(_vis(u, "angariacoes", Angariacao), "vigentes", hoje).count()


def _contar_tarefas(u, hoje):
    return _minhas_tarefas(u).count()


def _contar_leads(u, hoje):
    return oportunidades_por_contactar(u, hoje)[0].count()


def _contar_visitas(u, hoje):
    return _visitas_futuras(u, hoje).count()


# chave -> nome, módulos exigidos, caminho (com filtro), função de contagem
CONTADORES = {
    "entidades": {"nome": "Entidades", "modulos": ["entidades"], "caminho": "/entidades",
                  "contar": _contar("entidades", "entidades.Entidade")},
    "imoveis": {"nome": "Imóveis", "modulos": ["imoveis"], "caminho": "/imoveis",
                "contar": _contar("imoveis", "imoveis.Imovel")},
    "angariacoes": {"nome": "CMI em vigor", "modulos": ["angariacoes"], "caminho": "/angariacoes?estado=vigentes",
                    "contar": _contar_cmi},
    "oportunidades": {"nome": "Oportunidades abertas", "modulos": ["oportunidades"],
                      "caminho": "/oportunidades?categoria=aberta",
                      "contar": _contar("oportunidades", "oportunidades.Oportunidade",
                                        lambda qs, h: qs.filter(estado__categoria="aberta"))},
    "leads": {"nome": "Leads por contactar", "modulos": ["oportunidades"], "caminho": "/oportunidades?sem_contacto=1",
              "contar": _contar_leads},
    "procuras": {"nome": "Procuras ativas", "modulos": ["procuras"], "caminho": "/procuras",
                 "contar": _contar("procuras", "procuras.Procura", lambda qs, h: qs.filter(estado__categoria="ativa"))},
    "visitas": {"nome": "Próximas visitas", "modulos": ["visitas"], "caminho": "/visitas", "contar": _contar_visitas},
    "propostas": {"nome": "Propostas", "modulos": ["propostas"], "caminho": "/propostas",
                  "contar": _contar("propostas", "propostas.Proposta")},
    "transacoes": {"nome": "Transações em curso", "modulos": ["transacoes"], "caminho": "/transacoes",
                   "contar": _contar("transacoes", "transacoes.Transacao",
                                     lambda qs, h: qs.exclude(estado__categoria__in=("concluida", "cancelada")))},
    "tarefas": {"nome": "As minhas tarefas por fazer", "modulos": [], "caminho": "/tarefas",
                "contar": _contar_tarefas},
}  # fmt: skip
CONTADORES_OMISSAO = ["imoveis", "angariacoes", "oportunidades", "procuras", "visitas", "transacoes"]


# chave -> nome, descrição, módulos de que depende (basta um), função
WIDGETS = {
    "o_meu_dia": ("O meu dia", "Os acontecimentos de hoje e as tarefas atrasadas.", [], w_o_meu_dia),
    "contadores": ("Contadores", "Números dos módulos escolhidos, com acesso direto à lista.", [], w_contadores),
    "tarefas": ("Tarefas", "As minhas tarefas: atrasadas, para hoje e próximas.", ["tarefas"], w_tarefas),
    "agenda": ("Agenda", "Os meus próximos 7 dias.", ["agenda", "visitas", "tarefas", "entidades"], w_agenda),
    "cmi_a_expirar": ("CMI a expirar", "Contratos de mediação perto do fim.", ["angariacoes"], w_cmi_a_expirar),
    "visitas_futuras": ("Próximas visitas", "As visitas marcadas a partir de hoje.", ["visitas"], w_visitas_futuras),
    "leads": ("Leads por contactar", "Oportunidades abertas sem contacto recente.", ["oportunidades"], w_leads),
    "resumo_financeiro": ("Resumo Financeiro", "Vendas por escritura e comissões sem IVA.", ["transacoes"],
                          w_resumo_financeiro),
    "marketing": ("Marketing", "Planos de marketing de imóveis e de entidades.",
                  ["marketing-imoveis", "marketing-entidades"], w_marketing),
    "alertas": ("Alertas", "Situações que pedem a sua atenção.", [], w_alertas),
}  # fmt: skip


def widget_disponivel(u, chave) -> bool:
    if chave not in WIDGETS or not _pode(u, "dashboard"):
        return False
    modulos = WIDGETS[chave][2]
    if chave == "tarefas":
        return _pode_tarefas(u)
    return not modulos or any(_pode(u, m) for m in modulos)


def contadores_disponiveis(u) -> list[dict]:
    return [
        {"chave": k, "nome": c["nome"]}
        for k, c in CONTADORES.items()
        if all(_pode(u, m) for m in c["modulos"]) and (k != "tarefas" or _pode_tarefas(u))
    ]


# ---------------------------------------------------------------------------------------------------------------
# Estatísticas: contagens por estado (situação atual)

CONTAGENS = [
    # chave, nome, módulo, modelo, campo de estado, caminho
    ("imoveis", "Imóveis (estado de comercialização)", "imoveis", "imoveis.Imovel", "estado_comercializacao",
     "/imoveis"),
    ("oportunidades", "Oportunidades de Angariação", "oportunidades", "oportunidades.Oportunidade", "estado",
     "/oportunidades"),
    ("procuras", "Procuras", "procuras", "procuras.Procura", "estado", "/procuras"),
    ("visitas", "Visitas", "visitas", "visitas.Visita", "estado", "/visitas"),
    ("propostas", "Propostas", "propostas", "propostas.Proposta", "estado", "/propostas"),
    ("transacoes", "Transações", "transacoes", "transacoes.Transacao", "estado", "/transacoes"),
]  # fmt: skip


def contagens(u, painel="estatisticas", equipa=None, responsavel=None) -> list[dict]:
    from django.apps import apps

    from apps.angariacoes.models import ESTADOS, Angariacao

    if not _pode(u, painel):
        return []

    def restringir(qs):
        qs = filtrar(u, painel, Operacao.CONSULTAR, qs, campo_partilhas="partilhada_com")
        if equipa:
            qs = qs.filter(responsavel__equipa_id=equipa)
        if responsavel:
            qs = qs.filter(responsavel_id=responsavel)
        return qs

    saida = []
    if _pode(u, "angariacoes"):
        hoje = timezone.localdate()
        n = {}
        for a in restringir(_vis(u, "angariacoes", Angariacao)).only(
            "situacao", "data_inicio", "prazo_meses", "data_fim", "data_fim_vigente"
        ):
            e = a.estado(hoje)
            n[e] = n.get(e, 0) + 1
        saida.append({
            "chave": "angariacoes", "nome": "Angariações (CMI)", "caminho": "/angariacoes",
            "linhas": [{"nome": ESTADOS[k], "n": n[k]} for k in ESTADOS if n.get(k)],
            "total": sum(n.values()),
        })  # fmt: skip
    for chave, nome, modulo, caminho_modelo, campo, caminho in CONTAGENS:
        if not _pode(u, modulo):
            continue
        qs = restringir(_vis(u, modulo, apps.get_model(caminho_modelo)))
        grupos = (
            qs.order_by().values(f"{campo}__nome", f"{campo}__ordem").annotate(n=Count("pk", distinct=True))
            .order_by(f"{campo}__ordem", f"{campo}__nome")
        )  # fmt: skip
        linhas = [{"nome": g[f"{campo}__nome"] or "Sem estado", "n": g["n"]} for g in grupos]
        saida.append({"chave": chave, "nome": nome, "caminho": caminho, "linhas": linhas,
                      "total": sum(x["n"] for x in linhas)})  # fmt: skip
    return saida
