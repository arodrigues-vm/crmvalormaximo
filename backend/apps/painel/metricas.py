"""Métricas comerciais e financeiras do Dashboard e das Estatísticas (Cap. 21, D-03, Q03/Q05, AT-06, D-56).

Uma só fonte para o Dashboard e para as Estatísticas (não duplicar métricas):

- **Negócios elegíveis**: vendas com estado de categoria «concluída» e **data da escritura** no período.
- **Transação = componente nossa do negócio (D-93)**: cada negócio tem a transação de **angariação** (nossa quando
  o responsável pelo imóvel é da Equipa) e a de **venda** (nossa quando o responsável pelo comprador é da Equipa).
  Pleno (também a partilha interna) = 2 transações; partilha externa = 1. Cada transação conta o valor total do
  imóvel e pertence ao consultor da sua componente (filtros de equipa/responsável).
- **Volume Total** = soma dos valores das transações; **N.º Transações**; **Ticket Médio** = Volume ÷ N.º.
- **Comissão Média** = soma das comissões **apuradas** (sem IVA) ÷ n.º de transações com comissão apurada,
  incluindo as de 0 € confirmado e excluindo as por apurar (desconhecidas). Mostra-se o denominador.
- **Comissões apuradas**: soma, por transação, do valor da sua componente na comissão (sem IVA, D-90).
- **Pagas aos consultores** (D-56): pagamentos efetivos menos estornos efetivos, **pela data efetiva** de cada
  movimento (parciais incluídos), convertidos para sem IVA na proporção base ÷ valor a pagar do documento.
- Tudo limitado ao que o utilizador pode consultar: no módulo de origem **e** no painel (Dashboard/Estatísticas).
  Os filtros de equipa e responsável aplicam-se por cima, por isso nunca alargam o que se vê.
"""

from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Q

from apps.comissoes.models import Comissao, arred
from apps.contas.models import Ambito, Operacao
from apps.contas.permissoes import ambito_efetivo, filtrar
from apps.faturacao.models import DocumentoConsultor, Movimento
from apps.transacoes.models import Transacao

ZERO = Decimal(0)
MAX_MESES = 36


def _txt(v: Decimal | None) -> str | None:
    return None if v is None else f"{v:.2f}"


def _pode(u, modulo) -> bool:
    return ambito_efetivo(u, modulo, Operacao.CONSULTAR) != Ambito.NENHUM


def transacoes(u, painel: str, equipa=None, responsavel=None):
    """Vendas concluídas visíveis (sem filtro de datas)."""
    if not (_pode(u, painel) and _pode(u, "transacoes")):
        return Transacao.objects.none()
    qs = filtrar(u, "transacoes", Operacao.CONSULTAR, Transacao.objects.ativos(), campo_partilhas="partilhada_com")
    qs = filtrar(u, painel, Operacao.CONSULTAR, qs, campo_partilhas="partilhada_com")
    qs = qs.filter(estado__categoria="concluida", operacao__categoria="venda", data_escritura__isnull=False)
    if equipa:
        qs = qs.filter(responsavel__equipa_id=equipa)
    if responsavel:
        qs = qs.filter(responsavel_id=responsavel)
    return qs


COMPONENTES = (("angariacao", "consultor_imovel"), ("venda", "consultor_comprador"))


def _componentes(t, equipa, responsavel, so_de=None) -> list[str]:
    """Transações (componentes nossas) do negócio que pertencem ao filtro de equipa/responsável (D-93).
    `so_de`: negócio que o utilizador não consulta — conta só as componentes de que ele é o consultor."""
    saida = []
    for lado, campo in COMPONENTES:
        c = getattr(t, campo)
        if c is None or (responsavel and c.pk != int(responsavel)) or (equipa and c.equipa_id != int(equipa)):
            continue
        if so_de is not None and c.pk != so_de.pk:
            continue
        saida.append(lado)
    return saida


