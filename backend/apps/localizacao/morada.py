"""Localização administrativa das moradas (D-83): o **concelho** é o que conta e a **freguesia é opcional**.

Usado nos serializadores de Entidades, Imóveis, Agências e Oportunidades. Regras (validadas no servidor):
- com freguesia e sem concelho, o concelho vem da freguesia;
- a freguesia tem de ser do concelho escolhido;
- o distrito é sempre o do concelho.
"""

from rest_framework import serializers

from .models import Concelho, Freguesia


def localizacao_json(concelho, freguesia) -> dict | None:
    """Para mostrar: nomes e identificadores (o distrito sai do concelho)."""
    c = freguesia.concelho if freguesia is not None else concelho
    if c is None:
        return None
    return {
        "distrito": c.distrito.nome,
        "distrito_id": c.distrito_id,
        "concelho": c.nome,
        "concelho_id": c.pk,
        "freguesia": freguesia.nome if freguesia else None,
        "freguesia_id": freguesia.pk if freguesia else None,
        "codigo": freguesia.codigo if freguesia else c.codigo,
    }


def texto_localizacao(concelho, freguesia) -> str:
    """«Freguesia, Concelho, Distrito» (ou «Concelho, Distrito»), para relatórios e listas."""
    d = localizacao_json(concelho, freguesia)
    return ", ".join(x for x in (d["freguesia"], d["concelho"], d["distrito"]) if x) if d else ""


class LocalizacaoMixin(serializers.Serializer):
    """Campos `concelho`, `freguesia` e `localizacao` (só leitura) + validação comum."""

    concelho = serializers.PrimaryKeyRelatedField(allow_null=True, required=False, queryset=Concelho.objects.all())
    freguesia = serializers.PrimaryKeyRelatedField(allow_null=True, required=False, queryset=Freguesia.objects.all())
    localizacao = serializers.SerializerMethodField()

    def get_localizacao(self, o) -> dict | None:
        return localizacao_json(o.concelho, o.freguesia)

    def acertar_localizacao(self, d: dict) -> dict:
        if "concelho" not in d and "freguesia" not in d:
            return d
        conc = d["concelho"] if "concelho" in d else getattr(self.instance, "concelho", None)
        freg = d["freguesia"] if "freguesia" in d else getattr(self.instance, "freguesia", None)
        if freg is not None:
            if conc is None or ("freguesia" in d and "concelho" not in d):
                conc = freg.concelho  # pedidos que só trazem a freguesia
            elif freg.concelho_id != conc.pk:
                raise serializers.ValidationError({"freguesia": "A freguesia não pertence ao concelho escolhido."})
        d["concelho"], d["freguesia"] = conc, freg
        return d
