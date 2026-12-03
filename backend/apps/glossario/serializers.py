from rest_framework import serializers

from apps.configuracao.campos import CampoValorLista
from apps.contas.models import Utilizador

from .models import Termo


class TermoSerializer(serializers.ModelSerializer):
    categoria = CampoValorLista("categorias_glossario", allow_null=True, required=False)
    categoria_nome = serializers.CharField(source="categoria.nome", read_only=True, default=None)
    responsavel = serializers.PrimaryKeyRelatedField(required=False, queryset=Utilizador.objects.filter(is_active=True))
    versao = serializers.IntegerField(required=False)
    acoes = serializers.SerializerMethodField()

    class Meta:
        model = Termo
        fields = [
            "id", "referencia", "termo", "categoria", "categoria_nome", "descricao", "observacoes", "responsavel",
            "criado_em", "atualizado_em", "versao", "eliminado_em", "acoes",
        ]  # fmt: skip
        read_only_fields = ["referencia", "criado_em", "atualizado_em", "eliminado_em"]

    def get_acoes(self, o) -> dict[str, bool]:
        return self.context.get("acoes", {}).get(o.pk, {})

    def validate_termo(self, v):
        v = " ".join(v.split())
        if not v:
            raise serializers.ValidationError("O termo é obrigatório.")
        repetido = Termo.objects.ativos().filter(termo__iexact=v)
        if self.instance:
            repetido = repetido.exclude(pk=self.instance.pk)
        if repetido.exists():
            raise serializers.ValidationError("Este termo já existe no glossário.")
        return v

    def create(self, d):
        d.pop("versao", None)
        return super().create(d)

    def update(self, o, d):
        d.pop("versao", None)
        return super().update(o, d)
