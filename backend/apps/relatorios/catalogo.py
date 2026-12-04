"""Colunas, filtros e dados dos relatórios (F4-08, D-58).

As colunas saem dos campos de cada módulo (com os nomes alterados pelo Administrador, D-44) e dos campos
acrescentados. Os dados vêm sempre do servidor, filtrados pelas permissões de quem gera (consultar para ver,
exportar para descarregar), no momento do pedido."""

import json
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from django.db import models
from django.utils import timezone
from rest_framework import serializers

from apps.configuracao.models import Disposicao, ValorLista
from apps.configuracao.personalizados import ECRAS, TIPOS_RELACAO, definicoes, modelo_do_ecra
from apps.contas.models import Operacao
from apps.contas.permissoes import filtrar, pode

RELATORIOS = ["entidades", "imoveis", "angariacoes", "oportunidades", "procuras", "visitas", "propostas",
              "transacoes", "tarefas", "agenda"]  # fmt: skip
MAX_LINHAS = 10_000
MAX_PREVIA = 100
EXCLUIR = {"id", "versao", "campos_personalizados", "eliminado_em", "eliminado_por", "criado_por", "atualizado_por",
           "efeitos_aplicados", "fotografia", "fotografia_miniatura", "duplicado_de", "origem_id", "mk_numero",
           "mk_semana", "incluida"}  # fmt: skip
MOEDA = ("preco", "valor", "orcamento", "sinal_valor")
OMISSAO = {
    "entidades": ["referencia", "nome_completo", "email", "telefone_principal", "localidade", "status", "responsavel"],
    "imoveis": ["referencia", "tipo", "tipologia", "localidade", "preco", "estado_comercializacao", "responsavel"],
    "angariacoes": ["referencia", "imovel", "numero_contrato", "data_inicio", "data_fim_vigente", "situacao",
                    "responsavel"],
    "oportunidades": ["referencia", "entidade", "localidade", "preco_pretendido", "estado", "origem", "responsavel"],
    "procuras": ["referencia", "entidade", "pretende", "orcamento_max", "estado", "urgencia", "responsavel"],
    "visitas": ["referencia", "data", "hora_entrada", "imovel", "entidade", "estado", "responsavel"],
    "propostas": ["referencia", "imovel", "entidade", "estado", "criado_em", "responsavel"],
    "transacoes": ["referencia", "imovel", "entidade", "operacao", "valor", "estado", "data_escritura",
                   "responsavel"],
    "tarefas": ["referencia", "titulo", "categoria", "estado", "prioridade", "prazo", "responsavel"],
    "agenda": ["referencia", "titulo", "tipo", "inicio", "local", "estado", "responsavel"],
}  # fmt: skip


NOMES = json.loads((Path(__file__).parent / "nomes.json").read_text(encoding="utf-8"))
FIXOS = {"referencia": "Referência", "criado_em": "Criado em", "atualizado_em": "Atualizado em",
         "nome_completo": "Nome completo", "responsavel": "Responsável", "estado": "Estado"}  # fmt: skip


@dataclass
class Coluna:
    chave: str
    nome: str
    tipo: str  # texto, numero, moeda, data, momento, sim_nao, hora
    campo: str | None = None  # campo do modelo (None = campo acrescentado ou calculado)
    lista: str | None = None  # chave da lista configurável (filtro por valores)
    relacao: bool = False
    cp: object = None
    calcular: object = None
    extra: dict = field(default_factory=dict)

    def json(self):
        periodo = self.tipo in ("data", "momento") and bool(self.campo)
        return {"chave": self.chave, "nome": self.nome, "tipo": self.tipo, "lista": self.lista,
                "ordenavel": self.campo is not None, "periodo": periodo}  # fmt: skip


def _telefone_principal(o):
    tels = sorted(o.telefones.all(), key=lambda t: (not t.principal, t.ordem, t.pk))
    return tels[0].numero_e164 if tels else None


CALCULADAS = {"entidades": {"telefone_principal": ("Telefone principal", _telefone_principal, "telefones")}}
TIPOS_CP = {"moeda": "moeda", "decimal": "numero", "inteiro": "numero", "data": "data", "sim_nao": "sim_nao"}


def _tipo(f):
    if isinstance(f, models.BooleanField):
        return "sim_nao"
    if isinstance(f, models.DateTimeField):
        return "momento"
    if isinstance(f, models.DateField):
        return "data"
    if isinstance(f, models.TimeField):
        return "hora"
    if isinstance(f, models.DecimalField):
        return "moeda" if f.name.startswith(MOEDA) else "numero"
    if isinstance(f, models.IntegerField | models.FloatField) and not f.is_relation:
        return "numero"
    return "texto"


