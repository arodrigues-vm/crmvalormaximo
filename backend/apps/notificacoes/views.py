from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.configuracao.campos import opcoes_lista
from apps.configuracao.personalizados import ECRAS
from apps.contas.models import Operacao, Utilizador
from apps.contas.permissoes import pode
from apps.core.auditoria import registar

from . import automacoes as auto
from .catalogo import TIPOS
from .models import (
    Automacao,
    ConfiguracaoNotificacao,
    Entrega,
    ExecucaoAutomacao,
    Notificacao,
    PreferenciaNotificacao,
    SubscricaoPush,
)
from .servicos import canais, configuracao, gerar


def _admin(u):
    return pode(u, "configuracoes", Operacao.ADMINISTRAR)


def _entregas(n):
    return [{"canal": e.canal, "estado": e.estado, "estado_nome": e.get_estado_display(), "erro": e.ultimo_erro,
             "emitida_em": e.emitida_em, "entregue_em": e.entregue_em} for e in n.entregas.all()]  # fmt: skip


def _json(n):
    return {"id": n.id, "tipo": n.tipo, "titulo": n.titulo, "texto": n.texto, "caminho": n.caminho,
            "criada_em": n.criada_em, "lida": n.lida_em is not None, "entregas": _entregas(n)}  # fmt: skip


@extend_schema(summary="As minhas notificações (sino)")
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def lista(request):
    """Notificações do sino. Também gera as que têm data (no máximo uma vez por minuto), para o sino funcionar mesmo
    sem o serviço operacional; os envios externos ficam para o serviço."""
    u = request.user
    if cache.add(f"notif-gerar-{u.pk}", 1, 60):
        gerar(u)
    qs = Notificacao.objects.filter(utilizador=u, no_sino=True).prefetch_related("entregas")
    if request.query_params.get("todas") != "1":
        qs = qs.filter(lida_em__isnull=True)
    return Response({"por_ler": Notificacao.objects.filter(utilizador=u, no_sino=True, lida_em__isnull=True).count(),
                     "itens": [_json(n) for n in qs[:100]]})  # fmt: skip


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def marcar_lida(request, pk):
    n = Notificacao.objects.filter(pk=pk, utilizador=request.user).first()
    if n is None:
        return Response(status=status.HTTP_404_NOT_FOUND)
    if n.lida_em is None:
        n.lida_em = timezone.now()
        n.save(update_fields=["lida_em"])
    return Response(_json(n))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def marcar_todas(request):
    n = Notificacao.objects.filter(utilizador=request.user, lida_em__isnull=True).update(lida_em=timezone.now())
    return Response({"marcadas": n})


# Preferências pessoais ---------------------------------------------------------------------------------------------


class PreferenciasSerializer(serializers.Serializer):
    preferencias = serializers.DictField(child=serializers.DictField(child=serializers.BooleanField()))


@extend_schema(request=PreferenciasSerializer, summary="As minhas preferências de notificação")
@api_view(["GET", "PUT"])
@permission_classes([IsAuthenticated])
def preferencias(request):
    u = request.user
    if request.method == "PUT":
        s = PreferenciasSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        antes = {t: canais(u, t) for t in TIPOS}
        with transaction.atomic():
            for tipo, valores in s.validated_data["preferencias"].items():
                if tipo not in TIPOS:
                    raise serializers.ValidationError({"preferencias": f"Tipo inválido: {tipo}."})
                c = configuracao(tipo)
                if c["obrigatorio"] or not c["ativo"]:
                    continue  # o Administrador decide: ignora-se em silêncio
                for canal, ativo in valores.items():
                    if canal not in ("sino", "email", "push"):
                        raise serializers.ValidationError({"preferencias": f"Canal inválido: {canal}."})
                    PreferenciaNotificacao.objects.update_or_create(utilizador=u, tipo=tipo, canal=canal,
                                                                    defaults={"ativo": ativo})  # fmt: skip
        registar("notificacoes.preferencias", modulo="notificacoes", request=request,
                 dados={"antes": antes, "depois": {t: canais(u, t) for t in TIPOS}})  # fmt: skip
    subs = SubscricaoPush.objects.filter(utilizador=u, ativa=True)
    return Response({
        "tipos": [{**configuracao(t), "canais": canais(u, t)} for t in TIPOS],
        "tem_email": bool(u.email),
        "aparelhos": [{"id": s.id, "aparelho": s.aparelho, "criada_em": s.criada_em} for s in subs],
    })  # fmt: skip