def _linhas_transacoes(u, painel, inicio, fim, equipa, responsavel):
    """[(data_escritura, valor, estado_comissao, comissao)] — uma linha por transação (componente nossa, D-93),
    com estado_comissao em apurada/por_apurar/sem_acesso e a comissão da componente (sem IVA)."""
    vistas = set(transacoes(u, painel).values_list("pk", flat=True))
    # Como nos pagamentos, cada consultor conta sempre as transações da sua componente, mesmo que a ficha do negócio
    # seja de outro responsável (só os números; a ficha continua sem acesso).
    qs = Transacao.objects.none()
    if _pode(u, painel) and _pode(u, "transacoes"):
        qs = (
            Transacao.objects.ativos()
            .filter(estado__categoria="concluida", operacao__categoria="venda", data_escritura__isnull=False)
            .filter(Q(pk__in=vistas) | Q(consultor_imovel=u) | Q(consultor_comprador=u))
            .filter(data_escritura__gte=inicio, data_escritura__lte=fim)
            .select_related("consultor_imovel", "consultor_comprador")
        )
    negocios = [(t, _componentes(t, equipa, responsavel, None if t.pk in vistas else u)) for t in qs]
    negocios = [(t, lados) for t, lados in negocios if lados]
    ids = [t.pk for t, _ in negocios]
    acesso = _pode(u, "faturacao")
    visiveis = {}
    if acesso:
        com = filtrar(u, "faturacao", Operacao.CONSULTAR, Comissao.objects.ativos(), campo_partilhas="partilhada_com")
        visiveis = {c.transacao_id: c for c in com.filter(transacao_id__in=ids)}
    existentes = set(Comissao.objects.ativos().filter(transacao_id__in=ids).values_list("transacao_id", flat=True))
    saida = []
    for t, lados in negocios:
        for lado in lados:
            dia, valor = t.data_escritura, t.valor
            if not acesso:
                saida.append((dia, valor, "sem_acesso", None))
            elif t.pk in visiveis:
                v = visiveis[t.pk].valor_do_lado(lado)
                saida.append((dia, valor, "por_apurar" if v is None else "apurada", v))
            elif t.pk in existentes:
                saida.append((dia, valor, "sem_acesso", None))  # existe, mas é de outra pessoa
            else:
                saida.append((dia, valor, "por_apurar", None))  # ainda não foi apurada
    return saida


def documentos(u, painel: str, equipa=None, responsavel=None):
    if not (_pode(u, painel) and _pode(u, "faturacao")):
        return DocumentoConsultor.objects.none()
    qs = filtrar(
        u, "faturacao", Operacao.CONSULTAR, DocumentoConsultor.objects.ativos(), campo_partilhas="partilhada_com"
    )
    # No painel, cada consultor vê o que lhe foi pago (é ele o interessado), além do que já consulta.
    qs = filtrar(u, painel, Operacao.CONSULTAR, qs, campo_responsavel="consultor", campo_partilhas="partilhada_com")
    if equipa:
        qs = qs.filter(consultor__equipa_id=equipa)
    if responsavel:
        qs = qs.filter(consultor_id=responsavel)
    return qs


def _pagamentos(u, painel, inicio, fim, equipa, responsavel) -> list[tuple[date, Decimal]]:
    """[(data_efetiva, valor sem IVA)] por documento e dia (estornos negativos)."""
    docs = {d.pk: d for d in documentos(u, painel, equipa, responsavel).select_related("tipo")}
    if not docs:
        return []
    soma = defaultdict(lambda: ZERO)
    movs = Movimento.objects.filter(
        documento_id__in=docs, estado=Movimento.Estado.EFETIVO, data_efetiva__gte=inicio, data_efetiva__lte=fim
    )
    for m in movs:
        soma[(m.documento_id, m.data_efetiva)] += m.valor if m.tipo == Movimento.Tipo.PAGAMENTO else -m.valor
    saida = []
    for (doc_id, dia), liquido in soma.items():
        d = docs[doc_id]
        a_pagar = d.liquido
        sem_iva = arred(liquido * d.base / a_pagar) if a_pagar else ZERO
        saida.append((dia, -sem_iva if d.credito else sem_iva))
    return saida


