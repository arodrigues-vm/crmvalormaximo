from rest_framework import serializers

from apps.contas.models import Utilizador
from apps.entidades.models import Entidade
from apps.marketing_entidades.models import PlanoEntidades

from .models import Destinatario, Envio, LimiteUtilizador, Remetente


class RemetenteSerializer(serializers.ModelSerializer):
    utilizador = serializers.PrimaryKeyRelatedField(
        queryset=Utilizador.objects.filter(is_active=True), allow_null=True, required=False
    )
    autorizados = serializers.PrimaryKeyRelatedField(
        queryset=Utilizador.objects.filter(is_active=True), many=True, required=False
    )
    utilizador_nome = serializers.CharField(source="utilizador.nome", read_only=True, default=None)
    autorizados_nomes = serializers.SerializerMethodField()
    verificacao_nome = serializers.CharField(source="get_verificacao_display", read_only=True)
    tipo_nome = serializers.CharField(source="get_tipo_display", read_only=True)

    class Meta:
        model = Remetente
        fields = ["id", "tipo", "tipo_nome", "nome", "email", "responder_para", "utilizador", "utilizador_nome",
                  "todos", "autorizados", "autorizados_nomes", "ativo", "verificacao", "verificacao_nome",
                  "verificado_em", "detalhe_verificacao", "criado_em"]  # fmt: skip
        read_only_fields = ["verificacao", "verificado_em", "detalhe_verificacao", "criado_em"]

    def get_autorizados_nomes(self, r) -> list[str]:
        return [u.nome for u in r.autorizados.all()]

    def validate_email(self, v):
        return v.strip().lower()

    def validate_nome(self, v):
        v = v.strip()
        if not v:
            raise serializers.ValidationError("Indique o nome que aparece ao destinatário.")
        return v

    def validate(self, dados):
        tipo = dados.get("tipo", getattr(self.instance, "tipo", None))
        utilizador = dados.get("utilizador", getattr(self.instance, "utilizador", None))
        if self.instance and "tipo" in dados and dados["tipo"] != self.instance.tipo:
            raise serializers.ValidationError({"tipo": "O tipo de um remetente não muda; crie outro."})
        if tipo == Remetente.Tipo.INDIVIDUAL:
            if not utilizador:
                raise serializers.ValidationError({"utilizador": "Indique o consultor dono deste remetente."})
            dados["todos"], dados["autorizados"] = False, []
        elif utilizador:
            raise serializers.ValidationError({"utilizador": "O remetente central não pertence a uma pessoa."})
        if (self.instance and "email" in dados and dados["email"] != self.instance.email
                and self.instance.envios.exists()):  # fmt: skip
            raise serializers.ValidationError(
                {"email": "Este remetente já foi usado: desative-o e crie outro com o endereço novo."}
            )
        return dados

    def update(self, instance, dados):
        if "email" in dados and dados["email"] != instance.email:
            dados["verificacao"] = Remetente.Verificacao.POR_VERIFICAR
            instance.verificado_em, instance.detalhe_verificacao = None, ""
        return super().update(instance, dados)


class LimiteSerializer(serializers.ModelSerializer):
    class Meta:
        model = LimiteUtilizador
        fields = ["dia", "mes"]

    def validate(self, dados):
        for k in ("dia", "mes"):
            v = dados.get(k)
            if v is not None and v > 100_000:
                raise serializers.ValidationError({k: "Valor demasiado alto."})
        return dados


class DestinatarioSerializer(serializers.ModelSerializer):
    estado_nome = serializers.CharField(source="get_estado_display", read_only=True)

    class Meta:
        model = Destinatario
        fields = ["id", "entidade", "nome", "email", "estado", "estado_nome", "motivo_exclusao", "tentativas",
                  "ultimo_erro", "submetido_em", "aceite_em", "entregue_em", "aberto_em", "falhou_em"]  # fmt: skip


