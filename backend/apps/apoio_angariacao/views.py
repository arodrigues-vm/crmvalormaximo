from django.db import transaction
from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.configuracao.campos import opcoes_lista
from apps.contas.models import Operacao
from apps.contas.permissoes import pode
from apps.core.auditoria import registar
from apps.core.vistas import PersonalizadosMixin

from .importacao import campos_variaveis, repor_original
from .models import FaseChecklist, Guiao, Objecao, PerguntaTreino, Principio, SimulacaoTreino
from .serializers import (
    FaseChecklistSerializer,
    GuiaoSerializer,
    ObjecaoSerializer,
    PerguntaTreinoSerializer,
    PrincipioSerializer,
    SimulacaoTreinoSerializer,
)

MODULO = "apoio-angariacao"
IGNORAR_HISTORICO = {"versao", "atualizado_em", "atualizado_por", "original", "history_id", "history_date",
                     "history_change_reason", "history_type", "history_user", "id", "referencia", "criado_em",
                     "criado_por", "chave"}  # fmt: skip


class ConteudoViewSet(PersonalizadosMixin, viewsets.ModelViewSet):
    """Biblioteca do Apoio à Angariação. Consultar/criar/editar pelas permissões do módulo (configuráveis pelo
    Administrador, D-60 c). Não se apaga: desativa-se. Cada alteração guarda a versão anterior (D-60 k)."""

    modulo = MODULO
    modelo = None
    ecra: str | None = None
    permission_classes = [IsAuthenticated]
    pagination_class = None
    http_method_names = ["get", "post", "patch"]
    filtro_lista: str | None = None  # campo de lista para ?lista=<id>
    pesquisa: tuple = ()

    def _exigir(self, op):
        if not pode(self.request.user, MODULO, op):
            raise PermissionDenied("Não tem permissão para esta ação no Apoio à Angariação.")

    def get_queryset(self):
        self._exigir(Operacao.CONSULTAR)
        qs = self.modelo.objects.ativos()
        p = self.request.query_params
        if self.action == "list":
            if p.get("inativos") != "1" or not pode(self.request.user, MODULO, Operacao.EDITAR):
                qs = qs.filter(ativo=True)
            if self.filtro_lista and p.get("lista"):
                qs = qs.filter(**{f"{self.filtro_lista}_id": p["lista"]})
            termo = (p.get("pesquisa") or "").strip()
            if termo and self.pesquisa:
                cond = Q()
                for c in self.pesquisa:
                    cond |= Q(**{f"{c}__unaccent__icontains": termo})
                qs = qs.filter(cond)
        return qs.order_by("ordem", "id")

    def get_serializer(self, *args, **kwargs):
        if self.ecra:
            return super().get_serializer(*args, **kwargs)
        kwargs.setdefault("context", self.get_serializer_context())
        return self.get_serializer_class()(*args, **kwargs)

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["pode_editar"] = pode(self.request.user, MODULO, Operacao.EDITAR)
        return ctx

    def _cp(self, obj=None, criacao=False):
        return self._personalizados(obj, criacao) if self.ecra else None

    def create(self, request, *args, **kwargs):
        self._exigir(Operacao.CRIAR)
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        extra = {"criado_por": request.user, "atualizado_por": request.user, "responsavel": request.user}
        cp = self._cp(criacao=True)
        if cp is not None:
            extra["campos_personalizados"] = cp
        obj = s.save(**extra)
        registar(f"angariacao.{self.modelo._meta.model_name}.criado", modulo=MODULO, objeto=obj, request=request)
        return Response(self.get_serializer(obj).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        self._exigir(Operacao.EDITAR)
        with transaction.atomic():
            obj = self.modelo.objects.select_for_update().get(pk=self.get_object().pk)
            versao = request.data.get("versao")
            if versao is None:
                raise serializers.ValidationError({"versao": "Campo obrigatório."})
            if int(versao) != obj.versao:
                return Response({"detail": "Este texto foi alterado por outra pessoa entretanto. Recarregue antes de "
                                 "gravar.", "codigo": "conflito_versao"}, status=status.HTTP_409_CONFLICT)  # fmt: skip
            antes = self.get_serializer(obj).data
            s = self.get_serializer(obj, data=request.data, partial=True)
            s.is_valid(raise_exception=True)
            extra = {"atualizado_por": request.user}
            cp = self._cp(obj)
            if cp is not None:
                extra["campos_personalizados"] = cp
            obj = s.save(**extra)
            depois = self.get_serializer(obj).data
            mudou = sorted(k for k in depois if k not in ("versao", "atualizado_em") and antes.get(k) != depois.get(k))
            registar(f"angariacao.{self.modelo._meta.model_name}.alterado", modulo=MODULO, objeto=obj,
                     request=request, dados={"campos": mudou, "versao": obj.versao})  # fmt: skip
        return Response(depois)

    @action(detail=True, methods=["get"])
    def historico(self, request, pk=None):
        obj = self.get_object()
        saida = []
        for h in obj.historico.select_related("history_user").order_by("-history_date")[:100]:
            campos = []
            if h.prev_record:
                campos = [c.field for c in h.diff_against(h.prev_record).changes if c.field not in IGNORAR_HISTORICO]
            saida.append({"id": h.history_id, "versao": h.versao, "momento": h.history_date,
                          "tipo": {"+": "criação", "~": "alteração", "-": "eliminação"}[h.history_type],
                          "utilizador": h.history_user.nome if h.history_user else "Importação",
                          "campos": campos})  # fmt: skip
        return Response(saida)

    @action(detail=True, methods=["get"], url_path=r"historico/(?P<hid>\d+)")
    def versao(self, request, pk=None, hid=None):
        """O texto completo de uma versão anterior (para comparar antes de a repor)."""
        obj = self.get_object()
        h = obj.historico.filter(history_id=hid).first()
        if h is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(self.get_serializer(h.instance).data)

    def _repor(self, request, fazer, acao):
        self._exigir(Operacao.EDITAR)
        with transaction.atomic():
            obj = self.modelo.objects.select_for_update().get(pk=self.get_object().pk)
            detalhe = fazer(obj)
            obj.refresh_from_db()
            registar(f"angariacao.{self.modelo._meta.model_name}.{acao}", modulo=MODULO, objeto=obj,
                     request=request, dados={"versao": obj.versao, **detalhe})  # fmt: skip
        return Response(self.get_serializer(obj).data)

    @action(detail=True, methods=["post"], url_path="repor-original")
    def repor_original(self, request, pk=None):
        def fazer(obj):
            try:
                repor_original(obj, request.user)
            except ValueError as e:
                raise serializers.ValidationError({"detail": str(e)}) from e
            return {}

        return self._repor(request, fazer, "reposto_original")

    @action(detail=True, methods=["post"], url_path=r"repor-versao/(?P<hid>\d+)")
    def repor_versao(self, request, pk=None, hid=None):
        """Volta a uma versão anterior (a atual fica no histórico). Os campos acrescentados e as fontes mantêm-se."""

        def fazer(obj):
            h = obj.historico.filter(history_id=hid).first()
            if h is None:
                raise serializers.ValidationError({"detail": "Versão inexistente."})
            for f in self.modelo._meta.concrete_fields:
                if f.name not in IGNORAR_HISTORICO and f.name not in ("campos_personalizados", "eliminado_em",
                                                                      "eliminado_por", "responsavel"):  # fmt: skip
                    setattr(obj, f.attname, getattr(h, f.attname))
            obj.atualizado_por = request.user
            obj.save()
            return {"versao_reposta": h.versao}

        return self._repor(request, fazer, "reposta_versao")

    def destroy(self, request, *args, **kwargs):
        raise serializers.ValidationError({"detail": "Os textos não se apagam: desative-os."})


class GuiaoViewSet(ConteudoViewSet):
    modelo, ecra, serializer_class = Guiao, "guioes", GuiaoSerializer
    filtro_lista, pesquisa = "categoria", ("titulo", "quando_usar")


class ObjecaoViewSet(ConteudoViewSet):
    modelo, ecra, serializer_class = Objecao, "objecoes", ObjecaoSerializer
    filtro_lista, pesquisa = "momento", ("objecao", "resposta")


class FaseChecklistViewSet(ConteudoViewSet):
    modelo, serializer_class = FaseChecklist, FaseChecklistSerializer


class PerguntaTreinoViewSet(ConteudoViewSet):
    modelo, serializer_class = PerguntaTreino, PerguntaTreinoSerializer


class SimulacaoTreinoViewSet(ConteudoViewSet):
    modelo, serializer_class = SimulacaoTreino, SimulacaoTreinoSerializer


class PrincipioViewSet(ConteudoViewSet):
    modelo, serializer_class = Principio, PrincipioSerializer
    filtro_lista, pesquisa = "grupo", ("titulo", "texto")


@extend_schema(summary="Listas e campos do Apoio à Angariação")
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def opcoes(request):
    if not pode(request.user, MODULO, Operacao.CONSULTAR):
        raise PermissionDenied()
    return Response({
        "categorias": opcoes_lista("categorias_guiao"),
        "origens": opcoes_lista("origens_conteudo_angariacao"),
        "fontes": opcoes_lista("fontes_formacao"),
        "momentos": opcoes_lista("momentos_objecao"),
        "grupos": opcoes_lista("grupos_principio_angariacao"),
        "campos_variaveis": campos_variaveis(),
        "guioes": list(Guiao.objects.ativos().filter(ativo=True).order_by("ordem").values("id", "titulo")),
        "pode_criar": pode(request.user, MODULO, Operacao.CRIAR),
        "pode_editar": pode(request.user, MODULO, Operacao.EDITAR),
    })  # fmt: skip