def colunas(ecra) -> dict[str, Coluna]:
    modelo = modelo_do_ecra(ecra)
    d = Disposicao.objects.filter(modulo=ecra).first()
    rotulos = (d.rotulos if d else {}) or {}
    saida: dict[str, Coluna] = {}
    for f in modelo._meta.concrete_fields:
        if f.name in EXCLUIR or isinstance(f, models.FileField | models.JSONField):
            continue
        nome = rotulos.get(f.name) or NOMES.get(ecra, {}).get(f.name) or FIXOS.get(f.name) or str(f.verbose_name)
        nome = nome[:1].upper() + nome[1:]
        lista = None
        if f.is_relation and f.related_model is ValorLista:
            lista = (f.remote_field.limit_choices_to or {}).get("lista__chave")
        saida[f.name] = Coluna(f.name, nome, "texto" if f.is_relation else _tipo(f), campo=f.name, lista=lista,
                               relacao=f.is_relation)  # fmt: skip
    for chave, (nome, fn, _) in CALCULADAS.get(ecra, {}).items():
        saida[chave] = Coluna(chave, nome, "texto", calcular=fn)
    for c in definicoes(ecra, so_ativos=True):
        if c.tipo in TIPOS_RELACAO:
            continue  # ligações a outros registos: ficam fora (podem mostrar registos sem acesso)
        tipo = ("moeda" if c.formato == "moeda" else "numero") if c.tipo == "calculado" else TIPOS_CP.get(c.tipo)
        saida[c.chave] = Coluna(c.chave, c.nome, tipo or "texto", cp=c)
    return saida


def modulo_de(ecra):
    return ECRAS[ecra][1]


def pode_ecra(u, ecra, op=Operacao.CONSULTAR) -> bool:
    if ecra == "tarefas":
        from apps.tarefas.servicos import pode_algum

        return pode_algum(u, op)
    return pode(u, modulo_de(ecra), op)


def visiveis(u, ecra, op):
    modelo = modelo_do_ecra(ecra)
    qs = modelo.objects.ativos()
    if ecra == "tarefas":
        from apps.tarefas.servicos import visiveis as tarefas_visiveis

        return tarefas_visiveis(u, op, qs).exclude(incluida=False)
    partilhas = "partilhada_com" if any(f.name == "partilhada_com" for f in modelo._meta.many_to_many) else None
    return filtrar(u, modulo_de(ecra), op, qs, campo_partilhas=partilhas)


# Validação da definição ----------------------------------------------------------------------------------


def validar(ecra, definicao) -> dict:
    """Normaliza {colunas, filtros, ordem}; recusa chaves desconhecidas."""
    if ecra not in RELATORIOS:
        raise serializers.ValidationError({"ecra": "Módulo sem relatórios."})
    cols = colunas(ecra)
    escolhidas = definicao.get("colunas") or OMISSAO[ecra]
    if not isinstance(escolhidas, list) or not escolhidas or len(escolhidas) > 60:
        raise serializers.ValidationError({"colunas": "Escolha entre 1 e 60 colunas."})
    if any(c not in cols for c in escolhidas) or len(set(escolhidas)) != len(escolhidas):
        raise serializers.ValidationError({"colunas": "Coluna inexistente ou repetida."})
    f = definicao.get("filtros") or {}
    if not isinstance(f, dict):
        raise serializers.ValidationError({"filtros": "Filtros inválidos."})
    limpo = {}
    per = f.get("periodo") or {}
    if per.get("campo"):
        c = cols.get(per["campo"])
        if not c or not c.json()["periodo"]:
            raise serializers.ValidationError({"filtros": "Campo de período inválido."})
        try:
            de = date.fromisoformat(per["de"]) if per.get("de") else None
            ate = date.fromisoformat(per["ate"]) if per.get("ate") else None
        except (TypeError, ValueError) as e:
            raise serializers.ValidationError({"filtros": "Datas inválidas."}) from e
        if de and ate and de > ate:
            raise serializers.ValidationError({"filtros": "A data inicial é posterior à final."})
        limpo["periodo"] = {"campo": per["campo"], "de": per.get("de") or "", "ate": per.get("ate") or ""}
    listas = f.get("listas") or {}
    if not isinstance(listas, dict):
        raise serializers.ValidationError({"filtros": "Filtros inválidos."})
    limpo["listas"] = {}
    for chave, ids in listas.items():
        c = cols.get(chave)
        if not c or not c.lista or not isinstance(ids, list) or any(not isinstance(i, int) for i in ids):
            raise serializers.ValidationError({"filtros": f"Filtro inválido: {chave}."})
        if ids:
            limpo["listas"][chave] = ids
    resp = f.get("responsaveis") or []
    if not isinstance(resp, list) or any(not isinstance(i, int) for i in resp):
        raise serializers.ValidationError({"filtros": "Responsáveis inválidos."})
    if resp:
        limpo["responsaveis"] = resp
    ordem = definicao.get("ordem") or []
    if not isinstance(ordem, list) or len(ordem) > 3:
        raise serializers.ValidationError({"ordem": "Até 3 critérios de ordenação."})
    ordem_limpa = []
    for o in ordem:
        c = cols.get((o or {}).get("coluna"))
        if not c or not c.campo:
            raise serializers.ValidationError({"ordem": "Coluna de ordenação inválida."})
        ordem_limpa.append({"coluna": c.chave, "desc": bool(o.get("desc"))})
    return {"colunas": escolhidas, "filtros": limpo, "ordem": ordem_limpa}


