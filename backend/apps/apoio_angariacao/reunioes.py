"""Reunião de angariação (Fase C, D-60): ligada à oportunidade, com a checklist em fotografia."""

from django.db import transaction
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.configuracao.campos import CampoValorLista, opcoes_lista
from apps.configuracao.models import ValorLista
from apps.contas.models import Operacao
from apps.contas.permissoes import filtrar, pode_no_registo
from apps.core.auditoria import registar
from apps.core.vistas import RegistoViewSet
from apps.entidades.models import Entidade
from apps.imoveis.views import entidades_visiveis
from apps.oportunidades.models import Oportunidade

from .lembretes import sincronizar_confirmacao
from .models import FaseChecklist, Objecao, RegistoContacto, ReuniaoAngariacao


def fotografia_checklist():
    """Cópia das fases e itens ativos (com o texto): a reunião fica igual mesmo que a biblioteca mude."""
    return [
        {"fase": f.nome, "descricao": f.descricao,
         "itens": [{"texto": i["texto"], "detalhe": i.get("detalhe", ""), "feito": False}
                   for i in f.itens if i.get("ativo", True)]}
        for f in FaseChecklist.objects.ativos().filter(ativo=True).order_by("ordem", "id")
    ]  # fmt: skip


def validar_marcas(atual, nova):
    """Só se mudam as marcas «feito» (e a nota de cada item); os textos ficam como na fotografia."""
    if not isinstance(nova, list) or len(nova) != len(atual):
        raise serializers.ValidationError({"checklist": "A checklist da reunião não pode mudar de estrutura."})
    saida = []
    for fa, fn in zip(atual, nova, strict=True):
        itens = fn.get("itens") if isinstance(fn, dict) else None
        if not isinstance(itens, list) or len(itens) != len(fa["itens"]):
            raise serializers.ValidationError({"checklist": "A checklist da reunião não pode mudar de estrutura."})
        saida.append({**fa, "itens": [
            {**ia, "feito": bool(inova.get("feito")), "nota": str(inova.get("nota") or "")[:500]}
            for ia, inova in zip(fa["itens"], itens, strict=True)
        ]})  # fmt: skip
    return saida


