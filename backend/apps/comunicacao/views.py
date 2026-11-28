import hmac

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action, api_view, authentication_classes, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.contas.models import Operacao, Utilizador
from apps.contas.permissoes import pode
from apps.core.auditoria import registar
from apps.core.vistas import RegistoViewSet
from apps.imoveis.views import entidades_visiveis
from apps.marketing_entidades.models import PlanoEntidades

from . import fornecedor as forn
from .models import Destinatario, Envio, LimiteUtilizador, Remetente
from .serializers import (
    DestinatarioSerializer,
    EnviarSerializer,
    EnvioSerializer,
    LimiteSerializer,
    MotivoSerializer,
    RemetenteSerializer,
)
from .servicos import MODULO, Conflito, consumo, enviar, preparar


def _admin(u):
    return pode(u, "configuracoes", Operacao.ADMINISTRAR)


def _conflito(e: Conflito):
    return Response({"detail": e.mensagem, "codigo": e.codigo, **e.dados}, status=status.HTTP_409_CONFLICT)


class RemetenteViewSet(viewsets.ModelViewSet):
    """Remetentes (Configurações → Emails). Só o Administrador cria, altera e desativa; os outros veem apenas os
    que podem usar. Não se apagam: desativam-se (os envios antigos continuam a mostrar quem enviou)."""

    serializer_class = RemetenteSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None
    http_method_names = ["get", "post", "patch"]

    def get_queryset(self):
        qs = Remetente.objects.select_related("utilizador").prefetch_related("autorizados")
        if _admin(self.request.user):
            return qs
        return [r for r in qs.filter(ativo=True) if r.pode_usar(self.request.user)]

    def get_object(self):
        if not _admin(self.request.user):
            raise PermissionDenied()
        return super().get_object()

    def perform_create(self, s):
        if not _admin(self.request.user):
            raise PermissionDenied("Só o Administrador gere os remetentes.")
        r = s.save()
        registar("remetente.criado", modulo="configuracoes", objeto=r, request=self.request, dados=s.data)

    def perform_update(self, s):
        antes = RemetenteSerializer(s.instance).data
        r = s.save()
        registar("remetente.alterado", modulo="configuracoes", objeto=r, request=self.request,
                 dados={"antes": antes, "depois": RemetenteSerializer(r).data})  # fmt: skip

    @action(detail=False, methods=["get"])
    def estado(self, request):
        """Modo de funcionamento e verificação da ligação (sem nunca mostrar a chave)."""
        if not _admin(request.user):
            raise PermissionDenied()
        f = forn.fornecedor()
        dominios, erro = [], ""
        try:
            dominios = f.dominios()
        except forn.ErroFornecedor as e:
            erro = str(e)
        return Response({
            "modo": forn.modo(),
            "chave_configurada": bool(settings.BREVO_API_KEY),
            "avisos_configurados": bool(settings.BREVO_WEBHOOK_TOKEN),
            "creditos": f.creditos(),
            "dominios": dominios,
            "erro": erro,
        })  # fmt: skip

    @action(detail=False, methods=["post"])
    def verificar(self, request):
        """Pergunta ao Brevo quais destes endereços estão confirmados (e ativos) como remetentes."""
        if not _admin(request.user):
            raise PermissionDenied()
        try:
            no_brevo = forn.fornecedor().remetentes()
        except forn.ErroFornecedor as e:
            return Response({"detail": str(e)}, status=status.HTTP_409_CONFLICT)
        agora = timezone.now()
        for r in Remetente.objects.all():
            ok = no_brevo.get(r.email)
            r.verificacao = Remetente.Verificacao.VERIFICADO if ok else Remetente.Verificacao.NAO_VERIFICADO
            r.detalhe_verificacao = ("Ativo no Brevo." if ok else "Registado no Brevo mas inativo."
                                     if r.email in no_brevo else "Não existe nos remetentes do Brevo.")  # fmt: skip
            r.verificado_em = agora
            r.save()
        registar("remetente.verificados", modulo="configuracoes", request=request,
                 dados={"confirmados": sum(1 for v in no_brevo.values() if v)})  # fmt: skip
        return Response(RemetenteSerializer(Remetente.objects.all(), many=True).data)


