"""Estatísticas da angariação (Fase E, especificação 6). Tudo calculado no servidor, respeitando os âmbitos (D-18):
cada pessoa só conta as oportunidades e os CMI que pode consultar.

Definições (documentadas no manual 21.13):
- Contactos: registos de contacto (não anulados) de oportunidades, pela data do contacto.
- Reuniões marcadas: contactos com resultado de categoria `reuniao_marcada`.
- Reuniões realizadas: reuniões de angariação com a data no período e resultado registado.
- Acordos: reuniões realizadas com resultado `acordo_exclusivo` / `acordo_nao_exclusivo`.
- Rácios: marcadas ÷ contactos e acordos ÷ realizadas, em %, com aviso abaixo dos mínimos (parâmetros).
- Dias até à venda (D-60 j, D-88): do início do CMI à data de aceitação da proposta (sem ela, a da última ronda).
- Carteira: CMI em curso e em vigor, regime de categoria «exclusivo», imóvel de tipo de categoria «residencial»,
  face à meta (parâmetro). É a situação de hoje (não depende do período).
Sem projeções: só o que está registado.
"""

from collections import defaultdict
from decimal import Decimal

from django.db.models import Count, Max, Q
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.configuracao.models import parametro
from apps.contas.models import Operacao
from apps.contas.permissoes import filtrar
from apps.oportunidades.models import Oportunidade

from .models import RegistoContacto, ReuniaoAngariacao

ACORDOS = ("acordo_exclusivo", "acordo_nao_exclusivo")


def racio(a: int, b: int) -> str | None:
    if not b:
        return None
    return str((Decimal(a) * 100 / Decimal(b)).quantize(Decimal("0.1")))


def _abaixo(valor: str | None, minimo) -> bool:
    return valor is not None and Decimal(valor) < Decimal(str(minimo))


def _ops(u, f):
    qs = filtrar(u, "oportunidades", Operacao.CONSULTAR, Oportunidade.objects.ativos(),
                 campo_partilhas="partilhada_com")  # fmt: skip
    if f.get("responsavel"):
        qs = qs.filter(responsavel_id=f["responsavel"])
    if f.get("equipa"):
        qs = qs.filter(responsavel__equipa_id=f["equipa"])
    if f.get("origem"):
        qs = qs.filter(origem_id=f["origem"])
    if f.get("zona"):
        qs = qs.filter(imovel__zona_comercial_id=f["zona"])
    return qs


def _cmis(u, f):
    from apps.angariacoes.models import Angariacao

    qs = filtrar(u, "angariacoes", Operacao.CONSULTAR, Angariacao.objects.ativos(), campo_partilhas="partilhada_com")
    if f.get("responsavel"):
        qs = qs.filter(responsavel_id=f["responsavel"])
    if f.get("equipa"):
        qs = qs.filter(responsavel__equipa_id=f["equipa"])
    if f.get("zona"):
        qs = qs.filter(imovel__zona_comercial_id=f["zona"])
    return qs


def _linha(contactos=0, marcadas=0, realizadas=0, excl=0, nao_excl=0) -> dict:
    acordos = excl + nao_excl
    return {"contactos": contactos, "reunioes_marcadas": marcadas, "reunioes_realizadas": realizadas,
            "acordos_exclusivo": excl, "acordos_nao_exclusivo": nao_excl, "acordos": acordos,
            "racio_reuniao": racio(marcadas, contactos), "racio_acordo": racio(acordos, realizadas)}  # fmt: skip


def _dias_ate_venda(u, f, inicio, fim) -> list[dict]:
    """Um registo por CMI com proposta aceite no período: dias desde o início do CMI."""
    from apps.propostas.models import Proposta

    saida = []
    cmis = _cmis(u, f).filter(data_inicio__isnull=False).select_related("responsavel")
    for cmi in cmis:
        aceite = (
            Proposta.objects.ativos()
            .filter(imovel_id=cmi.imovel_id, estado__categoria="aceite")
            .annotate(data_aceite=Coalesce("data_aceitacao", Max("rondas__data")))
            .filter(data_aceite__gte=cmi.data_inicio, data_aceite__range=(inicio, fim))
            .order_by("data_aceite")
            .first()
        )
        if aceite:
            saida.append({"responsavel": cmi.responsavel_id, "nome": cmi.responsavel.nome,
                          "dias": (aceite.data_aceite - cmi.data_inicio).days})  # fmt: skip
    return saida


def _media(valores) -> str | None:
    return str((Decimal(sum(valores)) / len(valores)).quantize(Decimal("0.1"))) if valores else None


