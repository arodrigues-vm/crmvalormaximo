"""Documentos (D-26, D-63): lista central das ligações externas (OneDrive…) de todas as fichas.

O CRM não guarda ficheiros; cada ligação pertence a uma ficha (entidade, imóvel, transação…). Aqui reúnem-se todas,
com pesquisa e filtros. Cada pessoa só vê as ligações das fichas que pode consultar, e só corrige ou remove as das
fichas que pode editar — as mesmas regras da própria ficha. Tudo auditado.
"""

import datetime

from django.contrib.contenttypes.models import ContentType
from django.db.models import Q
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.exceptions import PermissionDenied
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from apps.configuracao.campos import opcoes_lista
from apps.configuracao.personalizados import ECRAS, _partilhas, modelo_do_ecra, titulo_registo
from apps.contas.models import Ambito, Operacao
from apps.contas.permissoes import ambito_efetivo, filtrar, pode_no_registo
from apps.core.auditoria import registar
from apps.core.models import LigacaoExterna
from apps.core.vistas import LigacaoSerializer

MODULO = "documentos"


class _Paginas(PageNumberPagination):
    page_size = 25
    page_size_query_param = "tamanho"
    max_page_size = 200


def _exigir(utilizador):
    if ambito_efetivo(utilizador, MODULO, Operacao.CONSULTAR) == Ambito.NENHUM:
        raise PermissionDenied("Não tem permissão para consultar os documentos.")


def _ecras_visiveis(utilizador):
    """Ecrãs cujo módulo o utilizador pode consultar, com o tipo de conteúdo de cada um."""
    resultado = {}
    for ecra, (_modelo, modulo, _nome, _campos) in ECRAS.items():
        if ambito_efetivo(utilizador, modulo, Operacao.CONSULTAR) != Ambito.NENHUM:
            resultado[ecra] = ContentType.objects.get_for_model(modelo_do_ecra(ecra))
    return resultado


def _visiveis(utilizador, ecras):
    cond = Q(pk__in=[])
    for ecra, ct in ecras.items():
        modelo = modelo_do_ecra(ecra)
        fichas = filtrar(
            utilizador,
            ECRAS[ecra][1],
            Operacao.CONSULTAR,
            modelo.objects.filter(eliminado_em__isnull=True),
            campo_partilhas=_partilhas(modelo),
        ).values("pk")
        cond |= Q(tipo_conteudo=ct, objeto_id__in=fichas)
    return LigacaoExterna.objects.filter(cond)


def _data(texto):
    try:
        return datetime.date.fromisoformat(texto)
    except (TypeError, ValueError):
        return None


def _representar(itens, ecras, utilizador):
    por_ct = {ct.pk: ecra for ecra, ct in ecras.items()}
    ids = {}
    for x in itens:
        ids.setdefault(x.tipo_conteudo_id, set()).add(x.objeto_id)
    fichas = {}
    for ct_id, conjunto in ids.items():
        ecra = por_ct[ct_id]
        modelo = modelo_do_ecra(ecra)
        for pk, obj in modelo.objects.in_bulk(list(conjunto)).items():
            editavel = pode_no_registo(
                utilizador, ECRAS[ecra][1], Operacao.EDITAR, obj, campo_partilhas=_partilhas(modelo)
            )
            fichas[(ct_id, pk)] = (titulo_registo(obj), editavel)
    resultado = []
    for x in itens:
        ecra = por_ct[x.tipo_conteudo_id]
        titulo, editavel = fichas.get((x.tipo_conteudo_id, x.objeto_id), ("", False))
        resultado.append(
            {
                "id": x.pk,
                "titulo": x.titulo,
                "url": x.url,
                "tipo": x.tipo_id,
                "tipo_nome": x.tipo.nome,
                "tipo_documento": x.tipo_documento_id,
                "tipo_documento_nome": x.tipo_documento.nome if x.tipo_documento_id else None,
                "ecra": ecra,
                "ecra_nome": ECRAS[ecra][2],
                "registo_id": x.objeto_id,
                "registo_titulo": titulo,
                "criado_em": x.criado_em,
                "criado_por_nome": x.criado_por.nome if x.criado_por else None,
                "pode_editar": editavel,
            }
        )
    return resultado


