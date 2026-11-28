"""Dashboard configurável e Estatísticas (F4-06, Cap. 21, D-56)."""

from datetime import date

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.contas.models import Operacao
from apps.contas.permissoes import pode

from .metricas import evolucao, filtro_pessoas, metricas
from .models import PainelUtilizador
from .servicos import (
    CONTADORES,
    CONTADORES_OMISSAO,
    WIDGETS,
    contadores_disponiveis,
    contagens,
    widget_disponivel,
)

MAX_TITULO = 60


def _exigir(u, modulo):
    if not pode(u, modulo, Operacao.CONSULTAR):
        raise PermissionDenied("Sem acesso a este painel.")


def disposicao(u) -> dict:
    """Preferência guardada, combinada com o catálogo: só quadros disponíveis; os novos entram no fim, ligados."""
    pref = PainelUtilizador.objects.filter(utilizador=u).first()
    guardados = pref.widgets if pref else []
    vistos, widgets = set(), []
    for w in guardados:
        k = w.get("chave")
        if k in WIDGETS and k not in vistos and widget_disponivel(u, k):
            vistos.add(k)
            widgets.append({"chave": k, "ativo": bool(w.get("ativo", True)), "titulo": w.get("titulo") or ""})
    for k in WIDGETS:
        if k not in vistos and widget_disponivel(u, k):
            widgets.append({"chave": k, "ativo": True, "titulo": ""})
    disponiveis = {c["chave"] for c in contadores_disponiveis(u)}
    escolhidos = pref.contadores if pref else CONTADORES_OMISSAO
    return {
        "personalizado": pref is not None,
        "widgets": [{**w, "nome": WIDGETS[w["chave"]][0], "descricao": WIDGETS[w["chave"]][1]} for w in widgets],
        "contadores": [k for k in escolhidos if k in disponiveis],
        "contadores_disponiveis": contadores_disponiveis(u),
    }


class WidgetPref(serializers.Serializer):
    chave = serializers.ChoiceField(choices=list(WIDGETS))
    ativo = serializers.BooleanField()
    titulo = serializers.CharField(max_length=MAX_TITULO, allow_blank=True, required=False, default="")


class DisposicaoSerializer(serializers.Serializer):
    widgets = WidgetPref(many=True)
    contadores = serializers.ListField(child=serializers.ChoiceField(choices=list(CONTADORES)), max_length=30)

    def validate_widgets(self, v):
        chaves = [w["chave"] for w in v]
        if len(chaves) != len(set(chaves)):
            raise ValidationError("Há quadros repetidos.")
        return v

    def validate_contadores(self, v):
        if len(v) != len(set(v)):
            raise ValidationError("Há contadores repetidos.")
        return v


@api_view(["GET", "PUT"])
@permission_classes([IsAuthenticated])
def painel(request):
    """GET: a disposição do Dashboard do utilizador. PUT: guarda a sua escolha (só a dele)."""
    u = request.user
    _exigir(u, "dashboard")
    if request.method == "PUT":
        s = DisposicaoSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        with transaction.atomic():
            pref, _ = PainelUtilizador.objects.select_for_update().get_or_create(utilizador=u)
            pref.widgets = [
                {"chave": w["chave"], "ativo": w["ativo"], "titulo": w.get("titulo", "").strip()}
                for w in s.validated_data["widgets"]
            ]
            pref.contadores = s.validated_data["contadores"]
            pref.save()
    return Response(disposicao(u))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def repor(request):
    """Volta à disposição inicial (a preferência anterior fica no histórico)."""
    _exigir(request.user, "dashboard")
    pref = PainelUtilizador.objects.filter(utilizador=request.user).first()
    if pref:
        pref.delete()
    return Response(disposicao(request.user))


def _data(v, campo) -> date | None:
    if not v:
        return None
    try:
        return date.fromisoformat(v)
    except ValueError:
        raise ValidationError({campo: "Data inválida."}) from None


def _periodo(p, hoje) -> tuple[date, date]:
    inicio = _data(p.get("inicio"), "inicio") or hoje.replace(month=1, day=1)
    fim = _data(p.get("fim"), "fim") or hoje
    if fim < inicio:
        raise ValidationError({"fim": "O fim do período não pode ser antes do início."})
    return inicio, fim


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def widget(request, chave):
    u = request.user
    if not widget_disponivel(u, chave):
        raise PermissionDenied("Sem acesso a este quadro.")
    hoje = timezone.localdate()
    extra = {}
    if chave == "resumo_financeiro":
        extra["inicio"], extra["fim"] = _periodo(request.query_params, hoje)
    if chave == "contadores":
        extra["escolhidos"] = disposicao(u)["contadores"]
    return Response(WIDGETS[chave][3](u, hoje, **extra))


def _filtro_id(p, campo, opcoes) -> int | None:
    v = p.get(campo)
    if not v:
        return None
    try:
        v = int(v)
    except ValueError:
        raise ValidationError({campo: "Valor inválido."}) from None
    if v not in {x["id"] for x in opcoes}:
        raise ValidationError({campo: "Fora do que pode consultar."})
    return v


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def estatisticas(request):
    """Métricas do período (com filtros), evolução mês a mês e contagens por estado (situação atual)."""
    u = request.user
    _exigir(u, "estatisticas")
    p = request.query_params
    hoje = timezone.localdate()
    inicio, fim = _periodo(p, hoje)
    opcoes = filtro_pessoas(u, "estatisticas")
    equipa = _filtro_id(p, "equipa", opcoes["equipas"])
    responsavel = _filtro_id(p, "responsavel", opcoes["pessoas"])
    return Response(
        {
            "metricas": metricas(u, "estatisticas", inicio, fim, equipa, responsavel, hoje=hoje),
            "evolucao": evolucao(u, "estatisticas", inicio, fim, equipa, responsavel),
            "contagens": contagens(u, "estatisticas", equipa, responsavel),
            "filtros": opcoes,
        }
    )