class EnvioSerializer(serializers.ModelSerializer):
    entidade = serializers.PrimaryKeyRelatedField(queryset=Entidade.objects.ativos(), allow_null=True, required=False)
    plano = serializers.PrimaryKeyRelatedField(
        queryset=PlanoEntidades.objects.filter(ativo=True), allow_null=True, required=False
    )
    remetente = serializers.PrimaryKeyRelatedField(queryset=Remetente.objects.filter(ativo=True))
    remetente_nome = serializers.CharField(source="remetente.__str__", read_only=True)
    entidade_nome = serializers.CharField(source="entidade.nome_completo", read_only=True, default=None)
    plano_nome = serializers.CharField(source="plano.nome", read_only=True, default=None)
    tipo_nome = serializers.CharField(source="get_tipo_display", read_only=True)
    estado_nome = serializers.CharField(source="get_estado_display", read_only=True)
    responsavel_nome = serializers.CharField(source="responsavel.nome", read_only=True)
    pedido_por_nome = serializers.CharField(source="pedido_por.nome", read_only=True, default=None)
    autorizado_por_nome = serializers.CharField(source="autorizado_por.nome", read_only=True, default=None)
    resumo = serializers.SerializerMethodField()
    versao = serializers.IntegerField(required=False)
    acoes = serializers.SerializerMethodField()

    class Meta:
        model = Envio
        fields = [
            "id", "referencia", "tipo", "tipo_nome", "estado", "estado_nome", "remetente", "remetente_nome",
            "assunto", "corpo", "entidade", "entidade_nome", "plano", "plano_nome", "fundamento", "modo",
            "motivo_pedido", "pedido_por", "pedido_por_nome", "pedido_em", "autorizado_por", "autorizado_por_nome",
            "autorizado_em", "autorizado_n", "motivo_decisao", "submetido_em", "motivo_cancelamento",
            "responsavel", "responsavel_nome", "resumo", "criado_em", "atualizado_em", "versao", "acoes",
        ]  # fmt: skip
        read_only_fields = [
            "estado", "fundamento", "modo", "motivo_pedido", "pedido_por", "pedido_em", "autorizado_por",
            "autorizado_em", "autorizado_n", "motivo_decisao", "submetido_em", "motivo_cancelamento", "responsavel",
            "criado_em", "atualizado_em",
        ]  # fmt: skip
        validators = []

    def get_resumo(self, envio) -> dict:
        from .servicos import resumo

        return resumo(envio)

    def get_acoes(self, envio) -> dict[str, bool]:
        return self.context.get("acoes", {}).get(envio.pk, {})

    def validate_assunto(self, v):
        v = v.strip()
        if not v:
            raise serializers.ValidationError("Indique o assunto.")
        return v

    def validate_corpo(self, v):
        if not v.strip():
            raise serializers.ValidationError("Escreva a mensagem.")
        if len(v) > 20_000:
            raise serializers.ValidationError("A mensagem é demasiado longa (máximo 20 000 caracteres).")
        return v

    def validate(self, dados):
        if self.instance:
            if self.instance.estado != Envio.Estado.PREPARADO:
                raise serializers.ValidationError({"detail": "Só se altera um envio que ainda está preparado."})
            for k in ("tipo", "entidade", "plano"):
                if k in dados and dados[k] != getattr(self.instance, k):
                    raise serializers.ValidationError({k: "Não muda depois de preparado: cancele e prepare outro."})
            return dados
        tipo = dados.get("tipo")
        if tipo == Envio.Tipo.INDIVIDUAL and not dados.get("entidade"):
            raise serializers.ValidationError({"entidade": "Escolha a entidade."})
        if tipo == Envio.Tipo.CAMPANHA and not dados.get("plano"):
            raise serializers.ValidationError({"plano": "Escolha o plano de Marketing de Entidades."})
        if tipo == Envio.Tipo.INDIVIDUAL:
            dados["plano"] = None
        else:
            dados["entidade"] = None
        return dados


class EnviarSerializer(serializers.Serializer):
    confirmar_n = serializers.IntegerField(min_value=0)
    exceder = serializers.BooleanField(default=False)
    motivo = serializers.CharField(required=False, allow_blank=True, default="")


class MotivoSerializer(serializers.Serializer):
    motivo = serializers.CharField()

    def validate_motivo(self, v):
        if not v.strip():
            raise serializers.ValidationError("Indique o motivo.")
        return v.strip()
