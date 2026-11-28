from rest_framework import serializers

from apps.configuracao.campos import CampoValorLista
from apps.configuracao.models import ValorLista

from . import validacao as v
from .models import FaseChecklist, Guiao, Objecao, PerguntaTreino, Principio, SimulacaoTreino

BASE = ["id", "referencia", "chave", "ativo", "ordem", "versao", "tem_original", "criado_em", "atualizado_em"]


class _Base(serializers.ModelSerializer):
    versao = serializers.IntegerField(required=False)
    tem_original = serializers.SerializerMethodField()
    acoes = serializers.SerializerMethodField()

    def get_tem_original(self, o) -> bool:
        return bool(o.original)

    def get_acoes(self, o) -> dict:
        return {"editar": bool(self.context.get("pode_editar"))}


def _fontes():
    return serializers.PrimaryKeyRelatedField(queryset=ValorLista.objects.filter(lista__chave="fontes_formacao"),
                                              many=True, required=False)  # fmt: skip


def _nomes_fontes(o) -> list[str]:
    return [f.nome for f in o.fontes.all()]


class GuiaoSerializer(_Base):
    categoria = CampoValorLista("categorias_guiao", allow_null=True, required=False)
    origem = CampoValorLista("origens_conteudo_angariacao", allow_null=True, required=False)
    fontes = _fontes()
    categoria_nome = serializers.CharField(source="categoria.nome", read_only=True, default=None)
    origem_nome = serializers.CharField(source="origem.nome", read_only=True, default=None)
    origem_categoria = serializers.CharField(source="origem.categoria", read_only=True, default=None)
    fontes_nomes = serializers.SerializerMethodField()

    class Meta:
        model = Guiao
        fields = [*BASE, "titulo", "categoria", "categoria_nome", "origem", "origem_nome", "origem_categoria",
                  "fontes", "fontes_nomes", "quando_usar", "passos", "texto_carta", "se_recusar", "pontos_chave",
                  "cuidado", "alternativa_honesta", "acoes"]  # fmt: skip
        read_only_fields = ["referencia", "chave", "criado_em", "atualizado_em"]

    get_fontes_nomes = staticmethod(_nomes_fontes)

    def validate_titulo(self, x):
        return v._texto(x, "titulo")

    def validate_passos(self, x):
        return v.passos_guiao(x)

    def validate_pontos_chave(self, x):
        return v.lista_textos(x, "pontos_chave")


class ObjecaoSerializer(_Base):
    momento = CampoValorLista("momentos_objecao", allow_null=True, required=False)
    origem = CampoValorLista("origens_conteudo_angariacao", allow_null=True, required=False)
    fontes = _fontes()
    guiao_relacionado = serializers.PrimaryKeyRelatedField(queryset=Guiao.objects.ativos(), allow_null=True,
                                                           required=False)  # fmt: skip
    momento_nome = serializers.CharField(source="momento.nome", read_only=True, default=None)
    origem_nome = serializers.CharField(source="origem.nome", read_only=True, default=None)
    origem_categoria = serializers.CharField(source="origem.categoria", read_only=True, default=None)
    guiao_relacionado_titulo = serializers.CharField(source="guiao_relacionado.titulo", read_only=True, default=None)
    fontes_nomes = serializers.SerializerMethodField()

    class Meta:
        model = Objecao
        fields = [*BASE, "objecao", "momento", "momento_nome", "origem", "origem_nome", "origem_categoria", "fontes",
                  "fontes_nomes", "resposta", "passos", "caminhos", "porque_funciona", "nota", "proximo_passo",
                  "cuidado", "guiao_relacionado", "guiao_relacionado_titulo", "acoes"]  # fmt: skip
        read_only_fields = ["referencia", "chave", "criado_em", "atualizado_em"]

    get_fontes_nomes = staticmethod(_nomes_fontes)

    def validate_objecao(self, x):
        return v._texto(x, "objecao")

    def validate_passos(self, x):
        return v.lista_textos(x, "passos")

    def validate_caminhos(self, x):
        return v.caminhos(x)


class FaseChecklistSerializer(_Base):
    class Meta:
        model = FaseChecklist
        fields = [*BASE, "nome", "descricao", "itens", "acoes"]
        read_only_fields = ["referencia", "chave", "criado_em", "atualizado_em"]

    def validate_nome(self, x):
        return v._texto(x, "nome")

    def validate_itens(self, x):
        return v.itens_checklist(x)


class PerguntaTreinoSerializer(_Base):
    class Meta:
        model = PerguntaTreino
        fields = [*BASE, "situacao", "opcoes", "certa", "explicacao", "fonte", "acoes"]
        read_only_fields = ["referencia", "chave", "criado_em", "atualizado_em"]

    def validate_situacao(self, x):
        return v._texto(x, "situacao")

    def validate(self, d):
        opcoes = d.get("opcoes", getattr(self.instance, "opcoes", []))
        certa = d.get("certa", getattr(self.instance, "certa", 0))
        d["opcoes"] = v.opcoes_pergunta(opcoes, certa)
        return d


class SimulacaoTreinoSerializer(_Base):
    class Meta:
        model = SimulacaoTreino
        fields = [*BASE, "titulo", "introducao", "inicio", "nos", "finais", "acoes"]
        read_only_fields = ["referencia", "chave", "criado_em", "atualizado_em"]

    def validate_titulo(self, x):
        return v._texto(x, "titulo")

    def validate(self, d):
        inicio = d.get("inicio", getattr(self.instance, "inicio", ""))
        nos = d.get("nos", getattr(self.instance, "nos", {}))
        finais = d.get("finais", getattr(self.instance, "finais", {}))
        d["nos"], d["finais"] = v.arvore(inicio, nos, finais)
        return d


class PrincipioSerializer(_Base):
    grupo = CampoValorLista("grupos_principio_angariacao")
    fontes = _fontes()
    grupo_nome = serializers.CharField(source="grupo.nome", read_only=True, default=None)
    grupo_categoria = serializers.CharField(source="grupo.categoria", read_only=True, default=None)
    fontes_nomes = serializers.SerializerMethodField()

    class Meta:
        model = Principio
        fields = [*BASE, "grupo", "grupo_nome", "grupo_categoria", "titulo", "texto", "fontes", "fontes_nomes",
                  "acoes"]  # fmt: skip
        read_only_fields = ["referencia", "chave", "criado_em", "atualizado_em"]

    get_fontes_nomes = staticmethod(_nomes_fontes)

    def validate_titulo(self, x):
        return v._texto(x, "titulo")

    def validate_texto(self, x):
        return v._texto(x, "texto")
