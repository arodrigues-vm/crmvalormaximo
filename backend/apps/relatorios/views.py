from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.configuracao.campos import opcoes_lista
from apps.configuracao.personalizados import ECRAS
from apps.contas.models import Operacao, Utilizador
from apps.contas.permissoes import filtrar, pode
from apps.core.auditoria import registar

from . import catalogo
from .models import ModeloRelatorio
from .servicos import ficheiro, validar_formato

MODULO = "relatorios"


def _exigir_relatorios(u):
    if not pode(u, MODULO, Operacao.CONSULTAR):
        raise PermissionDenied("Não tem acesso aos Relatórios.")


@extend_schema(summary="Módulos, colunas e filtros disponíveis para relatórios")
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def catalogo_view(request):
    u = request.user
    _exigir_relatorios(u)
    saida = []
    for ecra in catalogo.RELATORIOS:
        if not catalogo.pode_ecra(u, ecra):
            continue
        cols = catalogo.colunas(ecra)
        saida.append({
            "ecra": ecra,
            "nome": ECRAS[ecra][2],
            "pode_exportar": catalogo.pode_ecra(u, ecra, Operacao.EXPORTAR),
            "colunas": [c.json() for c in cols.values()],
            "omissao": [c for c in catalogo.OMISSAO[ecra] if c in cols],
            "opcoes": {c.chave: opcoes_lista(c.lista) for c in cols.values() if c.lista},
            "tem_responsavel": "responsavel" in cols,
        })  # fmt: skip
    return Response(saida)


class DefinicaoSerializer(serializers.Serializer):
    ecra = serializers.ChoiceField(choices=catalogo.RELATORIOS)
    colunas = serializers.ListField(child=serializers.CharField(), required=False)
    filtros = serializers.DictField(required=False)
    ordem = serializers.ListField(child=serializers.DictField(), required=False)


class ExportarSerializer(DefinicaoSerializer):
    formato = serializers.CharField()
    titulo = serializers.CharField(required=False, allow_blank=True, max_length=120)


def _json(v):
    from datetime import date, datetime, time
    from decimal import Decimal

    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, datetime | date | time):
        return v.isoformat()
    return v


@extend_schema(request=DefinicaoSerializer, summary="Pré-visualizar um relatório (primeiras linhas e totais)")
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def gerar(request):
    _exigir_relatorios(request.user)
    s = DefinicaoSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    ecra = s.validated_data["ecra"]
    if not catalogo.pode_ecra(request.user, ecra):
        raise PermissionDenied("Não tem acesso a este módulo.")
    d, cols, qs = catalogo.consultar(request.user, ecra, s.validated_data, Operacao.CONSULTAR)
    total = qs.count()
    dados = catalogo.linhas(cols, qs, catalogo.MAX_LINHAS)
    return Response({
        "colunas": [c.json() for c in cols],
        "linhas": [[_json(v) for v in r] for r in dados[: catalogo.MAX_PREVIA]],
        "total": total,
        "totais": [_json(v) for v in catalogo.totais(cols, dados)],
        "definicao": d,
    })  # fmt: skip


@extend_schema(request=ExportarSerializer, summary="Exportar um relatório (Excel, CSV ou PDF)")
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def exportar(request):
    _exigir_relatorios(request.user)
    s = ExportarSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    ecra = s.validated_data["ecra"]
    formato = validar_formato(s.validated_data["formato"])
    if not catalogo.pode_ecra(request.user, ecra, Operacao.EXPORTAR):
        raise PermissionDenied("Não tem permissão para exportar este módulo.")
    return ficheiro(request.user, ecra, s.validated_data, formato, s.validated_data.get("titulo"), request)


class ModeloRelatorioSerializer(serializers.ModelSerializer):
    partilhada_com = serializers.PrimaryKeyRelatedField(
        queryset=Utilizador.objects.filter(is_active=True), many=True, required=False
    )
    responsavel_nome = serializers.CharField(source="responsavel.nome", read_only=True)
    meu = serializers.SerializerMethodField()

    class Meta:
        model = ModeloRelatorio
        fields = ["id", "nome", "descricao", "ecra", "colunas", "filtros", "ordem", "todos", "partilhada_com",
                  "responsavel", "responsavel_nome", "meu", "criado_em", "atualizado_em"]  # fmt: skip
        read_only_fields = ["responsavel", "criado_em", "atualizado_em"]

    def get_meu(self, m) -> bool:
        return m.responsavel_id == self.context["request"].user.pk

    def validate_nome(self, v):
        v = v.strip()
        if not v:
            raise serializers.ValidationError("Indique o nome do relatório.")
        return v

    def validate(self, dados):
        ecra = dados.get("ecra", getattr(self.instance, "ecra", None))
        definicao = {k: dados.get(k, getattr(self.instance, k, None)) for k in ("colunas", "filtros", "ordem")}
        dados.update(catalogo.validar(ecra, definicao))
        return dados


class ModeloRelatorioViewSet(viewsets.ModelViewSet):
    """Modelos guardados: os meus e os partilhados comigo (ou com todos). Só o dono (ou o Administrador) altera
    ou apaga. Partilhar um modelo não dá acesso a dados: cada pessoa vê só o que as suas permissões deixam."""

    serializer_class = ModeloRelatorioSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        u = self.request.user
        _exigir_relatorios(u)
        qs = ModeloRelatorio.objects.select_related("responsavel").prefetch_related("partilhada_com")
        meus = filtrar(u, MODULO, Operacao.CONSULTAR, qs, campo_partilhas="partilhada_com")
        return qs.filter(Q(pk__in=meus.values("pk")) | Q(todos=True)).distinct()

    def _exigir_dono(self, m):
        u = self.request.user
        if m.responsavel_id != u.pk and not pode(u, "configuracoes", Operacao.ADMINISTRAR):
            raise PermissionDenied("Só quem criou o relatório o pode alterar.")

    def perform_create(self, s):
        if not pode(self.request.user, MODULO, Operacao.CRIAR):
            raise PermissionDenied()
        m = s.save(responsavel=self.request.user)
        registar("relatorio.modelo_criado", modulo=MODULO, objeto=m, request=self.request, dados={"nome": m.nome})

    def perform_update(self, s):
        self._exigir_dono(s.instance)
        antes = {"nome": s.instance.nome, "colunas": s.instance.colunas, "filtros": s.instance.filtros}
        m = s.save()
        depois = {"nome": m.nome, "colunas": m.colunas, "filtros": m.filtros}
        registar("relatorio.modelo_alterado", modulo=MODULO, objeto=m, request=self.request,
                 dados={"antes": antes, "depois": depois})  # fmt: skip

    def perform_destroy(self, m):
        self._exigir_dono(m)
        registar("relatorio.modelo_apagado", modulo=MODULO, objeto=m, request=self.request, dados={"nome": m.nome})
        m.delete()
