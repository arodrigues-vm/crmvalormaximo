"""API da proteção de dados (F5-05)."""

import json

from django.http import HttpResponse
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.contas.models import Operacao
from apps.contas.permissoes import pode, pode_no_registo
from apps.core.auditoria import registar

from . import servicos
from .models import RegraConservacao


def _entidade(u, pk, op):
    from apps.entidades.models import Entidade

    e = Entidade.objects.ativos().filter(pk=pk).first()
    if e is None or not pode_no_registo(u, "entidades", Operacao.CONSULTAR, e, campo_partilhas="partilhada_com"):
        raise NotFound("Entidade inexistente ou sem acesso.")
    if not pode_no_registo(u, "entidades", op, e, campo_partilhas="partilhada_com"):
        raise PermissionDenied("Sem permissão para esta operação.")
    return e


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def exportar(request, pk):
    """Direito de acesso e portabilidade: ficheiro com os dados pessoais da entidade."""
    e = _entidade(request.user, pk, Operacao.EXPORTAR)
    dados = servicos.exportar(e, request)
    registar("entidade.dados_exportados", modulo="entidades", objeto=e, request=request, descricao=e.referencia)
    r = HttpResponse(json.dumps(dados, ensure_ascii=False, indent=2, default=str),
                     content_type="application/json; charset=utf-8")  # fmt: skip
    r["Content-Disposition"] = f'attachment; filename="dados-pessoais-{e.referencia}.json"'
    return r


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def anonimizacao(request, pk):
    """GET: se se pode anonimizar e o que impede. POST {confirmacao: "ENT-…"}: anonimiza (só o Administrador)."""
    from apps.configuracao.models import parametro

    e = _entidade(request.user, pk, Operacao.ELIMINAR)
    if not pode(request.user, "configuracoes", Operacao.EDITAR):
        raise PermissionDenied("Só o Administrador anonimiza entidades.")
    if request.method == "GET":
        return Response({"ativa": bool(parametro("rgpd_anonimizacao_ativa")), **servicos.dependencias(e)})
    e = servicos.anonimizar(e, request.user, request.data.get("confirmacao", ""), request=request)
    return Response({"referencia": e.referencia, "nome_completo": e.nome_completo})


class RegraSerializer(serializers.ModelSerializer):
    validada_por_nome = serializers.CharField(source="validada_por.nome", read_only=True, default=None)

    class Meta:
        model = RegraConservacao
        fields = ["id", "chave", "nome", "descricao", "prazo_meses", "base_legal", "fonte_validacao", "ativa",
                  "validada_por_nome", "validada_em"]  # fmt: skip
        read_only_fields = ["chave", "nome", "descricao", "validada_por_nome", "validada_em"]

    def validate_prazo_meses(self, v):
        if v is not None and not 1 <= v <= 1200:
            raise serializers.ValidationError("Indique entre 1 e 1200 meses.")
        return v

    def validate(self, d):
        r = self.instance
        ativa = d.get("ativa", r.ativa)
        if ativa:
            falta = [n for k, n in (("prazo_meses", "o prazo"), ("base_legal", "a base legal"),
                                    ("fonte_validacao", "quem validou")) if not d.get(k, getattr(r, k))]  # fmt: skip
            if falta:
                raise serializers.ValidationError({"ativa": f"Para ativar, indique {', '.join(falta)}."})
        return d


class RegraViewSet(viewsets.ModelViewSet):
    serializer_class = RegraSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None
    http_method_names = ["get", "patch"]

    def get_queryset(self):
        if not pode(self.request.user, "configuracoes", Operacao.CONSULTAR):
            raise PermissionDenied()
        return RegraConservacao.objects.select_related("validada_por")

    def perform_update(self, s):
        if not pode(self.request.user, "configuracoes", Operacao.EDITAR):
            raise PermissionDenied()
        antes = {k: getattr(s.instance, k) for k in ("prazo_meses", "base_legal", "fonte_validacao", "ativa")}
        extra = {}
        if s.validated_data.get("ativa") and not antes["ativa"]:
            extra = {"validada_por": self.request.user, "validada_em": timezone.now()}
        if s.validated_data.get("ativa") is False:
            extra = {"validada_por": None, "validada_em": None}
        r = s.save(**extra)
        registar("rgpd.regra_alterada", modulo="configuracoes", objeto=r, request=self.request,
                 dados={"antes": {k: str(v) for k, v in antes.items()},
                        "depois": {k: str(getattr(r, k)) for k in antes}})  # fmt: skip


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def relatorio(request):
    if not pode(request.user, "configuracoes", Operacao.CONSULTAR):
        raise PermissionDenied()
    return Response(servicos.relatorio())
