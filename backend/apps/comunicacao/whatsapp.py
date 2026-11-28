"""WhatsApp por ligação direta wa.me (D-08, F4-08, D-58).

Abrir a conversa **não** confirma o envio: o CRM só regista um contacto se a pessoa disser que enviou (pelo diário
de contactos da entidade). Não há integração com a API oficial do WhatsApp (exige nova decisão)."""

from urllib.parse import quote

from django.db.models import Q
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.contas.models import Operacao
from apps.contas.permissoes import filtrar, pode
from apps.core.auditoria import registar
from apps.entidades.models import Entidade, TelefoneEntidade

from .models import ModeloMensagem

MAX_TEXTO = 2000


def preencher(texto, entidade, utilizador):
    return (
        texto.replace("{nome_completo}", entidade.nome_completo)
        .replace("{nome}", entidade.nome or entidade.nome_completo)
        .replace("{consultor}", utilizador.nome or "")
    )


class ModeloMensagemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ModeloMensagem
        fields = ["id", "canal", "nome", "texto", "ativo", "ordem", "criado_em"]
        read_only_fields = ["criado_em"]

    def validate_nome(self, v):
        v = v.strip()
        if not v:
            raise serializers.ValidationError("Indique o nome.")
        return v

    def validate_texto(self, v):
        if not v.strip():
            raise serializers.ValidationError("Escreva a mensagem.")
        if len(v) > MAX_TEXTO:
            raise serializers.ValidationError(f"Máximo {MAX_TEXTO} caracteres.")
        return v


class ModeloMensagemViewSet(viewsets.ModelViewSet):
    """Todos os que veem entidades leem os modelos ativos; só o Administrador cria e altera (não se apagam)."""

    serializer_class = ModeloMensagemSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None
    http_method_names = ["get", "post", "patch"]

    def _admin(self):
        return pode(self.request.user, "configuracoes", Operacao.ADMINISTRAR)

    def get_queryset(self):
        qs = ModeloMensagem.objects.all()
        return qs if self._admin() else qs.filter(ativo=True)

    def perform_create(self, s):
        if not self._admin():
            raise PermissionDenied("Só o Administrador gere as mensagens-modelo.")
        m = s.save()
        registar("mensagem_modelo.criada", modulo="configuracoes", objeto=m, request=self.request, dados=s.data)

    def perform_update(self, s):
        if not self._admin():
            raise PermissionDenied("Só o Administrador gere as mensagens-modelo.")
        antes = ModeloMensagemSerializer(s.instance).data
        m = s.save()
        registar("mensagem_modelo.alterada", modulo="configuracoes", objeto=m, request=self.request,
                 dados={"antes": antes, "depois": ModeloMensagemSerializer(m).data})  # fmt: skip


class AbrirSerializer(serializers.Serializer):
    entidade = serializers.IntegerField()
    telefone = serializers.IntegerField()
    modelo = serializers.IntegerField(required=False, allow_null=True)
    texto = serializers.CharField(required=False, allow_blank=True, max_length=MAX_TEXTO)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def abrir_whatsapp(request):
    """Devolve a ligação wa.me (com a mensagem, se houver) para um telefone de uma entidade visível. Não regista
    envio nenhum: só a abertura, na auditoria."""
    s = AbrirSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    d = s.validated_data
    visiveis = filtrar(request.user, "entidades", Operacao.CONSULTAR, Entidade.objects.ativos(),
                       campo_partilhas="partilhada_com")  # fmt: skip
    e = visiveis.filter(pk=d["entidade"]).first()
    if e is None:
        return Response({"detail": "Entidade inexistente ou sem acesso."}, status=status.HTTP_404_NOT_FOUND)
    tel = TelefoneEntidade.objects.filter(pk=d["telefone"], entidade=e).first()
    if tel is None:
        raise serializers.ValidationError({"telefone": "Este telefone não é desta entidade."})
    texto = d.get("texto")
    if texto is None and d.get("modelo"):
        m = ModeloMensagem.objects.filter(Q(pk=d["modelo"]), ativo=True).first()
        if m is None:
            raise serializers.ValidationError({"modelo": "Mensagem-modelo inexistente ou desativada."})
        texto = preencher(m.texto, e, request.user)
    texto = (texto or "").strip()
    url = f"https://wa.me/{''.join(c for c in tel.numero_e164 if c.isdigit())}"
    if texto:
        url += f"?text={quote(texto)}"
    registar("whatsapp.aberto", modulo="entidades", objeto=e, request=request,
             dados={"telefone": tel.numero_e164, "modelo": d.get("modelo"), "com_texto": bool(texto)})  # fmt: skip
    return Response({"url": url, "texto": texto})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def previsualizar_modelos(request):
    """Mensagens-modelo ativas já preenchidas para uma entidade (para escolher no ecrã)."""
    visiveis = filtrar(request.user, "entidades", Operacao.CONSULTAR, Entidade.objects.ativos(),
                       campo_partilhas="partilhada_com")  # fmt: skip
    e = visiveis.filter(pk=request.query_params.get("entidade") or 0).first()
    if e is None:
        return Response({"detail": "Entidade inexistente ou sem acesso."}, status=status.HTTP_404_NOT_FOUND)
    return Response([
        {"id": m.pk, "nome": m.nome, "texto": preencher(m.texto, e, request.user)}
        for m in ModeloMensagem.objects.filter(ativo=True, canal=ModeloMensagem.Canal.WHATSAPP)
    ])  # fmt: skip
