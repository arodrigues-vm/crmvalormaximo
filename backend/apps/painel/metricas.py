"""Métricas comerciais e financeiras do Dashboard e das Estatísticas (Cap. 21, D-03, Q03/Q05, AT-06, D-56).

Uma só fonte para o Dashboard e para as Estatísticas (não duplicar métricas):

- **Transações elegíveis**: vendas com estado de categoria «concluída» e **data da escritura** no período.
- **Volume Total** = soma dos valores; **N.º Transações**; **Ticket Médio** = Volume ÷ N.º (sem dividir por 0).
- **Comissão Média** = soma das comissões **apuradas** (sem IVA) ÷ n.º de transações com comissão apurada,
  incluindo as de 0 € confirmado e excluindo as por apurar (desconhecidas). Mostra-se o denominador.
- **Comissões apuradas**: soma das comissões (sem IVA) dessas transações.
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


def _linhas_transacoes(u, painel, inicio, fim, equipa, responsavel):
    """[(data_escritura, valor, estado_comissao, comissao)] com estado_comissao em apurada/por_apurar/sem_acesso."""
    qs = transacoes(u, painel, equipa, responsavel).filter(data_escritura__gte=inicio, data_escritura__lte=fim)
    linhas = list(qs.values_list("pk", "data_escritura", "valor"))
    acesso = _pode(u, "faturacao")
    visiveis = {}
    if acesso:
        com = filtrar(u, "faturacao", Operacao.CONSULTAR, Comissao.objects.ativos(), campo_partilhas="partilhada_com")
        visiveis = dict(com.filter(transacao_id__in=[x[0] for x in linhas]).values_list("transacao_id", "valor_final"))
    existentes = set(
        Comissao.objects.ativos().filter(transacao_id__in=[x[0] for x in linhas]).values_list("transacao_id", flat=True)
    )
    saida = []
    for pk, dia, valor in linhas:
        if not acesso:
            saida.append((dia, valor, "sem_acesso", None))
        elif pk in visiveis:
            v = visiveis[pk]
            saida.append((dia, valor, "por_apurar" if v is None else "apurada", v))
        elif pk in existentes:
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
        a_pagar = d.total - d.retencao
        sem_iva = arred(liquido * d.base / a_pagar) if a_pagar else ZERO
        saida.append((dia, -sem_iva if d.credito else sem_iva))
    return saida


def _resumo(linhas, pagamentos, acesso_comissoes: bool, acesso_pagamentos: bool) -> dict:
    n = len(linhas)
    volume = sum((x[1] for x in linhas), ZERO)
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
    volume_mes = transacoes(u, painel, equipa, responsavel).filter(data_escritura__gte=a, data_escritura__lte=b)
    r["volume_este_mes"] = _txt(sum(volume_mes.values_list("valor", flat=True), ZERO))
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