class ReuniaoSerializer(serializers.ModelSerializer):
    oportunidade = serializers.PrimaryKeyRelatedField(queryset=Oportunidade.objects.ativos())
    participantes = serializers.PrimaryKeyRelatedField(queryset=Entidade.objects.ativos(), many=True, required=False)
    servicos = serializers.PrimaryKeyRelatedField(
        queryset=ValorLista.objects.filter(lista__chave="servicos_angariacao"), many=True, required=False)  # fmt: skip
    objecoes = serializers.PrimaryKeyRelatedField(queryset=Objecao.objects.ativos(), many=True, required=False)
    regime_pretendido = CampoValorLista("regimes_cmi", allow_null=True, required=False)
    resultado = CampoValorLista("resultados_reuniao", allow_null=True, required=False)
    oportunidade_referencia = serializers.CharField(source="oportunidade.referencia", read_only=True)
    entidade_nome = serializers.CharField(source="oportunidade.entidade.nome_completo", read_only=True, default=None)
    imovel_referencia = serializers.CharField(source="imovel.referencia", read_only=True, default=None)
    angariacao_referencia = serializers.CharField(source="angariacao.referencia", read_only=True, default=None)
    participantes_nomes = serializers.SerializerMethodField()
    servicos_nomes = serializers.SerializerMethodField()
    objecoes_nomes = serializers.SerializerMethodField()
    regime_nome = serializers.CharField(source="regime_pretendido.nome", read_only=True, default=None)
    resultado_nome = serializers.CharField(source="resultado.nome", read_only=True, default=None)
    resultado_categoria = serializers.CharField(source="resultado.categoria", read_only=True, default=None)
    responsavel_nome = serializers.CharField(source="responsavel.nome", read_only=True)
    progresso = serializers.SerializerMethodField()
    tarefa_confirmacao_prazo = serializers.DateField(source="tarefa_confirmacao.prazo", read_only=True, default=None)
    tarefa_confirmacao_feita = serializers.SerializerMethodField()
    versao = serializers.IntegerField(required=False)
    acoes = serializers.SerializerMethodField()

    class Meta:
        model = ReuniaoAngariacao
        fields = ["id", "referencia", "oportunidade", "oportunidade_referencia", "entidade_nome", "imovel",
                  "imovel_referencia", "data", "participantes", "participantes_nomes", "checklist", "progresso",
                  "servicos", "servicos_nomes", "regime_pretendido", "regime_nome", "objecoes", "objecoes_nomes",
                  "causa", "resultado", "resultado_nome", "resultado_categoria", "angariacao", "angariacao_referencia",
                  "compromisso", "tarefa_confirmacao", "tarefa_confirmacao_prazo", "tarefa_confirmacao_feita",
                  "observacoes", "responsavel", "responsavel_nome", "versao", "acoes", "criado_em",
                  "atualizado_em"]  # fmt: skip
        read_only_fields = [
            "referencia",
            "imovel",
            "compromisso",
            "tarefa_confirmacao",
            "responsavel",
            "criado_em",
            "atualizado_em",
        ]
        validators = []

    def get_participantes_nomes(self, r) -> list[str]:
        vis = self.context.get("entidades_visiveis", set())
        return [e.nome_completo if e.pk in vis else "—" for e in r.participantes.all()]

    def get_servicos_nomes(self, r) -> list[str]:
        return [s.nome for s in r.servicos.all()]

    def get_objecoes_nomes(self, r) -> list[str]:
        return [o.objecao for o in r.objecoes.all()]

    def get_tarefa_confirmacao_feita(self, r) -> bool:
        return bool(r.tarefa_confirmacao_id and r.tarefa_confirmacao.concluida_em)

    def get_progresso(self, r) -> dict:
        itens = [i for f in r.checklist for i in f.get("itens", [])]
        return {"feitos": sum(1 for i in itens if i.get("feito")), "total": len(itens)}

    def get_acoes(self, r) -> dict:
        return self.context.get("acoes", {}).get(r.pk, {})

    def validate(self, d):
        op = d.get("oportunidade") or getattr(self.instance, "oportunidade", None)
        if self.instance and "oportunidade" in d and d["oportunidade"] != self.instance.oportunidade:
            raise serializers.ValidationError({"oportunidade": "A reunião não muda de oportunidade."})
        if "checklist" in d:
            atual = self.instance.checklist if self.instance else None
            if atual is None:
                d.pop("checklist")  # na criação, a checklist é sempre a fotografia da biblioteca
            else:
                d["checklist"] = validar_marcas(atual, d["checklist"])
        cmi = d.get("angariacao")
        if cmi is not None:
            if cmi.imovel_id not in imoveis_possiveis(op):
                raise serializers.ValidationError(
                    {"angariacao": "O CMI tem de ser do imóvel desta oportunidade (ou de um imóvel do proprietário)."}
                )
            if op.imovel_id is None:
                d["imovel"] = cmi.imovel  # oportunidade sem imóvel ligado: a reunião fica com o imóvel do CMI
        for s in d.get("servicos", []):
            if not s.ativo and s not in (self.instance.servicos.all() if self.instance else []):
                raise serializers.ValidationError({"servicos": f"«{s.nome}» não está disponível."})
        return d


def imoveis_possiveis(op) -> list[int]:
    """Imóveis cujos CMI se podem ligar a uma reunião (D-80): o da oportunidade; se a oportunidade não tiver imóvel
    ligado (por exemplo, foi só descrito), os imóveis de que o proprietário da oportunidade é proprietário."""
    from apps.imoveis.models import Proprietario

    if op is None:
        return []
    if op.imovel_id:
        return [op.imovel_id]
    if not op.entidade_id:
        return []
    return list(
        Proprietario.objects.filter(entidade_id=op.entidade_id, imovel__eliminado_em__isnull=True).values_list(
            "imovel_id", flat=True
        )
    )