@extend_schema(
    parameters=[
        OpenApiParameter(n, str) for n in ("pesquisa", "tipo", "tipo_documento", "ecra", "desde", "ate", "pagina")
    ]
)
@api_view(["GET"])
def documentos(request):
    """Lista de todas as ligações externas das fichas que o utilizador pode consultar."""
    _exigir(request.user)
    ecras = _ecras_visiveis(request.user)
    p = request.query_params
    if p.get("ecra"):
        ecras = {k: v for k, v in ecras.items() if k == p["ecra"]}
    qs = _visiveis(request.user, ecras).select_related("tipo", "tipo_documento", "criado_por")
    termo = (p.get("pesquisa") or "").strip()
    for palavra in termo.split()[:5]:
        qs = qs.filter(Q(titulo__unaccent__icontains=palavra) | Q(url__icontains=palavra))
    if p.get("tipo"):
        qs = qs.filter(tipo_id=p["tipo"])
    if p.get("tipo_documento"):
        qs = qs.filter(tipo_documento_id=p["tipo_documento"])
    if desde := _data(p.get("desde")):
        qs = qs.filter(criado_em__date__gte=desde)
    if ate := _data(p.get("ate")):
        qs = qs.filter(criado_em__date__lte=ate)
    paginas = _Paginas()
    pagina = paginas.paginate_queryset(qs.order_by("-criado_em", "-id"), request)
    return paginas.get_paginated_response(_representar(pagina, ecras, request.user))


@api_view(["GET"])
def documentos_opcoes(request):
    _exigir(request.user)
    ecras = _ecras_visiveis(request.user)
    return Response(
        {
            "tipos": opcoes_lista("tipos_ligacao"),
            "tipos_documento": opcoes_lista("tipos_documento_transacao"),
            "ecras": [{"id": e, "nome": ECRAS[e][2]} for e in ecras],
        }
    )


@extend_schema(request=LigacaoSerializer)
@api_view(["PATCH", "DELETE"])
def documento(request, pk):
    """Corrigir (PATCH) ou remover (DELETE) uma ligação, com a permissão de editar a ficha a que pertence."""
    _exigir(request.user)
    ecras = _ecras_visiveis(request.user)
    lig = _visiveis(request.user, ecras).select_related("tipo").filter(pk=pk).first()
    if lig is None:
        return Response(status=status.HTTP_404_NOT_FOUND)
    ecra = {ct.pk: e for e, ct in ecras.items()}[lig.tipo_conteudo_id]
    modelo = modelo_do_ecra(ecra)
    obj = modelo.objects.get(pk=lig.objeto_id)
    modulo = ECRAS[ecra][1]
    if not pode_no_registo(request.user, modulo, Operacao.EDITAR, obj, campo_partilhas=_partilhas(modelo)):
        raise PermissionDenied("Não tem permissão para alterar a ficha a que este documento pertence.")
    nome = modelo._meta.model_name
    if request.method == "PATCH":
        s = LigacaoSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        antes = {"tipo": lig.tipo.nome, "titulo": lig.titulo, "url": lig.url}
        for k, v in s.validated_data.items():
            setattr(lig, k, v)
        lig.save()
        lig.refresh_from_db()
        depois = {"tipo": lig.tipo.nome, "titulo": lig.titulo, "url": lig.url}
        registar(f"{nome}.ligacao_alterada", modulo=modulo, objeto=obj, request=request,
                 dados={"ligacao": lig.pk, "antes": antes, "depois": depois, "via": "documentos"})  # fmt: skip
        lig = LigacaoExterna.objects.select_related("tipo", "tipo_documento", "criado_por").get(pk=lig.pk)
        return Response(_representar([lig], ecras, request.user)[0])
    dados = {"ligacao": lig.pk, "titulo": lig.titulo, "url": lig.url, "via": "documentos"}
    lig.delete()
    registar(f"{nome}.ligacao_removida", modulo=modulo, objeto=obj, request=request, dados=dados)
    return Response(status=status.HTTP_204_NO_CONTENT)