# Configuração (Administrador) --------------------------------------------------------------------------------------


class ConfigSerializer(serializers.Serializer):
    tipo = serializers.ChoiceField(choices=list(TIPOS))
    ativo = serializers.BooleanField()
    sino = serializers.BooleanField()
    email = serializers.BooleanField()
    push = serializers.BooleanField()
    obrigatorio = serializers.BooleanField()


@extend_schema(request=ConfigSerializer(many=True), summary="Configuração das notificações (Administrador)")
@api_view(["GET", "PUT"])
@permission_classes([IsAuthenticated])
def configuracao_view(request):
    if not _admin(request.user):
        raise PermissionDenied("Só o Administrador configura as notificações.")
    if request.method == "PUT":
        s = ConfigSerializer(data=request.data, many=True)
        s.is_valid(raise_exception=True)
        with transaction.atomic():
            for d in s.validated_data:
                antes = configuracao(d["tipo"])
                ConfiguracaoNotificacao.objects.update_or_create(tipo=d["tipo"], defaults={
                    k: d[k] for k in ("ativo", "sino", "email", "push", "obrigatorio")})  # fmt: skip
                depois = configuracao(d["tipo"])
                if antes != depois:
                    registar("notificacoes.configuracao", modulo="configuracoes", request=request,
                             dados={"tipo": d["tipo"], "antes": antes, "depois": depois})  # fmt: skip
    hoje = timezone.localdate()
    entregas = Entrega.objects.filter(criada_em__date=hoje)
    return Response({
        "tipos": [configuracao(t) for t in TIPOS],
        "hoje": {e: entregas.filter(estado=e).count() for e in Entrega.Estado.values},
    })  # fmt: skip


# Aparelhos (Web Push) ---------------------------------------------------------------------------------------------


class SubscricaoSerializer(serializers.Serializer):
    endpoint = serializers.URLField(max_length=1000)
    p256dh = serializers.CharField(max_length=200)
    auth = serializers.CharField(max_length=100)
    aparelho = serializers.CharField(max_length=200, required=False, allow_blank=True)

    def validate_endpoint(self, v):
        if not v.startswith("https://"):
            raise serializers.ValidationError("Endereço inválido.")
        return v


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def chave_push(request):
    from .push import chaves

    return Response({"publica": chaves()[1]})


@extend_schema(request=SubscricaoSerializer)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def subscrever(request):
    s = SubscricaoSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    d = s.validated_data
    sub, _ = SubscricaoPush.objects.update_or_create(
        endpoint=d["endpoint"],
        defaults={"utilizador": request.user, "p256dh": d["p256dh"], "auth": d["auth"],
                  "aparelho": d.get("aparelho", "")[:200], "ativa": True, "ultima_falha": ""},
    )  # fmt: skip
    registar("notificacoes.aparelho_autorizado", modulo="notificacoes", request=request, dados={"id": sub.pk})
    return Response({"id": sub.pk}, status=status.HTTP_201_CREATED)


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def remover_aparelho(request, pk):
    n, _ = SubscricaoPush.objects.filter(pk=pk, utilizador=request.user).delete()
    if n:
        registar("notificacoes.aparelho_removido", modulo="notificacoes", request=request, dados={"id": pk})
    return Response(status=status.HTTP_204_NO_CONTENT if n else status.HTTP_404_NOT_FOUND)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def testar(request):
    """Notificação de teste para a própria pessoa, por todos os canais que tem ligados (envia já)."""
    from .models import Notificacao as N
    from .servicos import despachar

    u = request.user
    n = N.objects.create(utilizador=u, tipo="teste", chave=f"teste-{timezone.now():%Y%m%d%H%M%S%f}",
                         titulo="Notificação de teste", texto="Se está a ler isto, as notificações chegam aqui.",
                         caminho="/conta")  # fmt: skip
    if u.email:
        Entrega.objects.create(notificacao=n, canal="email")
    if SubscricaoPush.objects.filter(utilizador=u, ativa=True).exists():
        Entrega.objects.create(notificacao=n, canal="push")
    despachar()
    return Response(_json(N.objects.prefetch_related("entregas").get(pk=n.pk)))


