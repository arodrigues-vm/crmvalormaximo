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
from apps.contas.permissoes import pode, pode_no_registo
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


# Fase B: Contactar -------------------------------------------------------------------------------------------------

from .contactos import registar_contacto, sugeridos, ultimo_registo, valores  # noqa: E402
from .models import RegistoContacto, SugestaoGuiao  # noqa: E402
from .reativa import historia_comprador, procura_visivel, proprietarios_para_procura  # noqa: E402
from .serializers import RegistarContactoSerializer, RegistoContactoSerializer, SugestaoGuiaoSerializer  # noqa: E402


def _alvo(request):
    """(entidade, oportunidade) visíveis para quem pede, a partir de ?oportunidade= ou ?entidade=."""
    from apps.contas.permissoes import filtrar
    from apps.entidades.models import Entidade
    from apps.oportunidades.models import Oportunidade

    u, p = request.user, request.query_params
    if p.get("oportunidade"):
        qs = filtrar(u, "oportunidades", Operacao.CONSULTAR, Oportunidade.objects.ativos(),
                     campo_partilhas="partilhada_com")  # fmt: skip
        op = qs.select_related("entidade__forma_tratamento", "imovel__tipologia", "imovel__zona_comercial",
                               "tipologia", "estado").filter(pk=p["oportunidade"]).first()  # fmt: skip
        if op is None or op.entidade_id is None:
            return None, None
        return op.entidade, op
    qs = filtrar(u, "entidades", Operacao.CONSULTAR, Entidade.objects.ativos(), campo_partilhas="partilhada_com")
    return qs.filter(pk=p.get("entidade") or 0).first(), None


@extend_schema(summary="Dados para preencher os guiões e guiões sugeridos")
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def contactar(request):
    from apps.configuracao.models import parametro

    if not pode(request.user, MODULO, Operacao.CONSULTAR):
        raise PermissionDenied()
    e, op = _alvo(request)
    if e is None:
        return Response({"detail": "Registo inexistente ou sem acesso."}, status=status.HTTP_404_NOT_FOUND)
    ultimo = ultimo_registo(e, op)
    v = valores(request.user, e, op)
    if ultimo and ultimo.proximo_contacto:
        v["dia"] = f"{ultimo.proximo_contacto:%d/%m}"
    procura = procura_visivel(request.user, request.query_params.get("procura")) if request.query_params.get(
        "procura") else None  # fmt: skip
    if procura:
        v.update(historia_comprador(procura))  # história do comprador, sem o identificar (Fase D)
    return Response({
        "entidade": {"id": e.pk, "nome": e.nome_completo, "email": e.email, "oposicao_marketing": e.oposicao_marketing,
                     # D-79: escolher a forma de tratamento no próprio Contactar (grava na ficha, se puder editar).
                     "singular": e.tipo_pessoa == e.TipoPessoa.SINGULAR, "forma_tratamento": e.forma_tratamento_id,
                     "pode_editar": pode_no_registo(request.user, "entidades", Operacao.EDITAR, e,
                                                    campo_partilhas="partilhada_com"),
                     "telefones": [{"id": t.pk, "numero_e164": t.numero_e164, "tipo": t.get_tipo_display()}
                                   for t in e.telefones.order_by("-principal", "ordem")]},
        "oportunidade": {"id": op.pk, "referencia": op.referencia, "estado": op.estado_id,
                         "estado_nome": op.estado.nome if op.estado_id else None} if op else None,
        "valores": v,
        "procura": {"id": procura.pk, "referencia": procura.referencia} if procura else None,
        "ultimo": RegistoContactoSerializer(ultimo).data if ultimo else None,
        "sugeridos": sugeridos(op, ultimo, com_comprador=bool(procura)),
        "dias_recontacto": int(parametro("angariacao_dias_recontacto")),
        "resultados": opcoes_lista("resultados_contacto"),
        "canais": opcoes_lista("tipos_interacao"),
        "formas_tratamento": opcoes_lista("formas_tratamento"),
    })  # fmt: skip