class LimiteUtilizadorSerializer(serializers.Serializer):
    dia = serializers.IntegerField(min_value=0, allow_null=True)
    mes = serializers.IntegerField(min_value=0, allow_null=True)


@extend_schema(summary="Limites e consumo de emails")
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def limites(request):
    if not pode(request.user, MODULO, Operacao.CONSULTAR) and not _admin(request.user):
        raise PermissionDenied()
    dados = {"meu": consumo(request.user)}
    if _admin(request.user):
        excecoes = {x.utilizador_id: x for x in LimiteUtilizador.objects.all()}
        dados["utilizadores"] = [
            {"id": u.pk, "nome": u.nome, "dia": getattr(excecoes.get(u.pk), "dia", None),
             "mes": getattr(excecoes.get(u.pk), "mes", None), "uso": consumo(u)["utilizador"]}
            for u in Utilizador.objects.filter(is_active=True).order_by("nome")
        ]  # fmt: skip
    return Response(dados)


@extend_schema(request=LimiteUtilizadorSerializer, summary="Exceção ao limite de um utilizador")
@api_view(["PUT"])
@permission_classes([IsAuthenticated])
def limite_utilizador(request, pk):
    if not _admin(request.user):
        raise PermissionDenied("Só o Administrador altera os limites.")
    u = Utilizador.objects.filter(pk=pk, is_active=True).first()
    if u is None:
        return Response(status=status.HTTP_404_NOT_FOUND)
    s = LimiteSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    lim, _ = LimiteUtilizador.objects.get_or_create(utilizador=u)
    antes = {"dia": lim.dia, "mes": lim.mes}
    lim.dia, lim.mes = s.validated_data.get("dia"), s.validated_data.get("mes")
    lim.save()
    registar("limite_email.alterado", modulo="configuracoes", objeto=u, request=request,
             dados={"antes": antes, "depois": {"dia": lim.dia, "mes": lim.mes}})  # fmt: skip
    return Response({"id": u.pk, "dia": lim.dia, "mes": lim.mes})