class ReuniaoViewSet(RegistoViewSet):
    """Reuniões de angariação: permissões das Oportunidades (a reunião faz parte da oportunidade)."""

    modulo = "oportunidades"
    ecra = "reunioes_angariacao"
    modelo = ReuniaoAngariacao
    nome_registo = "reuniao_angariacao"
    serializer_class = ReuniaoSerializer
    http_method_names = ["get", "post", "patch", "delete"]
    campos_auditados = ["data", "resultado_id", "regime_pretendido_id", "angariacao_id", "causa"]

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["entidades_visiveis"] = entidades_visiveis(self.request.user)
        return ctx

    def base_queryset(self):
        return ReuniaoAngariacao.objects.select_related(
            "oportunidade__entidade",
            "imovel",
            "angariacao",
            "tarefa_confirmacao",
            "regime_pretendido",
            "resultado",
            "responsavel",
        ).prefetch_related("participantes", "servicos", "objecoes")

    def filtros(self, qs):
        if self.request.query_params.get("oportunidade"):
            qs = qs.filter(oportunidade_id=self.request.query_params["oportunidade"])
        return qs.order_by("-data", "-id")

    @extend_schema(parameters=[OpenApiParameter("oportunidade", int)])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        op = s.validated_data["oportunidade"]
        if not pode_no_registo(request.user, "oportunidades", Operacao.EDITAR, op, campo_partilhas="partilhada_com"):
            raise PermissionDenied("Não pode registar reuniões nesta oportunidade.")
        participantes = s.validated_data.pop("participantes", None)
        if participantes is None:
            participantes = [op.entidade] if op.entidade_id else []
            if op.imovel_id:
                participantes += [p.entidade for p in op.imovel.proprietarios.select_related("entidade")]
        marcada = (RegistoContacto.objects.ativos().filter(oportunidade=op, compromisso__isnull=False)
                   .order_by("-criado_em").first())  # fmt: skip
        with transaction.atomic():
            r = s.save(
                checklist=fotografia_checklist(), imovel=op.imovel, responsavel=op.responsavel,
                compromisso=marcada.compromisso if marcada else None, criado_por=request.user,
                atualizado_por=request.user, campos_personalizados=self._personalizados(criacao=True),
            )  # fmt: skip
            r.participantes.set({e.pk: e for e in participantes}.values())
            self._confirmacao(r, marcada.tarefa_confirmacao if marcada else None, request.user)
            registar("reuniao_angariacao.criado", modulo=self.modulo, objeto=r, request=request,
                     dados={"oportunidade": op.referencia})  # fmt: skip
        return Response(self.get_serializer(self.recarregar(r)).data, status=status.HTTP_201_CREATED)

    def _confirmacao(self, r, tarefa, u):
        """Fase F: tarefa «Confirmar reunião» no turno anterior (reaproveita a do contacto que a marcou)."""
        op = r.oportunidade
        t = sincronizar_confirmacao(tarefa, nome=op.entidade.nome_completo if op.entidade_id else op.referencia,
                                    inicio=r.data, origem_modulo="oportunidades", origem_id=op.pk,
                                    responsavel=op.responsavel, u=u)  # fmt: skip
        if t is not None and r.tarefa_confirmacao_id != t.pk:
            # Só a ligação: não muda a versão que o ecrã tem (o histórico da tarefa guarda as mudanças).
            ReuniaoAngariacao.objects.filter(pk=r.pk).update(tarefa_confirmacao=t)
            r.tarefa_confirmacao = t

    def update(self, request, *args, **kwargs):
        resposta = super().update(request, *args, **kwargs)
        if resposta.status_code == 200 and "data" in request.data:
            r = self.recarregar(ReuniaoAngariacao.objects.get(pk=kwargs["pk"]))
            self._confirmacao(r, r.tarefa_confirmacao, request.user)
            resposta.data = self.get_serializer(self.recarregar(r)).data
        return resposta

    @action(detail=False, methods=["get"])
    def opcoes(self, request):
        """Listas para o formulário: só os serviços disponíveis (D-60 e) e os CMI do imóvel da oportunidade."""
        from apps.angariacoes.models import Angariacao

        op = Oportunidade.objects.filter(pk=request.query_params.get("oportunidade") or 0).first()
        if op and not pode_no_registo(request.user, "oportunidades", Operacao.CONSULTAR, op,
                                      campo_partilhas="partilhada_com"):  # fmt: skip
            op = None  # sem acesso à oportunidade: não revela os CMI do imóvel
        cmis = filtrar(request.user, "angariacoes", Operacao.CONSULTAR,
                       Angariacao.objects.ativos().filter(imovel_id__in=imoveis_possiveis(op)),
                       campo_partilhas="partilhada_com").select_related("imovel")  # fmt: skip
        return Response({
            "servicos": opcoes_lista("servicos_angariacao"),
            "regimes": opcoes_lista("regimes_cmi"),
            "resultados": opcoes_lista("resultados_reuniao"),
            "objecoes": list(Objecao.objects.ativos().filter(ativo=True).values("id", "objecao")),
            "angariacoes": [{"id": a.pk, "nome": f"{a.referencia} · {a.imovel.referencia}"} for a in cmis],
            # D-80: para o ecrã explicar porque a lista está vazia.
            "oportunidade_tem_imovel": bool(op and op.imovel_id),
        })  # fmt: skip

    def destroy(self, request, *args, **kwargs):
        raise serializers.ValidationError({"detail": "As reuniões não se apagam: registe o resultado ou corrija-a."})
