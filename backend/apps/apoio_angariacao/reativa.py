"""Angariação reativa (Fase D, especificação 5.4): para uma Procura, os proprietários que recusaram e cujo imóvel é
compatível.

Regras (no servidor):
- Entram oportunidades visíveis a quem pede, que não estejam «Angariada», e que estejam «Perdida» ou cujo último
  contacto ou última reunião tenha terminado em «recusou».
- Com imóvel registado: o mesmo motor das correspondências (`procuras/correspondencias.avaliar`).
- Sem imóvel: os campos provisórios da oportunidade (tipo, tipologia, localidade, preço pretendido). O que coincide
  fica «por confirmar» (é provisório); o que comprovadamente não coincide exclui; a localidade em texto livre, se
  não coincidir com nenhum nome da procura, fica «por confirmar» (não se esconde nem se inventa).
- Preço: o pretendido pelo proprietário (ou o do imóvel) até ao orçamento + tolerância da procura.
- O comprador nunca é identificado no guião: só a história (tipologia, zona, orçamento).
"""

import unicodedata
from decimal import Decimal

from django.db.models import OuterRef, Q, Subquery

from apps.contas.models import Operacao
from apps.contas.permissoes import filtrar, pode_no_registo
from apps.oportunidades.models import Oportunidade
from apps.procuras.correspondencias import CUMPRE, DESCONHECIDO, NAO_CUMPRE, Avaliacao, _euros, avaliar
from apps.procuras.models import Procura

from .models import RegistoContacto, ReuniaoAngariacao

RECUSOU = "recusou"


def _sem_acentos(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t or "") if unicodedata.category(c) != "Mn").lower().strip()


def procura_visivel(u, pk):
    p = Procura.objects.ativos().filter(pk=pk or 0).first()
    if p and pode_no_registo(u, "procuras", Operacao.CONSULTAR, p, campo_partilhas="partilhada_com"):
        return p
    return None


def _cache(p: Procura) -> dict:
    return {
        "tipos": set(p.tipos.values_list("pk", flat=True)),
        "tipologias": set(p.tipologias.values_list("pk", flat=True)),
        "concelhos": set(p.concelhos.values_list("pk", flat=True)),
        "freguesias": set(p.freguesias.values_list("pk", flat=True)),
        "zonas": set(p.zonas_comerciais.values_list("pk", flat=True)),
        "exteriores": {v.pk: v.nome for v in p.zonas_exteriores.all()},
        "condicoes": set(p.condicoes_fisicas.values_list("pk", flat=True)),
        "nomes_local": [
            _sem_acentos(n)
            for n in [
                *p.concelhos.values_list("nome", flat=True),
                *p.freguesias.values_list("nome", flat=True),
                *p.zonas_comerciais.values_list("nome", flat=True),
            ]  # fmt: skip
        ],
    }


def _preco(a: Avaliacao, p: Procura, preco: Decimal | None, origem: str):
    if p.orcamento_max is None:
        return
    if preco is None:
        a.grupo_preco = 2
        a.juntar("preco", DESCONHECIDO, True, "preço pretendido não indicado")
    elif preco <= p.orcamento_max:
        a.grupo_preco = 0
        a.juntar("preco", CUMPRE, True, f"{_euros(preco)} ({origem}) dentro do orçamento ({_euros(p.orcamento_max)})")
    elif preco <= p.teto:
        a.grupo_preco = 1
        a.juntar("preco", CUMPRE, True, f"{_euros(preco)} ({origem}) dentro da tolerância (máximo {_euros(p.teto)})")
    else:
        a.juntar("preco", NAO_CUMPRE, True, f"{_euros(preco)} ({origem}) acima do máximo ({_euros(p.teto)})")


def avaliar_oportunidade(p: Procura, op: Oportunidade, c: dict) -> Avaliacao:
    if op.imovel_id:
        a = avaliar(p, op.imovel, c)
        if op.preco_pretendido is not None and op.imovel.preco is None:
            # O imóvel não tem preço: usa-se o que o proprietário pediu.
            a.criterios = [x for x in a.criterios if x["criterio"] != "preco"]
            a.excluido = any(x["obrigatorio"] and x["estado"] == NAO_CUMPRE for x in a.criterios)
            _preco(a, p, op.preco_pretendido, "pretendido pelo proprietário")
        return a
    a = Avaliacao()
    _preco(a, p, op.preco_pretendido, "pretendido pelo proprietário")
    provisorio = "dado provisório da oportunidade, por confirmar"
    for criterio, conjunto, valor, imp in (
        ("tipo", c["tipos"], op.tipo_imovel, p.imp_tipos),
        ("tipologia", c["tipologias"], op.tipologia, p.imp_tipologias),
    ):
        if not conjunto:
            continue
        if valor is None:
            a.juntar(criterio, DESCONHECIDO, imp == "obrigatorio", "não indicado na oportunidade")
        elif valor.pk in conjunto:
            a.juntar(criterio, DESCONHECIDO, imp == "obrigatorio", f"{valor.nome} ({provisorio})")
        else:
            a.juntar(criterio, NAO_CUMPRE, imp == "obrigatorio", f"{valor.nome} ({provisorio})")
    if c["nomes_local"]:
        local = _sem_acentos(op.localidade)
        coincide = bool(local) and any(n and (n in local or local in n) for n in c["nomes_local"])
        det = f"{op.localidade} ({provisorio})" if local else "localidade não indicada na oportunidade"
        if not coincide and local:
            det = f"{op.localidade}: não coincide com os nomes da procura; confirme a zona"
        a.juntar("localizacao", DESCONHECIDO, p.imp_localizacao == "obrigatorio", det)
    return a