def _resumo(linhas, pagamentos, acesso_comissoes: bool, acesso_pagamentos: bool) -> dict:
    n = len(linhas)
    volume = sum((x[1] or ZERO for x in linhas), ZERO)
    apuradas = [x[3] for x in linhas if x[2] == "apurada"]
    soma_com = sum(apuradas, ZERO)
    return {
        "volume_total": _txt(volume),
        "n_transacoes": n,
        "ticket_medio": _txt(arred(volume / n)) if n else None,
        "comissoes": {
            "acesso": acesso_comissoes,
            "apuradas": _txt(soma_com) if acesso_comissoes else None,
            "media": _txt(arred(soma_com / len(apuradas))) if acesso_comissoes and apuradas else None,
            "n_apuradas": len(apuradas),
            "n_zero": sum(1 for x in apuradas if x == 0),
            "n_por_apurar": sum(1 for x in linhas if x[2] == "por_apurar"),
            "n_sem_acesso": sum(1 for x in linhas if x[2] == "sem_acesso"),
        },
        "pagas_consultores": _txt(sum((p[1] for p in pagamentos), ZERO)) if acesso_pagamentos else None,
    }


def mes_corrente(hoje: date) -> tuple[date, date]:
    inicio = hoje.replace(day=1)
    seguinte = (inicio + timedelta(days=32)).replace(day=1)
    return inicio, seguinte - timedelta(days=1)


def metricas(u, painel: str, inicio: date, fim: date, equipa=None, responsavel=None, hoje: date | None = None):
    """Resumo Financeiro do período + Volume Este Mês (sempre sem IVA nas comissões)."""
    from django.utils import timezone

    hoje = hoje or timezone.localdate()
    acesso_com = _pode(u, painel) and _pode(u, "faturacao")
    r = _resumo(
        _linhas_transacoes(u, painel, inicio, fim, equipa, responsavel),
        _pagamentos(u, painel, inicio, fim, equipa, responsavel),
        acesso_com,
        acesso_com,
    )
    a, b = mes_corrente(hoje)
    volume_mes = _linhas_transacoes(u, painel, a, b, equipa, responsavel)
    r["volume_este_mes"] = _txt(sum((x[1] or ZERO for x in volume_mes), ZERO))
    r["periodo"] = {"inicio": inicio.isoformat(), "fim": fim.isoformat()}
    r["acesso_transacoes"] = _pode(u, painel) and _pode(u, "transacoes")
    return r


def meses(inicio: date, fim: date) -> list[tuple[date, date]]:
    saida = []
    a = inicio.replace(day=1)
    while a <= fim and len(saida) < MAX_MESES:
        _, b = mes_corrente(a)
        saida.append((max(a, inicio), min(b, fim)))
        a = b + timedelta(days=1)
    return saida


def evolucao(u, painel, inicio, fim, equipa=None, responsavel=None) -> list[dict]:
    """Mês a mês: volume, n.º, comissões apuradas e pagas aos consultores (sem IVA)."""
    periodos = meses(inicio, fim)
    if not periodos:
        return []
    fim = periodos[-1][1]
    linhas = _linhas_transacoes(u, painel, inicio, fim, equipa, responsavel)
    pags = _pagamentos(u, painel, inicio, fim, equipa, responsavel)
    acesso = _pode(u, painel) and _pode(u, "faturacao")
    saida = []
    for a, b in periodos:
        r = _resumo([x for x in linhas if a <= x[0] <= b], [p for p in pags if a <= p[0] <= b], acesso, acesso)
        saida.append({"mes": a.strftime("%Y-%m"), **r})
    return saida


def filtro_pessoas(u, painel: str):
    """Equipas e pessoas que o utilizador pode escolher nos filtros (pelo âmbito do painel)."""
    from apps.contas.models import Equipa, Utilizador

    ambito = ambito_efetivo(u, painel, Operacao.CONSULTAR)
    pessoas = Utilizador.objects.filter(is_active=True)
    equipas = Equipa.objects.filter(ativa=True)
    if ambito == Ambito.TODOS:
        pass
    elif ambito == Ambito.EQUIPA and u.equipa_id:
        pessoas = pessoas.filter(Q(equipa_id=u.equipa_id) | Q(pk=u.pk))
        equipas = equipas.filter(pk=u.equipa_id)
    else:
        pessoas = pessoas.filter(pk=u.pk)
        equipas = equipas.none()
    return {
        "equipas": [{"id": e.pk, "nome": e.nome} for e in equipas.order_by("nome")],
        "pessoas": [{"id": p.pk, "nome": p.nome} for p in pessoas.order_by("nome")],
    }