def _campo_ordem(modelo, c):
    f = modelo._meta.get_field(c.campo)
    if not f.is_relation:
        return c.campo
    rel = f.related_model
    for nome in ("nome_completo", "nome", "referencia"):
        if any(x.name == nome for x in rel._meta.concrete_fields):
            return f"{c.campo}__{nome}"
    return c.campo


def consultar(u, ecra, definicao, op, qs=None):
    """(colunas, queryset filtrado e ordenado). `qs` permite partir de uma lista já filtrada pelo ecrã."""
    d = validar(ecra, definicao)
    cols = colunas(ecra)
    modelo = modelo_do_ecra(ecra)
    base = visiveis(u, ecra, op)
    da_lista = qs is not None
    qs = base if qs is None else qs.filter(pk__in=base.values("pk"))
    f = d["filtros"]
    if f.get("periodo"):
        p = f["periodo"]
        c = cols[p["campo"]]
        sufixo = "__date" if c.tipo == "momento" else ""
        if p["de"]:
            qs = qs.filter(**{f"{c.campo}{sufixo}__gte": p["de"]})
        if p["ate"]:
            qs = qs.filter(**{f"{c.campo}{sufixo}__lte": p["ate"]})
    for chave, ids in f.get("listas", {}).items():
        qs = qs.filter(**{f"{cols[chave].campo}_id__in": ids})
    if f.get("responsaveis") and "responsavel" in cols:
        qs = qs.filter(responsavel_id__in=f["responsaveis"])
    escolhidas = [cols[k] for k in d["colunas"]]
    rel = [c.campo for c in escolhidas if c.relacao]
    if rel:
        qs = qs.select_related(*rel)
    pref = [CALCULADAS[ecra][c.chave][2] for c in escolhidas if c.calcular]
    if pref:
        qs = qs.prefetch_related(*pref)
    ordem = [("-" if o["desc"] else "") + _campo_ordem(modelo, cols[o["coluna"]]) for o in d["ordem"]]
    if ordem:
        qs = qs.order_by(*ordem, "pk")
    elif not da_lista or not qs.ordered:
        qs = qs.order_by("-pk")
    return d, escolhidas, qs


def _valor(o, c, nomes_listas, refs=None):
    if c.calcular:
        return c.calcular(o)
    if c.cp is not None and c.cp.tipo == "calculado":
        from apps.configuracao.calculos import calcular, referencias

        r = calcular(c.cp, o, refs if refs is not None else referencias(c.cp.ecra))
        return None if r is None else Decimal(r)
    if c.cp is not None:
        v = (o.campos_personalizados or {}).get(c.chave)
        if v is None:
            return None
        if c.cp.tipo in ("lista", "lista_multipla"):
            ids = v if isinstance(v, list) else [v]
            return ", ".join(nomes_listas.get(i, "—") for i in ids)
        if c.tipo == "moeda" or c.tipo == "numero":
            try:
                return Decimal(str(v))
            except Exception:  # noqa: BLE001
                return str(v)
        if c.tipo == "data":
            try:
                return date.fromisoformat(v)
            except (TypeError, ValueError):
                return str(v)
        return v
    if c.relacao:
        r = getattr(o, c.campo)
        return None if r is None else str(r)
    f = o._meta.get_field(c.campo)
    v = getattr(o, c.campo)
    if f.choices and v not in (None, ""):
        return getattr(o, f"get_{c.campo}_display")()
    if isinstance(v, datetime):
        return timezone.localtime(v).replace(tzinfo=None)
    return v


def linhas(escolhidas, qs, limite):
    ids_lista = set()
    objs = list(qs[:limite])
    for c in escolhidas:
        if c.cp is not None and c.cp.tipo in ("lista", "lista_multipla"):
            for o in objs:
                v = (o.campos_personalizados or {}).get(c.chave)
                ids_lista.update(x for x in (v if isinstance(v, list) else [v]) if isinstance(x, int))
    nomes = dict(ValorLista.objects.filter(pk__in=ids_lista).values_list("pk", "nome"))
    refs = None
    if any(c.cp is not None and c.cp.tipo == "calculado" for c in escolhidas):
        from apps.configuracao.calculos import referencias

        refs = referencias(next(c.cp.ecra for c in escolhidas if c.cp is not None))
    return [[_valor(o, c, nomes, refs) for c in escolhidas] for o in objs]


def totais(escolhidas, dados) -> list:
    """Soma das colunas de valores e números (as vazias não contam); as outras ficam vazias."""
    saida = []
    for i, c in enumerate(escolhidas):
        if c.tipo in ("moeda", "numero"):
            vals = [r[i] for r in dados if isinstance(r[i], int | Decimal) and not isinstance(r[i], bool)]
            saida.append(sum(vals, Decimal(0)) if vals else None)
        else:
            saida.append(None)
    return saida