def candidatas(u):
    """Oportunidades visíveis, não angariadas, perdidas ou com a última recusa registada."""
    ult_contacto = (RegistoContacto.objects.ativos().filter(oportunidade=OuterRef("pk"),
                    interacao__anulada_em__isnull=True).order_by("-interacao__momento", "-id")
                    .values("resultado__categoria")[:1])  # fmt: skip
    ult_reuniao = (ReuniaoAngariacao.objects.ativos().filter(oportunidade=OuterRef("pk"))
                   .order_by("-data", "-id").values("resultado__categoria")[:1])  # fmt: skip
    qs = filtrar(u, "oportunidades", Operacao.CONSULTAR, Oportunidade.objects.ativos(),
                 campo_partilhas="partilhada_com")  # fmt: skip
    qs = qs.annotate(ult_contacto=Subquery(ult_contacto), ult_reuniao=Subquery(ult_reuniao))
    qs = qs.exclude(estado__categoria="ganha").filter(
        Q(estado__categoria="perdida") | Q(ult_contacto=RECUSOU) | Q(ult_reuniao=RECUSOU))  # fmt: skip
    return qs.select_related(
        "entidade", "estado", "tipo_imovel", "tipologia", "responsavel", "imovel__tipo", "imovel__tipologia",
        "imovel__freguesia__concelho", "imovel__zona_comercial", "imovel__condicao_fisica",
    ).prefetch_related("imovel__zonas_exteriores")  # fmt: skip


def _motivo(op) -> str:
    partes = []
    if op.estado_id and op.estado.categoria == "perdida":
        partes.append(op.estado.nome)
    if op.ult_contacto == RECUSOU:
        partes.append("recusou no último contacto")
    if op.ult_reuniao == RECUSOU:
        partes.append("recusou na última reunião")
    return "; ".join(partes)


def proprietarios_para_procura(p: Procura, u, limite: int = 100) -> list[dict]:
    from apps.entidades.models import Entidade

    c = _cache(p)
    ents = set(filtrar(u, "entidades", Operacao.CONSULTAR, Entidade.objects.ativos(),
                       campo_partilhas="partilhada_com").values_list("pk", flat=True))  # fmt: skip
    saida = []
    for op in candidatas(u).exclude(entidade_id=p.entidade_id):
        a = avaliar_oportunidade(p, op, c)
        if a.excluido:
            continue
        im = op.imovel if op.imovel_id else None
        tipologia = (im.tipologia if im and im.tipologia_id else None) or op.tipologia
        saida.append({
            "oportunidade": {"id": op.pk, "referencia": op.referencia,
                             "entidade": op.entidade.nome_completo if op.entidade_id in ents else None,
                             "estado": op.estado.nome if op.estado_id else None,
                             "responsavel": op.responsavel.nome},
            "imovel": {"id": im.pk, "referencia": im.referencia} if im else None,
            "descricao": " ".join(filter(None, [tipologia and tipologia.nome,
                                                (im.localidade if im else "") or op.localidade])),
            "preco": str(op.preco_pretendido if op.preco_pretendido is not None else (im.preco if im else "") or "")
            or None,
            "motivo": _motivo(op),
            "pode_contactar": pode_no_registo(u, "oportunidades", Operacao.EDITAR, op,
                                              campo_partilhas="partilhada_com"),
            "criterios": a.criterios,
            "obrigatorios_por_confirmar": a.obrigatorios_por_confirmar,
            "_chave": (a.obrigatorios_por_confirmar, a.grupo_preco, -a.preferencias_cumpridas, op.pk),
        })  # fmt: skip
    saida.sort(key=lambda r: r.pop("_chave"))
    return saida[:limite]


def historia_comprador(p: Procura) -> dict:
    """Campos do guião com a história do comprador (sem o identificar): tipologia, zona e orçamento."""
    tipologias = " ou ".join(p.tipologias.values_list("nome", flat=True))
    zonas = [*p.zonas_comerciais.values_list("nome", flat=True), *p.freguesias.values_list("nome", flat=True),
             *p.concelhos.values_list("nome", flat=True)]  # fmt: skip
    brutos = {
        "tipologia": tipologias,
        "zona": ", ".join(zonas[:3]),
        "preco": _euros(p.orcamento_max) if p.orcamento_max is not None else "",
    }
    return {k: v for k, v in brutos.items() if v}
