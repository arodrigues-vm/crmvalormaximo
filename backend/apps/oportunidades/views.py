from django.db import transaction
from django.db.models import Q
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.configuracao.campos import opcoes_lista
from apps.configuracao.models import ValorLista
from apps.contas.models import Operacao
from apps.contas.permissoes import filtrar, pode
from apps.core.auditoria import registar
from apps.core.vistas import RegistoViewSet
from apps.imoveis.models import Imovel, Proprietario
from apps.imoveis.views import entidades_visiveis

from .models import Oportunidade
from .serializers import (
    CAMPOS_QUALIFICACAO,
    LISTAS_QUALIFICACAO,
    ConverterSerializer,
    OportunidadeListaSerializer,
    OportunidadeSerializer,
)


def imoveis_visiveis(utilizador) -> set[int]:
    qs = filtrar(utilizador, "imoveis", Operacao.CONSULTAR, Imovel.objects.ativos(), campo_partilhas="partilhada_com")
    return set(qs.values_list("pk", flat=True))


class OportunidadeViewSet(RegistoViewSet):
    campo_quadro = "estado"
    lista_quadro = "estados_oportunidade"
    modulo = "oportunidades"
    modelo = Oportunidade
    nome_registo = "oportunidade"
    operacoes_extra = {
        **RegistoViewSet.operacoes_extra,
        "converter": Operacao.EDITAR,
        "compradores_compativeis": Operacao.CONSULTAR,
    }
    campos_auditados = [
        "entidade_id", "imovel_id", "tipo_imovel_id", "tipologia_id", "codigo_postal", "localidade", "concelho_id",
        "freguesia_id", "descricao_imovel", "url_anuncio",
        "operacao_id", "estado_id", "origem_id", "preco_pretendido", "responsavel_id", "observacoes",
        *[f"{c}_id" if c in LISTAS_QUALIFICACAO else c for c in CAMPOS_QUALIFICACAO],
    ]  # fmt: skip

    def get_serializer_class(self):
        return OportunidadeListaSerializer if self.action == "list" else OportunidadeSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["entidades_visiveis"] = entidades_visiveis(self.request.user)
        ctx["imoveis_visiveis"] = imoveis_visiveis(self.request.user)
        return ctx

    def base_queryset(self):
        if getattr(self, "action", None) == "list":  # a lista mostra poucos campos (F5-02)
            return Oportunidade.objects.select_related(
                "entidade", "imovel__tipo", "imovel__tipologia", "tipo_imovel", "tipologia", "operacao", "estado",
                "origem", "responsavel",
            )  # fmt: skip
        return Oportunidade.objects.select_related(
            "entidade", "imovel__tipo", "imovel__tipologia", "tipo_imovel", "tipologia", "operacao", "estado",
            "origem", "responsavel", "angariacao_gerada", "concelho__distrito", "freguesia__concelho__distrito",
            *LISTAS_QUALIFICACAO,
        )  # fmt: skip

    def filtros(self, qs):
        p = self.request.query_params
        termo = (p.get("pesquisa") or "").strip()
        if termo:
            qs = qs.filter(
                Q(referencia__iexact=termo)
                | Q(entidade__nome_completo__unaccent__icontains=termo)
                | Q(localidade__unaccent__icontains=termo)
                | Q(concelho__nome__unaccent__icontains=termo)
                | Q(codigo_postal__startswith=termo)
                | Q(descricao_imovel__unaccent__icontains=termo)
                | Q(imovel__referencia__iexact=termo)
            )
        if p.get("estado"):
            qs = qs.filter(estado_id=p["estado"])
        if p.get("categoria"):
            qs = qs.filter(estado__categoria=p["categoria"])
        if p.get("entidade"):
            qs = qs.filter(entidade_id=p["entidade"])
        if p.get("sem_contacto"):
            # «Leads por contactar» do Dashboard (D-56): abertas sem contacto nos últimos N dias.
            from apps.painel.servicos import oportunidades_por_contactar

            qs = qs.filter(pk__in=oportunidades_por_contactar(self.request.user)[0].values("pk"))
        return qs.order_by("-criado_em", "-id")

    @extend_schema(
        parameters=[OpenApiParameter(n, str) for n in ("pesquisa", "estado", "categoria", "entidade", "sem_contacto")]
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @action(detail=False, methods=["get"])
    def opcoes(self, request):
        return Response(
            {
                "estados": opcoes_lista("estados_oportunidade"),
                "operacoes": opcoes_lista("operacoes"),
                "origens": opcoes_lista("origens_contacto"),
                "tipos_imovel": opcoes_lista("tipos_imovel"),
                "tipologias": opcoes_lista("tipologias"),
                "tipos_interacao": opcoes_lista("tipos_interacao"),
                **{chave: opcoes_lista(chave) for chave in set(LISTAS_QUALIFICACAO.values())},
                **self.permissoes_gerais(request),
            }
        )

    @action(detail=True, methods=["get"], url_path="compradores-compativeis")
    def compradores_compativeis(self, request, pk=None):
        """Procuras ativas (compradores/arrendatários) compatíveis com o imóvel da oportunidade (D-83)."""
        from apps.apoio_angariacao.reativa import compradores_para_oportunidade

        if not pode(request.user, "procuras", Operacao.CONSULTAR):
            return Response([])
        return Response(compradores_para_oportunidade(self.get_object(), request.user))

    @extend_schema(request=ConverterSerializer)
    @action(detail=True, methods=["post"])
    def converter(self, request, pk=None):
        """Passagem expressa e auditada a Imóvel. D-35: a oportunidade só cria o IMÓVEL; o CMI cria-se
        depois, a partir do imóvel (atualizado). Não altera o estado da oportunidade."""
        from apps.angariacoes.models import Angariacao, Interveniente

        s = ConverterSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        criar_cmi = s.validated_data["criar_cmi"]
        if criar_cmi:
            raise serializers.ValidationError(
                {"criar_cmi": "As angariações (CMI) criam-se a partir da ficha do imóvel."}
            )
        u = request.user
        with transaction.atomic():
            o = Oportunidade.objects.select_for_update().get(pk=self.get_object().pk)
            if criar_cmi and o.angariacao_gerada_id:
                return Response(
                    {
                        "detail": f"Esta oportunidade já deu origem ao CMI {o.angariacao_gerada.referencia}.",
                        "codigo": "ja_convertida",
                    },  # fmt: skip
                    status=status.HTTP_409_CONFLICT,
                )
            if o.imovel_id:
                return Response(
                    {"detail": "Esta oportunidade já tem imóvel: abra-o para o atualizar e criar o CMI.",
                     "codigo": "ja_tem_imovel", "imovel": o.imovel_id},
                    status=status.HTTP_409_CONFLICT,
                )  # fmt: skip
            if not pode(u, "imoveis", Operacao.CRIAR):
                raise PermissionDenied("Não tem permissão para criar imóveis.")
            if criar_cmi and not pode(u, "angariacoes", Operacao.CRIAR):
                raise PermissionDenied("Não tem permissão para criar angariações.")
            criado = None
            if o.imovel_id is None:
                if not (o.operacao or o.tipo_imovel or o.localidade or o.concelho_id or o.descricao_imovel):
                    raise serializers.ValidationError(
                        {"detail": "Descreva o imóvel (tipo, localidade ou descrição) antes de o criar."}
                    )
                criado = Imovel.objects.create(
                    tipo=o.tipo_imovel,
                    tipologia=o.tipologia,
                    localidade=o.localidade,
                    codigo_postal=o.codigo_postal,
                    concelho=o.concelho or (o.freguesia.concelho if o.freguesia_id else None),
                    freguesia=o.freguesia,
                    operacao=o.operacao,
                    preco=o.preco_pretendido,
                    descricao=o.descricao_imovel,
                    status=ValorLista.objects.filter(lista__chave="status_imovel", categoria="ativo", ativo=True)
                    .order_by("ordem")
                    .first(),
                    responsavel=o.responsavel,
                    criado_por=u,
                    atualizado_por=u,
                )
                Proprietario.objects.create(imovel=criado, entidade=o.entidade)
                o.imovel = criado
            cmi = None
            if criar_cmi:
                cmi = Angariacao.objects.create(
                    imovel=o.imovel,
                    operacao=o.operacao or o.imovel.operacao,
                    responsavel=o.responsavel,
                    criado_por=u,
                    atualizado_por=u,
                )
                papel = ValorLista.objects.filter(
                    lista__chave="papeis_interveniente_cmi", nome="Proprietário", ativo=True
                ).first()
                for ordem, p in enumerate(o.imovel.proprietarios.all()):
                    Interveniente.objects.create(
                        angariacao=cmi, entidade_id=p.entidade_id, papel=papel, quota=p.quota, ordem=ordem
                    )
                o.angariacao_gerada = cmi
            o.atualizado_por = u
            o.save()
            registar(
                "oportunidade.convertida",
                modulo=self.modulo,
                objeto=o,
                request=request,
                dados={
                    "imovel_criado": criado.pk if criado else None,
                    "imovel": o.imovel_id,
                    "cmi": cmi.pk if cmi else None,
                },  # fmt: skip
            )
        return Response(
            {
                "imovel": o.imovel_id,
                "imovel_referencia": o.imovel.referencia,
                "imovel_criado": criado is not None,
                "angariacao": cmi.pk if cmi else None,
                "angariacao_referencia": cmi.referencia if cmi else None,
            }
        )
