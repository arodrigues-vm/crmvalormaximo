from django.db import transaction
from django.db.models import Q
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.angariacoes.models import Angariacao
from apps.configuracao.campos import opcoes_lista
from apps.configuracao.models import ValorLista
from apps.contas.models import Ambito, Operacao
from apps.contas.permissoes import ambito_efetivo
from apps.core.auditoria import registar
from apps.core.vistas import RegistoViewSet
from apps.imoveis.views import entidades_visiveis
from apps.propostas.models import Proposta
from apps.propostas.serializers import descricao_imovel
from apps.visitas.servicos import nome_responsavel

from .models import Transacao
from .serializers import (
    MudarEstadoSerializer,
    TransacaoListaSerializer,
    TransacaoSerializer,
    descricao_cmi,
    propostas_visiveis,
)
from .servicos import (
    aplicar_efeitos,
    comissao_ativa,
    diferencas_proposta,
    efeitos_a_desfazer,
    efeitos_propostos,
    validar_mudanca,
)

SEM_ACESSO = "Entidade a que não tem acesso"


def cmis_do_imovel(imovel_id) -> list[dict]:
    """CMI do imóvel, para a escolha expressa na transação."""
    if not imovel_id:
        return []
    return [
        {
            "id": c.pk,
            "descricao": descricao_cmi(c),
            "em_curso": c.situacao == Angariacao.Situacao.EM_CURSO,
            "operacao": c.operacao_id,
        }
        for c in Angariacao.objects.ativos().filter(imovel_id=imovel_id).order_by("-criado_em")
    ]