class RegistoContactoViewSet(viewsets.ModelViewSet):
    """Contactos de angariação: só os de oportunidades/entidades que a pessoa pode ver. Corrigir (resultado,
    objeções, causa, nota) guarda o anterior no histórico (D-42). Anula-se pela Interação do diário."""

    serializer_class = RegistoContactoSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None
    http_method_names = ["get", "post", "patch"]

    def get_queryset(self):
        from apps.contas.permissoes import filtrar
        from apps.entidades.models import Entidade
        from apps.oportunidades.models import Oportunidade

        u = self.request.user
        if not pode(u, MODULO, Operacao.CONSULTAR):
            raise PermissionDenied()
        ops = filtrar(u, "oportunidades", Operacao.CONSULTAR, Oportunidade.objects.ativos(),
                      campo_partilhas="partilhada_com")  # fmt: skip
        ents = filtrar(u, "entidades", Operacao.CONSULTAR, Entidade.objects.ativos(), campo_partilhas="partilhada_com")
        qs = RegistoContacto.objects.ativos().filter(
            Q(oportunidade__in=ops.values("pk")) | Q(oportunidade__isnull=True, entidade__in=ents.values("pk"))
        ).select_related("resultado", "guiao", "interacao", "responsavel").prefetch_related("objecoes")  # fmt: skip
        p = self.request.query_params
        if p.get("oportunidade"):
            qs = qs.filter(oportunidade_id=p["oportunidade"])
        if p.get("entidade"):
            qs = qs.filter(entidade_id=p["entidade"])
        return qs.order_by("-interacao__momento", "-id")

    def create(self, request, *args, **kwargs):
        s = RegistarContactoSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        r, sugestao = registar_contacto(request.user, s.validated_data, request=request)
        dados = RegistoContactoSerializer(self.get_queryset().get(pk=r.pk)).data
        return Response({**dados, "sugestao_estado": sugestao}, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        from .contactos import _pode_registar

        with transaction.atomic():
            r = RegistoContacto.objects.select_for_update().get(pk=self.get_object().pk)
            if not _pode_registar(request.user, r.entidade, r.oportunidade):
                raise PermissionDenied("Não tem permissão para corrigir este contacto.")
            if int(request.data.get("versao", -1)) != r.versao:
                return Response({"detail": "Este contacto foi alterado entretanto. Recarregue.",
                                 "codigo": "conflito_versao"}, status=status.HTTP_409_CONFLICT)  # fmt: skip
            antes = RegistoContactoSerializer(r).data
            s = RegistoContactoSerializer(r, data=request.data, partial=True)
            s.is_valid(raise_exception=True)
            r = s.save(atualizado_por=request.user)
            depois = RegistoContactoSerializer(r).data
            registar("angariacao.contacto_corrigido", modulo=MODULO, objeto=r, request=request,
                     dados={k: [antes[k], depois[k]] for k in ("resultado", "objecoes", "causa", "nota")
                            if antes[k] != depois[k]})  # fmt: skip
        return Response(depois)


class SugestaoGuiaoViewSet(viewsets.ModelViewSet):
    """Tabela das sugestões de guião (D-60 d): consultam todos os do módulo; alteram os que podem editar."""

    serializer_class = SugestaoGuiaoSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None
    http_method_names = ["get", "post", "patch"]

    def get_queryset(self):
        if not pode(self.request.user, MODULO, Operacao.CONSULTAR):
            raise PermissionDenied()
        return SugestaoGuiao.objects.select_related("estado", "ultimo_resultado", "guiao")

    def _exigir(self):
        if not pode(self.request.user, MODULO, Operacao.EDITAR):
            raise PermissionDenied("Não tem permissão para alterar as sugestões.")

    def perform_create(self, s):
        self._exigir()
        x = s.save()
        registar("angariacao.sugestao_criada", modulo=MODULO, objeto=x, request=self.request, dados=s.data)

    def perform_update(self, s):
        self._exigir()
        antes = SugestaoGuiaoSerializer(s.instance).data
        x = s.save()
        registar("angariacao.sugestao_alterada", modulo=MODULO, objeto=x, request=self.request,
                 dados={"antes": antes, "depois": SugestaoGuiaoSerializer(x).data})  # fmt: skip


# Fase D: angariação reativa e ferramentas de preço -------------------------------------------------------------------


@extend_schema(summary="Proprietários que recusaram com imóvel compatível com a procura")
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def reativa(request):
    if not pode(request.user, MODULO, Operacao.CONSULTAR):
        raise PermissionDenied()
    p = procura_visivel(request.user, request.query_params.get("procura"))
    if p is None:
        return Response({"detail": "Procura inexistente ou sem acesso."}, status=status.HTTP_404_NOT_FOUND)
    return Response({
        "procura": {"id": p.pk, "referencia": p.referencia, "historia": historia_comprador(p)},
        "resultados": proprietarios_para_procura(p, request.user),
    })  # fmt: skip


@extend_schema(summary="Ferramentas de preço do CMI (só indicações)")
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def preco(request, pk):
    from apps.angariacoes.models import Angariacao
    from apps.configuracao.models import parametro
    from apps.contas.permissoes import pode_no_registo

    from .preco import alvo_ajuste, taxa_de, tempo_ate_pedido

    if not pode(request.user, MODULO, Operacao.CONSULTAR):
        raise PermissionDenied()
    cmi = Angariacao.objects.ativos().select_related("imovel").filter(pk=pk).first()
    if cmi is None or not pode_no_registo(request.user, "angariacoes", Operacao.CONSULTAR, cmi,
                                          campo_partilhas="partilhada_com"):  # fmt: skip
        return Response({"detail": "CMI inexistente ou sem acesso."}, status=status.HTTP_404_NOT_FOUND)
    q = request.query_params
    taxa_param = taxa_de(parametro("preco_valorizacao_anual"))
    taxa = taxa_de(q.get("taxa")) if q.get("taxa") not in (None, "") else taxa_param
    mercado = taxa_de(q.get("mercado")) if q.get("mercado") not in (None, "") else cmi.valor_acm
    pedido = taxa_de(q.get("pedido")) if q.get("pedido") not in (None, "") else cmi.imovel.preco
    return Response({
        "alvo": alvo_ajuste(cmi),
        "tempo": {
            **tempo_ate_pedido(mercado, pedido, taxa),
            "mercado": None if mercado is None else str(mercado),
            "pedido": None if pedido is None else str(pedido),
            "taxa": None if taxa is None else str(taxa),
            "taxa_parametro": None if taxa_param is None else str(taxa_param),
            "fonte": parametro("preco_valorizacao_fonte") or "",
        },
    })  # fmt: skip


@extend_schema(summary="Estatísticas da angariação (período, consultor, origem, zona)")
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def estatisticas_angariacao(request):
    from django.utils import timezone

    from apps.configuracao.campos import opcoes_lista
    from apps.painel.metricas import filtro_pessoas
    from apps.painel.views import _filtro_id, _periodo

    from .estatisticas import estatisticas

    if not pode(request.user, MODULO, Operacao.CONSULTAR):
        raise PermissionDenied()
    p = request.query_params
    inicio, fim = _periodo(p, timezone.localdate())
    pessoas = filtro_pessoas(request.user, "oportunidades")
    opcoes = {**pessoas, "origens": opcoes_lista("origens_contacto"), "zonas": opcoes_lista("zonas_comerciais")}
    f = {
        "equipa": _filtro_id(p, "equipa", opcoes["equipas"]),
        "responsavel": _filtro_id(p, "responsavel", opcoes["pessoas"]),
        "origem": _filtro_id(p, "origem", opcoes["origens"]),
        "zona": _filtro_id(p, "zona", opcoes["zonas"]),
    }
    return Response({**estatisticas(request.user, inicio, fim, f), "filtros": opcoes})