def estatisticas(u, inicio, fim, f: dict, hoje=None) -> dict:
    hoje = hoje or timezone.localdate()
    ops = _ops(u, f)
    contactos = RegistoContacto.objects.ativos().filter(
        oportunidade__in=ops.values("pk"), interacao__anulada_em__isnull=True,
        interacao__momento__date__range=(inicio, fim))  # fmt: skip
    reunioes = ReuniaoAngariacao.objects.ativos().filter(
        oportunidade__in=ops.values("pk"), resultado__isnull=False, data__date__range=(inicio, fim))  # fmt: skip

    # Por consultor (responsável da oportunidade).
    por = defaultdict(lambda: defaultdict(int))
    nomes = {}
    for r in contactos.values("oportunidade__responsavel_id", "oportunidade__responsavel__nome").annotate(
        n=Count("id"), m=Count("id", filter=Q(resultado__categoria="reuniao_marcada"))):  # fmt: skip
        k = r["oportunidade__responsavel_id"]
        nomes[k] = r["oportunidade__responsavel__nome"]
        por[k]["contactos"], por[k]["marcadas"] = r["n"], r["m"]
    for r in reunioes.values("oportunidade__responsavel_id", "oportunidade__responsavel__nome").annotate(
        n=Count("id"), e=Count("id", filter=Q(resultado__categoria="acordo_exclusivo")),
        ne=Count("id", filter=Q(resultado__categoria="acordo_nao_exclusivo"))):  # fmt: skip
        k = r["oportunidade__responsavel_id"]
        nomes[k] = r["oportunidade__responsavel__nome"]
        por[k]["realizadas"], por[k]["excl"], por[k]["nao_excl"] = r["n"], r["e"], r["ne"]

    dias = _dias_ate_venda(u, f, inicio, fim)
    dias_por = defaultdict(list)
    for d in dias:
        dias_por[d["responsavel"]].append(d["dias"])
        nomes.setdefault(d["responsavel"], d["nome"])

    from apps.angariacoes.models import Angariacao

    carteira = (_cmis(u, f).filter(situacao=Angariacao.Situacao.EM_CURSO, regime__categoria="exclusivo",
                                   imovel__tipo__categoria="residencial")
                .filter(Q(data_fim_vigente__isnull=True) | Q(data_fim_vigente__gte=hoje)))  # fmt: skip
    carteira_por = {r["responsavel_id"]: r["n"] for r in carteira.values("responsavel_id").annotate(n=Count("id"))}
    for r in carteira.values("responsavel_id", "responsavel__nome").distinct():
        nomes.setdefault(r["responsavel_id"], r["responsavel__nome"])

    min_reuniao, min_acordo = parametro("angariacao_racio_min_reuniao"), parametro("angariacao_racio_min_acordo")
    meta = int(parametro("angariacao_meta_exclusivos"))

    def completa(linha, dias_lista, cart):
        return {**linha, "dias_ate_venda": _media(dias_lista), "vendas_com_dias": len(dias_lista),
                "carteira_exclusivos": cart,
                "aviso_reuniao": _abaixo(linha["racio_reuniao"], min_reuniao),
                "aviso_acordo": _abaixo(linha["racio_acordo"], min_acordo)}  # fmt: skip

    consultores = []
    for k, nome in sorted(nomes.items(), key=lambda x: x[1] or ""):
        p = por[k]
        linha = _linha(p["contactos"], p["marcadas"], p["realizadas"], p["excl"], p["nao_excl"])
        consultores.append({"id": k, "nome": nome, **completa(linha, dias_por[k], carteira_por.get(k, 0))})
    total = _linha(*(sum(por[k][c] for k in por) for c in ("contactos", "marcadas", "realizadas", "excl", "nao_excl")))
    total = completa(total, [d["dias"] for d in dias], sum(carteira_por.values()))

    # Objeções: quantas vezes ouvidas (contactos + reuniões) e, nas reuniões com a objeção, quantas deram acordo.
    T_c, T_r = RegistoContacto.objecoes.through, ReuniaoAngariacao.objecoes.through
    obj = defaultdict(lambda: {"objecao": "", "ouvida": 0, "reunioes": 0, "acordos": 0})
    for r in (T_c.objects.filter(registocontacto__in=contactos.values("pk")).values("objecao_id", "objecao__objecao")
              .annotate(n=Count("id"))):  # fmt: skip
        o = obj[r["objecao_id"]]
        o["objecao"], o["ouvida"] = r["objecao__objecao"], o["ouvida"] + r["n"]
    acordo = Q(reuniaoangariacao__resultado__categoria__in=ACORDOS)
    linhas_r = T_r.objects.filter(reuniaoangariacao__in=reunioes.values("pk")).values("objecao_id", "objecao__objecao")
    for r in linhas_r.annotate(n=Count("id"), a=Count("id", filter=acordo)):
        o = obj[r["objecao_id"]]
        o["objecao"] = r["objecao__objecao"]
        o["ouvida"] += r["n"]
        o["reunioes"], o["acordos"] = r["n"], r["a"]
    objecoes = sorted(({"id": k, **v, "pct_acordo": racio(v["acordos"], v["reunioes"])} for k, v in obj.items()),
                      key=lambda x: (-x["ouvida"], x["objecao"]))[:15]  # fmt: skip

    # Guiões: usos e taxa de reunião marcada, por versão (D-60 k: comparar antes e depois de um ajuste).
    gs = {}
    for r in (contactos.filter(guiao__isnull=False).values("guiao_id", "guiao__titulo", "guiao_versao")
              .annotate(n=Count("id"), m=Count("id", filter=Q(resultado__categoria="reuniao_marcada")))
              .order_by("guiao_id", "guiao_versao")):  # fmt: skip
        g = gs.setdefault(r["guiao_id"], {"id": r["guiao_id"], "titulo": r["guiao__titulo"], "usos": 0,
                                          "reunioes_marcadas": 0, "versoes": []})  # fmt: skip
        g["usos"] += r["n"]
        g["reunioes_marcadas"] += r["m"]
        g["versoes"].append({"versao": r["guiao_versao"], "usos": r["n"], "reunioes_marcadas": r["m"],
                             "taxa": racio(r["m"], r["n"])})  # fmt: skip
    guioes = sorted(({**g, "taxa": racio(g["reunioes_marcadas"], g["usos"])} for g in gs.values()),
                    key=lambda x: (-x["usos"], x["titulo"]))  # fmt: skip

    return {
        "periodo": {"inicio": inicio.isoformat(), "fim": fim.isoformat()},
        "minimos": {"racio_reuniao": min_reuniao, "racio_acordo": min_acordo, "meta_exclusivos": meta},
        "total": total,
        "consultores": consultores,
        "objecoes": objecoes,
        "guioes": guioes,
    }