class EnvioViewSet(RegistoViewSet):
    """Envios de email (preparar → rever destinatários → enviar). Nunca se apagam: cancelam-se."""

    modulo = MODULO
    ecra = "comunicacao"
    modelo = Envio
    nome_registo = "envio_email"
    serializer_class = EnvioSerializer
    http_method_names = ["get", "post", "patch"]
    campos_auditados = ["estado", "assunto", "remetente_id"]
    operacoes_extra = {
        **RegistoViewSet.operacoes_extra,
        "destinatarios": Operacao.CONSULTAR,
        "recalcular": Operacao.EDITAR,
        "enviar": Operacao.EDITAR,
        "repetir": Operacao.EDITAR,
        "pedir_autorizacao": Operacao.EDITAR,
        "cancelar": Operacao.EDITAR,
        "autorizar": Operacao.APROVAR,
        "recusar": Operacao.APROVAR,
        "opcoes": Operacao.CONSULTAR,
    }

    def base_queryset(self):
        return Envio.objects.select_related(
            "remetente", "entidade", "plano", "responsavel", "pedido_por", "autorizado_por"
        ).prefetch_related("destinatarios")

    def filtros(self, qs):
        p = self.request.query_params
        if p.get("entidade"):
            qs = qs.filter(destinatarios__entidade_id=p["entidade"]).distinct()
        if p.get("estado") in Envio.Estado.values:
            qs = qs.filter(estado=p["estado"])
        if p.get("tipo") in Envio.Tipo.values:
            qs = qs.filter(tipo=p["tipo"])
        termo = (p.get("pesquisa") or "").strip()
        if termo:
            qs = qs.filter(assunto__unaccent__icontains=termo)
        return qs.order_by("-criado_em", "-id")

    @extend_schema(parameters=[OpenApiParameter(n, str) for n in ("entidade", "estado", "tipo", "pesquisa")])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def _validar_remetente(self, remetente, dono):
        if not remetente.pode_usar(dono):
            raise serializers.ValidationError({"remetente": "Não está autorizado a usar este remetente."})

    def create(self, request, *args, **kwargs):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        self._validar_remetente(d["remetente"], request.user)
        if d.get("entidade") and d["entidade"].pk not in entidades_visiveis(request.user):
            raise serializers.ValidationError({"entidade": "Entidade inexistente ou sem acesso."})
        if d.get("plano") and not pode(request.user, "marketing-entidades", Operacao.CONSULTAR):
            raise PermissionDenied("Não tem acesso ao Marketing de Entidades.")
        personalizados = self._personalizados(criacao=True)
        with transaction.atomic():
            envio = s.save(
                responsavel=request.user, criado_por=request.user, atualizado_por=request.user,
                campos_personalizados=personalizados, fundamento=d["plano"].fundamento if d.get("plano") else "",
            )  # fmt: skip
            preparar(envio, request.user)
            registar("envio_email.criado", modulo=MODULO, objeto=envio, request=request,
                     dados={"tipo": envio.tipo, "destinatarios": envio.destinatarios.count()})  # fmt: skip
        return Response(self.get_serializer(self.recarregar(envio)).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        if "remetente" in request.data:
            r = Remetente.objects.filter(pk=request.data["remetente"]).first()
            if r:
                self._validar_remetente(r, self.get_object().responsavel)
        return super().update(request, *args, **kwargs)

    def _responder(self, envio):
        return Response(self.get_serializer(self.recarregar(envio)).data)

    @action(detail=False, methods=["get"])
    def opcoes(self, request):
        u = request.user
        remetentes = [r for r in Remetente.objects.filter(ativo=True) if r.pode_usar(u)]
        planos = PlanoEntidades.objects.filter(ativo=True) if pode(u, "marketing-entidades", Operacao.CONSULTAR) else []
        return Response({
            "remetentes": [{"id": r.pk, "nome": str(r), "tipo": r.tipo, "verificacao": r.verificacao}
                           for r in remetentes],
            "planos": [{"id": p.pk, "nome": p.nome, "fundamento": p.get_fundamento_display()} for p in planos],
            "consumo": consumo(u),
            "modo": forn.modo(),
        })  # fmt: skip

    @action(detail=True, methods=["get"])
    def destinatarios(self, request, pk=None):
        envio = self.get_object()
        qs = envio.destinatarios.all()
        if request.query_params.get("estado") in Destinatario.Estado.values:
            qs = qs.filter(estado=request.query_params["estado"])
        return Response(DestinatarioSerializer(qs, many=True).data)

    @action(detail=True, methods=["post"])
    def recalcular(self, request, pk=None):
        """Volta a calcular os destinatários (ex.: depois de mudar consentimentos ou inscrições)."""
        with transaction.atomic():
            envio = Envio.objects.select_for_update().get(pk=self.get_object().pk)
            if envio.estado != Envio.Estado.PREPARADO:
                raise serializers.ValidationError({"detail": "Só se recalcula um envio preparado."})
            preparar(envio, envio.responsavel)
        return self._responder(envio)

    @extend_schema(request=EnviarSerializer)
    @action(detail=True, methods=["post"])
    def enviar(self, request, pk=None):
        """Ação expressa: indica quantos destinatários confirmou. Recusa se o número mudou, se já foi enviado, se
        ultrapassa o limite do fornecedor ou (sem autorização) um limite interno."""
        envio = self.get_object()
        if envio.responsavel_id != request.user.pk:
            raise PermissionDenied("Só quem preparou o envio o pode enviar.")
        s = EnviarSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        try:
            envio = enviar(envio.pk, request.user, request=request, **s.validated_data)
        except Conflito as e:
            return _conflito(e)
        return self._responder(envio)

    @action(detail=True, methods=["post"])
    def repetir(self, request, pk=None):
        """Tenta outra vez os destinatários que falharam por erro temporário (até ao máximo de tentativas)."""
        envio = self.get_object()
        if envio.responsavel_id != request.user.pk:
            raise PermissionDenied("Só quem preparou o envio o pode repetir.")
        try:
            envio = enviar(envio.pk, request.user, repetir=True, request=request)
        except Conflito as e:
            return _conflito(e)
        return self._responder(envio)

    @extend_schema(request=MotivoSerializer)
    @action(detail=True, methods=["post"], url_path="pedir-autorizacao")
    def pedir_autorizacao(self, request, pk=None):
        s = MotivoSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        with transaction.atomic():
            envio = Envio.objects.select_for_update().get(pk=self.get_object().pk)
            if envio.estado != Envio.Estado.PREPARADO:
                raise serializers.ValidationError({"detail": "Só se pede autorização para um envio preparado."})
            envio.estado, envio.motivo_pedido = Envio.Estado.AGUARDA, s.validated_data["motivo"]
            envio.pedido_por, envio.pedido_em, envio.atualizado_por = request.user, timezone.now(), request.user
            envio.save()
            registar("envio_email.autorizacao_pedida", modulo=MODULO, objeto=envio, request=request,
                     dados={"motivo": envio.motivo_pedido})  # fmt: skip
        return self._responder(envio)

    def _decidir(self, request, autorizar):
        s = MotivoSerializer(data=request.data) if not autorizar else None
        if s:
            s.is_valid(raise_exception=True)
        with transaction.atomic():
            envio = Envio.objects.select_for_update().get(pk=self.get_object().pk)
            if envio.estado != Envio.Estado.AGUARDA:
                raise serializers.ValidationError({"detail": "Este envio não está à espera de autorização."})
            if request.user.pk in (envio.pedido_por_id, envio.responsavel_id):
                raise PermissionDenied("Não pode decidir um pedido seu.")
            if autorizar:
                envio.estado, envio.autorizado_n = Envio.Estado.AUTORIZADO, envio.destinatarios.filter(
                    estado=Destinatario.Estado.PREPARADO
                ).count()  # fmt: skip
                envio.autorizado_por, envio.autorizado_em = request.user, timezone.now()
                envio.motivo_decisao = (request.data.get("motivo") or "").strip()
            else:
                envio.estado, envio.motivo_decisao = Envio.Estado.PREPARADO, s.validated_data["motivo"]
            envio.atualizado_por = request.user
            envio.save()
            registar("envio_email." + ("autorizado" if autorizar else "recusado"), modulo=MODULO, objeto=envio,
                     request=request, dados={"motivo": envio.motivo_decisao, "n": envio.autorizado_n})  # fmt: skip
        return self._responder(envio)

    @action(detail=True, methods=["post"])
    def autorizar(self, request, pk=None):
        """Autoriza a exceder o limite interno (nunca o do fornecedor) para os destinatários atuais."""
        return self._decidir(request, True)

    @extend_schema(request=MotivoSerializer)
    @action(detail=True, methods=["post"])
    def recusar(self, request, pk=None):
        return self._decidir(request, False)

    @extend_schema(request=MotivoSerializer)
    @action(detail=True, methods=["post"])
    def cancelar(self, request, pk=None):
        s = MotivoSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        with transaction.atomic():
            envio = Envio.objects.select_for_update().get(pk=self.get_object().pk)
            if envio.estado not in (Envio.Estado.PREPARADO, Envio.Estado.AGUARDA, Envio.Estado.AUTORIZADO):
                raise serializers.ValidationError({"detail": "Um envio já submetido não se cancela."})
            envio.estado, envio.motivo_cancelamento = Envio.Estado.CANCELADO, s.validated_data["motivo"]
            envio.atualizado_por = request.user
            envio.save()
            registar("envio_email.cancelado", modulo=MODULO, objeto=envio, request=request,
                     dados={"motivo": envio.motivo_cancelamento})  # fmt: skip
        return self._responder(envio)

    def destroy(self, request, *args, **kwargs):
        raise serializers.ValidationError({"detail": "Os envios não se apagam: cancele-os (fica o histórico)."})


@extend_schema(exclude=True)
@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def avisos_brevo(request):
    """Avisos do Brevo (entregue, devolvido, aberto…). Protegido por um código secreto no endereço; sem código
    configurado, o endereço não existe."""
    from .servicos import aviso_fornecedor

    segredo = settings.BREVO_WEBHOOK_TOKEN
    if not segredo:
        return Response(status=status.HTTP_404_NOT_FOUND)
    if not hmac.compare_digest(str(request.query_params.get("token", "")), segredo):
        return Response(status=status.HTTP_403_FORBIDDEN)
    dados = request.data if isinstance(request.data, list) else [request.data]
    for d in dados[:500]:
        if isinstance(d, dict):
            aviso_fornecedor(d)
    return Response({"recebidos": len(dados)})