# Automações (Administrador) ---------------------------------------------------------------------------------------


class AutomacaoSerializer(serializers.ModelSerializer):
    gatilho_nome = serializers.SerializerMethodField()
    acao_nome = serializers.SerializerMethodField()
    resumo = serializers.SerializerMethodField()

    class Meta:
        model = Automacao
        fields = ["id", "nome", "descricao", "gatilho", "gatilho_nome", "condicoes", "acao", "acao_nome",
                  "parametros", "ativo", "ativada_em", "ordem", "criado_em", "resumo"]  # fmt: skip
        read_only_fields = ["ativada_em", "criado_em"]

    def get_gatilho_nome(self, a) -> str:
        return auto.GATILHOS.get(a.gatilho, (a.gatilho,))[0]

    def get_acao_nome(self, a) -> str:
        return auto.ACOES.get(a.acao, a.acao)

    def get_resumo(self, a) -> dict:
        ex = a.execucoes.all()
        return {r: ex.filter(resultado=r).count() for r in ExecucaoAutomacao.Resultado.values}

    def validate_nome(self, v):
        v = v.strip()
        if not v:
            raise serializers.ValidationError("Indique o nome.")
        return v

    def validate(self, d):
        g = d.get("gatilho", getattr(self.instance, "gatilho", None))
        a = d.get("acao", getattr(self.instance, "acao", None))
        c = d.get("condicoes", getattr(self.instance, "condicoes", {}))
        p = d.get("parametros", getattr(self.instance, "parametros", {}))
        d["condicoes"], d["parametros"] = auto.validar(g, c, a, p)
        ativo = d.get("ativo", getattr(self.instance, "ativo", False))
        if ativo and not getattr(self.instance, "ativo", False):
            d["ativada_em"] = timezone.now()
        return d


class AutomacaoViewSet(viewsets.ModelViewSet):
    """Só quem pode administrar as automações (por omissão, o Administrador). Não se apagam: desligam-se (fica o
    registo das execuções)."""

    serializer_class = AutomacaoSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None
    http_method_names = ["get", "post", "patch"]

    def get_queryset(self):
        if not pode(self.request.user, "automacoes", Operacao.CONSULTAR):
            raise PermissionDenied("Não tem acesso às automações.")
        return Automacao.objects.all()

    def _exigir(self, op):
        if not pode(self.request.user, "automacoes", op):
            raise PermissionDenied("Não tem permissão para alterar automações.")

    def perform_create(self, s):
        self._exigir(Operacao.CRIAR)
        a = s.save()
        registar("automacao.criada", modulo="automacoes", objeto=a, request=self.request, dados=s.data)

    def perform_update(self, s):
        self._exigir(Operacao.EDITAR)
        antes = AutomacaoSerializer(s.instance).data
        a = s.save()
        registar("automacao.alterada", modulo="automacoes", objeto=a, request=self.request,
                 dados={"antes": antes, "depois": AutomacaoSerializer(a).data})  # fmt: skip

    @action(detail=False, methods=["get"])
    def opcoes(self, request):
        from apps.relatorios.catalogo import colunas

        gatilhos = []
        for k, (nome, ecra, _tipo, _, dias) in auto.GATILHOS.items():
            cols = colunas(ecra)
            gatilhos.append({
                "valor": k, "nome": nome, "modulo": ECRAS[ecra][2], "dias": dias,
                "pode_criar_tarefa": ecra in auto.ORIGENS_TAREFA,
                "listas": [{"chave": c.chave, "nome": c.nome, "opcoes": opcoes_lista(c.lista)}
                           for c in cols.values() if c.lista],
            })  # fmt: skip
        return Response({
            "gatilhos": gatilhos,
            "acoes": [{"valor": k, "nome": n} for k, n in auto.ACOES.items()],
            "pessoas": list(Utilizador.objects.filter(is_active=True).order_by("nome").values("id", "nome")),
        })  # fmt: skip

    @action(detail=True, methods=["get"])
    def execucoes(self, request, pk=None):
        a = self.get_object()
        return Response([
            {"id": e.id, "momento": e.momento, "chave": e.chave, "modulo": e.modulo, "objeto_id": e.objeto_id,
             "resultado": e.resultado, "resultado_nome": e.get_resultado_display(), "detalhe": e.detalhe}
            for e in a.execucoes.all()[:200]
        ])  # fmt: skip