class TransacaoViewSet(RegistoViewSet):
    campo_quadro = "estado"
    lista_quadro = "estados_transacao"
    # D-68: no quadro, mover abre «Mudar estado» (datas e efeitos a confirmar); nunca grava o estado diretamente.
    quadro_acao = "mudar_estado"
    modulo = "transacoes"
    modelo = Transacao
    nome_registo = "transacao"
    operacoes_extra = {
        **RegistoViewSet.operacoes_extra,
        "previa": Operacao.CONSULTAR,
        "efeitos": Operacao.CONSULTAR,
        "cmis": Operacao.CONSULTAR,
        "documentos": Operacao.CONSULTAR,
        "mudar_estado": Operacao.EDITAR,
        "diferencas_proposta": Operacao.CONSULTAR,
        "atualizar_da_proposta": Operacao.EDITAR,
        "antes_de_eliminar": Operacao.CONSULTAR,
    }
    campos_auditados = [
        "angariacao_id", "operacao_id", "estado_id", "valor", "sinal_valor", "sinal_unidade", "data_cpcv_prevista",
        "data_cpcv", "data_escritura_prevista", "data_escritura", "responsavel_id", "observacoes",
    ]  # fmt: skip

    def get_serializer_class(self):
        return TransacaoListaSerializer if self.action == "list" else TransacaoSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["entidades_visiveis"] = entidades_visiveis(self.request.user)
        return ctx

    def base_queryset(self):
        return Transacao.objects.select_related(
            "entidade", "imovel__tipo", "imovel__tipologia", "estado", "operacao", "responsavel", "proposta",
            "angariacao", "agente_comprador__agencia", "agente_imovel__agencia", "consultor_comprador",
            "consultor_imovel",
        )  # fmt: skip

    def filtros(self, qs):
        p = self.request.query_params
        termo = (p.get("pesquisa") or "").strip()
        if termo:
            qs = qs.filter(
                Q(referencia__iexact=termo)
                | Q(entidade__nome_completo__unaccent__icontains=termo)
                | Q(cliente_nome__unaccent__icontains=termo)
                | Q(imovel__referencia__icontains=termo)
                | Q(imovel__localidade__unaccent__icontains=termo)
                | Q(imovel_descricao__unaccent__icontains=termo)
                | Q(proposta__referencia__iexact=termo)
            )
        for parametro, campo in (
            ("estado", "estado_id"), ("entidade", "entidade_id"), ("imovel", "imovel_id"), ("proposta", "proposta_id"),
            ("angariacao", "angariacao_id"),
        ):  # fmt: skip
            if p.get(parametro):
                qs = qs.filter(**{campo: p[parametro]})
        if p.get("categoria") == "em_curso":
            qs = qs.exclude(estado__categoria__in=("concluida", "cancelada"))
        elif p.get("categoria"):
            qs = qs.filter(estado__categoria=p["categoria"])
        return qs.order_by("-criado_em", "-id")

    @extend_schema(
        parameters=[
            OpenApiParameter(n, str)
            for n in ("pesquisa", "estado", "categoria", "entidade", "imovel", "proposta", "angariacao")
        ]
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        """D-89: eliminar (para a lixeira) exige motivo; com comissão ativa não se elimina; as alterações feitas ao
        imóvel/CMI ao concluir só se desfazem se o utilizador as confirmar."""
        motivo = (request.data.get("motivo") or "").strip() if isinstance(request.data, dict) else ""
        if not motivo:
            raise serializers.ValidationError({"motivo": "Indique o motivo para eliminar a transação."})
        with transaction.atomic():
            t = Transacao.objects.select_for_update().get(pk=self.get_object().pk)
            comissao = comissao_ativa(t)
            if comissao:
                raise serializers.ValidationError(
                    {"detail": f"A transação tem a comissão {comissao.referencia}: elimine-a primeiro."}
                )
            escolhidos = request.data.get("efeitos") or []
            aplicar_efeitos(t, "preparacao", escolhidos, request.user, request=request, propostos=efeitos_a_desfazer(t))
            t.enviar_para_lixeira(request.user)
            registar(
                "transacao.lixeira", modulo=self.modulo, objeto=t, request=request,
                dados={"motivo": motivo, "efeitos": escolhidos},
            )  # fmt: skip
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get"], url_path="antes-de-eliminar")
    def antes_de_eliminar(self, request, pk=None):
        """D-89: o que o utilizador tem de saber antes de eliminar (comissão que impede; alterações a desfazer)."""
        t = self.get_object()
        c = comissao_ativa(t)
        return Response({"comissao": c.referencia if c else None, "efeitos": efeitos_a_desfazer(t)})

    @action(detail=False, methods=["get"])
    def opcoes(self, request):
        return Response(
            {
                "estados": opcoes_lista("estados_transacao"),
                "operacoes": opcoes_lista("operacoes"),
                "papeis": opcoes_lista("papeis_participante"),
                "unidades": [{"valor": v, "nome": n} for v, n in Transacao.Unidade.choices],
                "tipos_interacao": opcoes_lista("tipos_interacao"),
                **self.permissoes_gerais(request),
            }
        )

    @extend_schema(parameters=[OpenApiParameter("proposta", int, required=True)])
    @action(detail=False, methods=["get"])
    def previa(self, request):
        """«Gerar Transação» (Q12/AT-09): dados pré-preenchidos a partir de uma proposta aceite. NÃO grava nada."""
        if ambito_efetivo(request.user, self.modulo, Operacao.CRIAR) == Ambito.NENHUM:
            raise PermissionDenied("Não tem permissão para criar transações.")
        try:
            p = (
                propostas_visiveis(request.user)
                .select_related("entidade", "imovel__tipo", "imovel__tipologia", "imovel__operacao", "estado")
                .get(pk=int(request.query_params.get("proposta", 0)))
            )
        except (Proposta.DoesNotExist, ValueError):
            return Response({"detail": "Proposta inexistente ou sem acesso."}, status=status.HTTP_404_NOT_FOUND)
        existente = Transacao.objects.ativos().filter(proposta=p).first()
        if existente:
            return Response(
                {"detail": f"Esta proposta já deu origem à transação {existente.referencia}.", "codigo": "ja_existe",
                 "transacao": existente.pk},
                status=status.HTTP_409_CONFLICT,
            )  # fmt: skip
        if not p.estado or p.estado.categoria != "aceite":
            return Response(
                {"detail": "Só uma proposta aceite pode gerar uma transação.", "codigo": "nao_aceite"},
                status=status.HTTP_409_CONFLICT,
            )
        ultima = p.ultima_ronda
        visiveis = entidades_visiveis(request.user)
        cmis = cmis_do_imovel(p.imovel_id)
        em_curso = [c for c in cmis if c["em_curso"]]
        return Response(
            {
                "proposta": p.pk,
                "proposta_referencia": p.referencia,
                "imovel": p.imovel_id,
                "imovel_descricao_completa": descricao_imovel(p),
                "entidade": p.entidade_id,
                "entidade_nome": (p.entidade.nome_completo if p.entidade_id in visiveis else SEM_ACESSO)
                if p.entidade_id
                else p.cliente_nome,
                "responsavel_imovel_nome": nome_responsavel(p.consultor_imovel, p.agente_imovel),
                "responsavel_comprador_nome": nome_responsavel(p.consultor_comprador, p.agente_comprador),
                "cmis": cmis,
                # Sugestão: o único CMI em curso. A escolha continua a ser expressa (o utilizador confirma).
                "cmi_sugerido": em_curso[0]["id"] if len(em_curso) == 1 else None,
                "operacao": (p.imovel.operacao_id if p.imovel_id else None),
                "valor": None if ultima is None else str(ultima.valor),
                "sinal_valor": None if ultima is None or ultima.sinal_valor is None else str(ultima.sinal_valor),
                "sinal_unidade": ultima.sinal_unidade if ultima else "",
                "data_cpcv_prevista": ultima.data_cpcv if ultima else None,
                "data_escritura_prevista": ultima.data_escritura if ultima else None,
                "participantes": [
                    {
                        "entidade": x.entidade_id,
                        "nome": x.entidade.nome_completo if x.entidade_id in visiveis else SEM_ACESSO,
                        "papel": x.papel_id,
                        "quota": None if x.quota is None else str(x.quota),
                    }
                    for x in p.participantes.select_related("entidade")
                ],
            }
        )

    @action(detail=True, methods=["get"])
    def documentos(self, request, pk=None):
        """Lista de verificação dos documentos do negócio (D-50): por tipo, as ligações registadas ou «em falta».
        Só os tipos que se aplicam à operação (venda / arrendamento)."""
        from apps.configuracao.models import ValorLista

        t = self.get_object()
        ligacoes = self._ligacoes(t)
        categoria = "arrendamento" if t.arrendamento else "venda"
        tipos = ValorLista.objects.filter(
            lista__chave="tipos_documento_transacao", ativo=True, categoria__in=("ambos", categoria)
        ).order_by("ordem", "id")
        return Response(
            [
                {"tipo": v.pk, "nome": v.nome, "ligacoes": [x for x in ligacoes if x["tipo_documento"] == v.pk]}
                for v in tipos
            ]
        )

    @action(detail=True, methods=["get"])
    def cmis(self, request, pk=None):
        """CMI do imóvel da transação (para mudar a escolha enquanto não estiver concluída)."""
        return Response(cmis_do_imovel(self.get_object().imovel_id))

    @extend_schema(parameters=[OpenApiParameter("estado", int, required=True)])
    @action(detail=True, methods=["get"])
    def efeitos(self, request, pk=None):
        """Efeitos que se propõem para a mudança para o estado indicado (nada é alterado)."""
        t = self.get_object()
        nova = ValorLista.objects.filter(
            lista__chave="estados_transacao", pk=request.query_params.get("estado")
        ).first()
        if nova is None:
            return Response({"detail": "Estado inválido."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(efeitos_propostos(t, nova.categoria, request.user))

    @action(detail=True, methods=["get"], url_path="diferencas-proposta")
    def diferencas_proposta(self, request, pk=None):
        """D-88: o que mudou na proposta de origem depois de a transação ser gerada (nada é alterado)."""
        return Response(diferencas_proposta(self.get_object()))

    @action(detail=True, methods=["post"], url_path="atualizar-da-proposta")
    def atualizar_da_proposta(self, request, pk=None):
        """D-88: aplica à transação só os dados da proposta que o utilizador confirmou."""
        escolhidos = request.data.get("campos") or []
        with transaction.atomic():
            t = Transacao.objects.select_for_update().get(pk=self.get_object().pk)
            difs = {x["chave"]: x for x in diferencas_proposta(t)}
            if not escolhidos or set(escolhidos) - set(difs):
                raise serializers.ValidationError(
                    {"campos": "Os dados já não são os mesmos. Recarregue a ficha e tente de novo."}
                )
            dados = {c: v for k in escolhidos for c, v in difs[k]["valores"].items()}
            s = self.get_serializer(t, data={**dados, "versao": t.versao}, partial=True)
            s.is_valid(raise_exception=True)
            antes = self._fotografia(t)
            t = s.save(atualizado_por=request.user)
            depois = self._fotografia(t)
            registar(
                "transacao.atualizada_da_proposta", modulo=self.modulo, objeto=t, request=request,
                dados={c: [antes[c], depois[c]] for c in self.campos_auditados if antes[c] != depois[c]},
            )  # fmt: skip
        return Response(self.get_serializer(self.recarregar(t)).data)

    @extend_schema(request=MudarEstadoSerializer)
    @action(detail=True, methods=["post"], url_path="mudar-estado")
    def mudar_estado(self, request, pk=None):
        """Muda o estado e aplica só os efeitos confirmados (F3-06). Tudo ou nada."""
        s = MudarEstadoSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        with transaction.atomic():
            t = Transacao.objects.select_for_update().get(pk=self.get_object().pk)
            if not d["estado"].ativo:
                raise serializers.ValidationError({"estado": "Estado desativado."})
            cat = validar_mudanca(t, d["estado"], d)
            antes = t.estado.nome if t.estado else None
            # As datas primeiro: as tarefas de pós-venda contam o prazo a partir da data da escritura.
            for c in ("data_cpcv", "data_escritura", "data_escritura_prevista"):
                if c in d:
                    setattr(t, c, d[c])
            aplicar_efeitos(t, cat, d["efeitos"], request.user, request=request)
            t.estado = d["estado"]
            t.motivo_estado = d.get("motivo", "")
            t.atualizado_por = request.user
            t.save()
            registar(
                "transacao.estado",
                modulo=self.modulo,
                objeto=t,
                request=request,
                dados={"de": antes, "para": t.estado.nome, "motivo": t.motivo_estado, "efeitos": d["efeitos"]},
            )
        return Response(self.get_serializer(self.recarregar(t)).data)
