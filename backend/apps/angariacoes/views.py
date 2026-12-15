import json
from datetime import date, timedelta

from django.db import transaction
from django.db.models import Prefetch, Q
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.configuracao.campos import opcoes_lista
from apps.configuracao.models import parametro
from apps.contas.models import Operacao
from apps.contas.permissoes import pode_no_registo
from apps.core.auditoria import registar
from apps.core.vistas import RegistoViewSet
from apps.imoveis.views import entidades_visiveis
from apps.relatorios.relatorio_proprietario import DESTAQUES, EXTENSOES, QUADROS, SECCOES, apresentacao_padrao

from .models import ESTADOS, Angariacao, CorrecaoMaterial, Interveniente, Renovacao, calcular_fim
from .serializers import (
    AngariacaoListaSerializer,
    AngariacaoSerializer,
    CorrigirSerializer,
    EnviarRelatorioSerializer,
    LigacaoRelatorioSerializer,
    RelatorioProprietarioSerializer,
    RenovarSerializer,
    SituacaoSerializer,
)
from .servicos import conflitos, descrever_conflitos, filtro_estado, hoje

ORDENACOES = {"recentes": "-criado_em", "fim": "data_fim_vigente", "referencia": "id"}
NOMES_CAMPOS = {"data_inicio": "Data de início", "prazo_meses": "Prazo"}


class AngariacaoViewSet(RegistoViewSet):
    # D-68: quadro pelo status manual (o estado do contrato é calculado e não se arrasta).
    campo_quadro = "status"
    lista_quadro = "status_angariacao"
    modulo = "angariacoes"
    modelo = Angariacao
    nome_registo = "angariacao"
    operacoes_extra = {
        **RegistoViewSet.operacoes_extra,
        "renovar": Operacao.EDITAR,
        "editar_renovacao": Operacao.EDITAR,
        # D-28: correção excecional e reabertura por quem pode editar o CMI (com motivo e registo).
        "corrigir": Operacao.EDITAR,
        "situacao": Operacao.EDITAR,
        # D-70: relatório para os proprietários (PDF), como a ficha do imóvel: exige poder exportar o CMI.
        "relatorio_proprietario": Operacao.EXPORTAR,
        "relatorio_proprietario_dados": Operacao.EXPORTAR,
        "relatorio_proprietario_impresso": Operacao.EXPORTAR,
        # D-72: histórico, ligação de consulta e envio por email.
        "relatorio_proprietario_historico": Operacao.EXPORTAR,
        "relatorio_proprietario_envio": Operacao.EXPORTAR,
        "relatorio_proprietario_enviar": Operacao.EXPORTAR,
        "relatorio_proprietario_ligacoes": Operacao.EXPORTAR,
        "relatorio_proprietario_ligacao": Operacao.EXPORTAR,
    }
    campos_auditados = [
        "imovel_id", "numero_contrato", "operacao_id", "regime_id", "data_inicio", "prazo_meses",
        "data_fim", "data_fim_vigente", "situacao", "modalidade_remuneracao", "valor_remuneracao", "base_contratual",
        "valor_minimo_remuneracao", "taxa_iva", "remuneracao_inclui_iva", "momento_pagamento_id", "sinal_valor",
        "prioridade_id", "comercializacao_prevista_id", "valor_acm", "valor_vendido", "observacoes_angariacao",
        "sinal_unidade", "condicoes_pagamento", "responsavel_id",
        "observacoes",
    ]  # fmt: skip

    def get_serializer_class(self):
        return AngariacaoListaSerializer if self.action == "list" else AngariacaoSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["entidades_visiveis"] = entidades_visiveis(self.request.user)
        return ctx

    def base_queryset(self):
        return Angariacao.objects.select_related(
            "status",
            "imovel__tipo",
            "imovel__tipologia",
            "operacao",
            "regime",
            "responsavel",
            "momento_pagamento",
            "prioridade",
            "comercializacao_prevista",
        ).prefetch_related(
            "renovacoes__criado_por",
            Prefetch("intervenientes", queryset=Interveniente.objects.select_related("entidade", "papel")),
        )

    def filtros(self, qs):
        p = self.request.query_params
        termo = (p.get("pesquisa") or "").strip()
        if termo:
            qs = qs.filter(
                Q(referencia__iexact=termo)
                | Q(numero_contrato__icontains=termo)
                | Q(imovel__referencia__iexact=termo)
                | Q(imovel__localidade__unaccent__icontains=termo)
                | Q(intervenientes__entidade__nome_completo__unaccent__icontains=termo)
            ).distinct()
        if p.get("estado"):
            qs = filtro_estado(qs, p["estado"])
        for parametro_, campo in (
            ("imovel", "imovel_id"),
            ("regime", "regime_id"),
            ("operacao", "operacao_id"),
            ("status", "status_id"),
        ):
            if p.get(parametro_):
                qs = qs.filter(**{campo: p[parametro_]})
        return qs.order_by(ORDENACOES.get(p.get("ordenar", "recentes"), "-criado_em"), "-id")

    @extend_schema(
        parameters=[
            OpenApiParameter("pesquisa", str),
            OpenApiParameter(
                "estado",
                str,
                enum=["por_assinar", "vigentes", "a_expirar", "expiradas", "concluidas", "canceladas"],
            ),
            OpenApiParameter("imovel", int),
            OpenApiParameter("regime", int),
            OpenApiParameter("operacao", int),
            OpenApiParameter("ordenar", str, enum=list(ORDENACOES)),
        ]
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        # O imóvel tem de estar acessível ao utilizador.
        from apps.contas.permissoes import filtrar
        from apps.imoveis.models import Imovel

        imovel_id = request.data.get("imovel")
        visiveis = filtrar(
            request.user, "imoveis", Operacao.CONSULTAR, Imovel.objects.ativos(), campo_partilhas="partilhada_com"
        )
        if imovel_id and not visiveis.filter(pk=imovel_id).exists():
            raise serializers.ValidationError({"imovel": "Imóvel inexistente ou sem acesso."})
        return super().create(request, *args, **kwargs)

    @action(detail=False, methods=["get"])
    def opcoes(self, request):
        return Response(
            {
                "operacoes": opcoes_lista("operacoes"),
                "regimes": opcoes_lista("regimes_cmi"),
                "momentos_pagamento": opcoes_lista("momentos_pagamento_comissao"),
                "prioridades": opcoes_lista("prioridades"),
                "status": opcoes_lista("status_angariacao"),
                "comercializacao_prevista": opcoes_lista("comercializacao_prevista"),
                "papeis": opcoes_lista("papeis_interveniente_cmi"),
                "modalidades": [{"valor": v, "nome": n} for v, n in Angariacao.Modalidade.choices],
                "modalidades_por_operacao": {k: sorted(v) for k, v in Angariacao.MODALIDADES_POR_OPERACAO.items()},
                "formas_renovacao": [{"valor": v, "nome": n} for v, n in Renovacao.Forma.choices],
                "situacoes": [{"valor": v, "nome": n} for v, n in Angariacao.Situacao.choices],
                "estados": ESTADOS,
                "seccoes_relatorio": [{"id": i + 1, "chave": k, "nome": n} for i, (k, n) in enumerate(SECCOES.items())],
                # D-73: quadros do Resumo, cores (lista configurável), apresentação inicial e extensões.
                "quadros_relatorio": [{"chave": k, "nome": n} for k, n in QUADROS.items()],
                "destaques_relatorio": [{"chave": k, "nome": n} for k, n in DESTAQUES.items()],
                "cores_relatorio": opcoes_lista("cores_relatorio"),
                "apresentacao_relatorio": apresentacao_padrao(),
                "extensoes_relatorio": [{"valor": k, "nome": n} for k, n in EXTENSOES.items()],
                "alertas_dias": parametro("cmi_alertas_dias"),
                "taxa_iva_omissao": parametro("cmi_taxa_iva_omissao"),
                **self.permissoes_gerais(request),
            }
        )

    # Renovação -----------------------------------------------------------------------

    @extend_schema(request=RenovarSerializer)
    @action(detail=True, methods=["post"])
    def renovar(self, request, pk=None):
        s = RenovarSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        with transaction.atomic():
            cmi = Angariacao.objects.select_for_update().get(pk=self.get_object().pk)
            if not cmi.assinado:
                raise serializers.ValidationError({"detail": "Só é possível renovar um CMI assinado."})
            if cmi.situacao != Angariacao.Situacao.EM_CURSO:
                raise serializers.ValidationError({"detail": "Só é possível renovar um CMI em curso."})
            if d["data_inicio"] <= cmi.data_fim_vigente:
                raise serializers.ValidationError(
                    {
                        "data_inicio": "A renovação tem de começar depois do fim do ciclo atual "
                        f"({cmi.data_fim_vigente:%d/%m/%Y})."
                    }
                )
            fim = calcular_fim(d["data_inicio"], d["prazo_meses"])
            choques = conflitos(cmi, d["data_inicio"], fim)
            if choques:
                raise serializers.ValidationError(
                    {"data_inicio": f"Sobrepõe-se a contrato(s) exclusivo(s): {descrever_conflitos(choques)}."}
                )
            ciclo = cmi.renovacoes.count() + 2
            r = Renovacao.objects.create(angariacao=cmi, ciclo=ciclo, criado_por=request.user, **d)
            cmi.recalcular_datas()
            cmi.atualizado_por = request.user
            cmi.save()
            registar(
                "angariacao.renovada",
                modulo=self.modulo,
                objeto=cmi,
                request=request,
                dados={"ciclo": ciclo, "inicio": str(r.data_inicio), "fim": str(r.data_fim), "forma": r.forma},
            )
        return Response(self.get_serializer(self.recarregar(cmi)).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=RenovarSerializer)
    @action(detail=True, methods=["patch"], url_path=r"renovacoes/(?P<renovacao_id>\d+)")
    def editar_renovacao(self, request, pk=None, renovacao_id=None):
        """Corrige uma renovação (D-42). Mantém as regras: começa depois do ciclo anterior, não colide com o
        ciclo seguinte nem com contratos exclusivos; recalcula a data fim de contrato; fica auditada."""
        s = RenovarSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        with transaction.atomic():
            cmi = Angariacao.objects.select_for_update().get(pk=self.get_object().pk)
            r = cmi.renovacoes.filter(pk=renovacao_id).first()
            if r is None:
                return Response(status=status.HTTP_404_NOT_FOUND)
            antes = {"forma": r.forma, "inicio": str(r.data_inicio), "prazo": r.prazo_meses, "obs": r.observacoes}
            for k, v in d.items():
                setattr(r, k, v)
            anterior = cmi.renovacoes.filter(ciclo=r.ciclo - 1).first()
            fim_anterior = anterior.data_fim if anterior else cmi.data_fim
            if fim_anterior and r.data_inicio <= fim_anterior:
                raise serializers.ValidationError(
                    {"data_inicio": f"Tem de começar depois do fim do ciclo anterior ({fim_anterior:%d/%m/%Y})."}
                )
            fim = calcular_fim(r.data_inicio, r.prazo_meses)
            seguinte = cmi.renovacoes.filter(ciclo=r.ciclo + 1).first()
            if seguinte and fim >= seguinte.data_inicio:
                raise serializers.ValidationError(
                    {"prazo_meses": f"Sobrepõe-se ao ciclo seguinte (começa a {seguinte.data_inicio:%d/%m/%Y})."}
                )
            choques = conflitos(cmi, r.data_inicio, fim)
            if choques:
                raise serializers.ValidationError(
                    {"data_inicio": f"Sobrepõe-se a contrato(s) exclusivo(s): {descrever_conflitos(choques)}."}
                )
            r.save()
            cmi.recalcular_datas()
            cmi.atualizado_por = request.user
            cmi.save()
            depois = {"forma": r.forma, "inicio": str(r.data_inicio), "prazo": r.prazo_meses, "obs": r.observacoes}
            registar("angariacao.renovacao_alterada", modulo=self.modulo, objeto=cmi, request=request,
                     dados={"ciclo": r.ciclo, "antes": antes, "depois": depois})  # fmt: skip
        return Response(self.get_serializer(self.recarregar(cmi)).data)

    # Correção material ----------------------------------------------------------------

    @extend_schema(request=CorrigirSerializer)
    @action(detail=True, methods=["post"])
    def corrigir(self, request, pk=None):
        """Correção excecional de um erro de registo nos dados contratuais (não é uma alteração
        do contrato). Exige permissão de edição do CMI, motivo e evidência; fica auditada (D-28)."""
        s = CorrigirSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        campo = d["campo"]
        try:
            novo = int(d["valor"]) if campo == "prazo_meses" else date.fromisoformat(d["valor"])
        except ValueError as e:
            raise serializers.ValidationError({"valor": "Valor inválido."}) from e
        if campo == "prazo_meses" and not 1 <= novo <= 120:
            raise serializers.ValidationError({"valor": "O prazo tem de estar entre 1 e 120 meses."})
        with transaction.atomic():
            cmi = Angariacao.objects.select_for_update().get(pk=self.get_object().pk)
            if not cmi.assinado:
                raise serializers.ValidationError(
                    {"detail": "Antes da assinatura, altere os dados pela edição normal."}
                )
            anterior = getattr(cmi, campo)
            if anterior == novo:
                raise serializers.ValidationError({"valor": "O valor é igual ao atual."})
            setattr(cmi, campo, novo)
            fim_inicial = calcular_fim(cmi.data_inicio, cmi.prazo_meses)
            primeira = cmi.renovacoes.order_by("ciclo").first()
            if primeira and fim_inicial >= primeira.data_inicio:
                raise serializers.ValidationError(
                    {
                        "valor": f"Com esta correção, o ciclo inicial ultrapassaria o início da 1.ª renovação "
                        f"({primeira.data_inicio:%d/%m/%Y})."
                    }  # fmt: skip
                )
            cmi.recalcular_datas()
            choques = conflitos(cmi, cmi.data_inicio, cmi.data_fim_vigente)
            if choques:
                raise serializers.ValidationError(
                    {"valor": f"Sobrepõe-se a contrato(s) exclusivo(s): {descrever_conflitos(choques)}."}
                )
            cmi.atualizado_por = request.user
            cmi.save()
            CorrecaoMaterial.objects.create(
                angariacao=cmi,
                campo=campo,
                valor_anterior=str(anterior),
                valor_novo=str(novo),
                motivo=d["motivo"],
                evidencia=d["evidencia"],
                criado_por=request.user,
            )
            registar(
                "angariacao.correcao_material",
                modulo=self.modulo,
                objeto=cmi,
                request=request,
                dados={"campo": campo, "antes": str(anterior), "depois": str(novo), "motivo": d["motivo"]},
            )
        return Response(self.get_serializer(self.recarregar(cmi)).data)

    # Situação (concluir, cancelar, reabrir) -----------------------------------------------

    @extend_schema(request=RelatorioProprietarioSerializer, responses={(200, "application/pdf"): OpenApiTypes.BINARY})
    @action(detail=True, methods=["post"], url_path="relatorio-proprietario")
    def relatorio_proprietario(self, request, pk=None):
        """Relatório para os proprietários em PDF simples (D-70): período, secções e mensagem escolhidos pelo
        consultor. Os interessados nunca aparecem com contactos. Nada é gravado; fica na auditoria."""
        from django.http import HttpResponse

        from apps.relatorios.relatorio_proprietario import gerar

        cmi, rel, v = self._relatorio(request, request.data)
        conteudo = gerar(rel)
        self._auditar_relatorio(request, cmi, rel, "pdf", v)
        r = HttpResponse(conteudo, content_type="application/pdf")
        r["Content-Disposition"] = f'attachment; filename="relatorio-{cmi.referencia}-{rel.ate:%Y%m%d}.pdf"'
        r["Cache-Control"] = "no-store"
        return r

    @extend_schema(parameters=[OpenApiParameter("de", str), OpenApiParameter("ate", str),
                               OpenApiParameter("nomes", str)])  # fmt: skip
    @action(detail=True, methods=["get"], url_path="relatorio-proprietario/dados")
    def relatorio_proprietario_dados(self, request, pk=None):
        """Dados do relatório para o ecrã (D-71): números, gráficos e listas, já calculados no servidor."""
        from apps.relatorios.relatorio_proprietario import SECCOES, para_json

        p = request.query_params
        entrada = {"de": p.get("de") or None, "ate": p.get("ate") or None, "seccoes": list(SECCOES),
                   "nomes": p.get("nomes") or "completo"}  # fmt: skip
        if p.get("apresentacao"):
            try:
                entrada["apresentacao"] = json.loads(p["apresentacao"])
            except ValueError as e:
                raise serializers.ValidationError({"apresentacao": "Apresentação inválida."}) from e
        _, rel, _ = self._relatorio(request, entrada)
        r = Response(para_json(rel))
        r["Cache-Control"] = "no-store"
        return r

    @extend_schema(request=RelatorioProprietarioSerializer)
    @action(detail=True, methods=["post"], url_path="relatorio-proprietario/impresso")
    def relatorio_proprietario_impresso(self, request, pk=None):
        """Regista na auditoria que o relatório foi impresso / guardado em PDF a partir do ecrã (D-71)."""
        cmi, rel, v = self._relatorio(request, request.data)
        self._auditar_relatorio(request, cmi, rel, "ecra", v)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def _relatorio(self, request, entrada):
        from apps.relatorios.relatorio_proprietario import dados

        cmi = self.get_object()
        if not pode_no_registo(request.user, self.modulo, Operacao.EXPORTAR, cmi, campo_partilhas="partilhada_com"):
            raise PermissionDenied("Não tem permissão para gerar o relatório desta angariação.")
        s = RelatorioProprietarioSerializer(data=entrada)
        s.is_valid(raise_exception=True)
        v = s.validated_data
        de = v.get("de") or cmi.data_inicio or timezone.localtime(cmi.criado_em).date()
        ate = v.get("ate") or timezone.localdate()
        if ate < de:
            raise serializers.ValidationError({"ate": "A data final tem de ser igual ou posterior à inicial."})
        if (ate - de).days > 3660:
            raise serializers.ValidationError({"de": "O período não pode ter mais de 10 anos."})
        rel = dados(cmi, de, ate, v["seccoes"], v.get("mensagem", ""), anonimo=v.get("nomes") == "anonimo",
                    apresentacao=v.get("apresentacao"))  # fmt: skip
        return cmi, rel, v

    def _auditar_relatorio(self, request, cmi, rel, forma, v):
        from .models import RelatorioEnviado
        from .relatorio_envio import registar_historico

        registar("angariacao.relatorio_proprietario", modulo=self.modulo, objeto=cmi, request=request,
                 dados={"de": str(rel.de), "ate": str(rel.ate), "seccoes": rel.seccoes, "forma": forma})  # fmt: skip
        registar_historico(cmi, request.user, RelatorioEnviado.Forma.PDF if forma == "pdf" else
                           RelatorioEnviado.Forma.IMPRESSO, de=rel.de, ate=rel.ate, seccoes=rel.seccoes,
                           nomes=v.get("nomes", "completo"), mensagem=rel.mensagem,
                           apresentacao=rel.apresentacao)  # fmt: skip

    # D-72: histórico, ligação de consulta e envio por email ------------------------------

    def _cmi_exportavel(self, request):
        cmi = self.get_object()
        if not pode_no_registo(request.user, self.modulo, Operacao.EXPORTAR, cmi, campo_partilhas="partilhada_com"):
            raise PermissionDenied("Não tem permissão para o relatório desta angariação.")
        return cmi

    @action(detail=True, methods=["get"], url_path="relatorio-proprietario/historico")
    def relatorio_proprietario_historico(self, request, pk=None):
        """Relatórios já impressos, descarregados ou enviados, e as ligações de consulta (D-72)."""
        from .relatorio_envio import historico_json, ligacao_json

        cmi = self._cmi_exportavel(request)
        hist = cmi.relatorios_enviados.select_related("criado_por").prefetch_related("envios__destinatarios")
        ligs = cmi.ligacoes_relatorio.select_related("criado_por", "angariacao")
        return Response({"historico": [historico_json(h) for h in hist[:200]],
                         "ligacoes": [ligacao_json(x) for x in ligs]})  # fmt: skip

    @action(detail=True, methods=["get"], url_path="relatorio-proprietario/envio")
    def relatorio_proprietario_envio(self, request, pk=None):
        """O que é preciso para enviar por email: proprietários com email, remetentes e o texto proposto."""
        from apps.comunicacao import fornecedor as forn
        from apps.comunicacao.models import Remetente
        from apps.contas.permissoes import pode

        from .relatorio_envio import TEXTO_EMAIL, proprietarios_com_email

        cmi = self._cmi_exportavel(request)
        u = request.user
        return Response({
            "pode_enviar": pode(u, "comunicacao", Operacao.CRIAR),
            "destinatarios": proprietarios_com_email(cmi),
            "remetentes": [{"valor": str(r.pk), "nome": str(r)}
                           for r in Remetente.objects.filter(ativo=True) if r.pode_usar(u)],
            "assunto": f"{parametro('relatorio_titulo')} do seu imóvel ({cmi.imovel.referencia})",
            "texto": TEXTO_EMAIL,
            "modo": forn.modo(),
        })  # fmt: skip

    @extend_schema(request=EnviarRelatorioSerializer)
    @action(detail=True, methods=["post"], url_path="relatorio-proprietario/enviar")
    def relatorio_proprietario_enviar(self, request, pk=None):
        """Envia o relatório por email aos proprietários escolhidos (ação expressa, D-72): mensagem, ligação de
        consulta e PDF simples em anexo. Usa o módulo Comunicação (limites, estados e registos)."""
        from apps.comunicacao.servicos import Conflito
        from apps.contas.permissoes import pode

        from .relatorio_envio import enviar_email

        if not pode(request.user, "comunicacao", Operacao.CRIAR):
            raise PermissionDenied("Não tem permissão para enviar emails (módulo Comunicação).")
        s = EnviarRelatorioSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        cmi, rel, v = self._relatorio(request, request.data)
        v = {**s.validated_data, "de_efetivo": rel.de, "ate_efetivo": rel.ate}
        try:
            resultado = enviar_email(cmi, request.user, v, request=request)
        except Conflito as e:
            return Response({"detail": e.mensagem, "codigo": e.codigo, **e.dados}, status=status.HTTP_409_CONFLICT)
        return Response(resultado, status=status.HTTP_201_CREATED)

    @extend_schema(request=LigacaoRelatorioSerializer)
    @action(detail=True, methods=["post"], url_path="relatorio-proprietario/ligacoes")
    def relatorio_proprietario_ligacoes(self, request, pk=None):
        """Cria uma ligação de consulta para os proprietários (D-72)."""
        from .relatorio_envio import criar_ligacao, ligacao_json

        cmi = self._cmi_exportavel(request)
        s = LigacaoRelatorioSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        v = s.validated_data
        lig = criar_ligacao(cmi, request.user, de=v.get("de"), seccoes=v["seccoes"], nomes=v["nomes"],
                            mensagem=v.get("mensagem", ""), apresentacao=v.get("apresentacao"),
                            request=request)  # fmt: skip
        return Response(ligacao_json(lig), status=status.HTTP_201_CREATED)

    @extend_schema(request=LigacaoRelatorioSerializer)
    @action(detail=True, methods=["patch"], url_path=r"relatorio-proprietario/ligacoes/(?P<ligacao_id>\d+)")
    def relatorio_proprietario_ligacao(self, request, pk=None, ligacao_id=None):
        """Corrige a configuração de uma ligação, desliga-a ou volta a ligá-la (D-42; fica no histórico)."""
        from .relatorio_envio import ligacao_json

        cmi = self._cmi_exportavel(request)
        lig = cmi.ligacoes_relatorio.filter(pk=ligacao_id).first()
        if lig is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        s = LigacaoRelatorioSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        v = s.validated_data
        antes = ligacao_json(lig)
        for campo in ("de", "seccoes", "nomes", "mensagem", "apresentacao"):
            if campo in v:
                setattr(lig, campo, v[campo])
        if "ativa" in v and v["ativa"] != lig.ativa:
            lig.ativa = v["ativa"]
            lig.desligada_em, lig.desligada_por = (None, None) if lig.ativa else (timezone.now(), request.user)
        lig.save()
        depois = ligacao_json(lig)
        registar("angariacao.relatorio_ligacao_alterada", modulo=self.modulo, objeto=cmi, request=request,
                 dados={"ligacao": lig.pk, "antes": {k: str(antes[k]) for k in ("de", "seccoes", "nomes", "ativa")},
                        "depois": {k: str(depois[k]) for k in ("de", "seccoes", "nomes", "ativa")}})  # fmt: skip
        return Response(depois)

    @extend_schema(request=SituacaoSerializer)
    @action(detail=True, methods=["post"])
    def situacao(self, request, pk=None):
        s = SituacaoSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        nova = s.validated_data["situacao"]
        with transaction.atomic():
            cmi = Angariacao.objects.select_for_update().get(pk=self.get_object().pk)
            if cmi.situacao == nova:
                raise serializers.ValidationError({"situacao": "O CMI já está nesta situação."})
            if nova == Angariacao.Situacao.EM_CURSO:
                # Reabrir (D-28): permissão de edição (já verificada) e sem criar sobreposições.
                if cmi.data_inicio and cmi.data_fim_vigente:
                    choques = conflitos(cmi, cmi.data_inicio, cmi.data_fim_vigente)
                    if choques:
                        raise serializers.ValidationError(
                            {"situacao": f"Sobrepõe-se a contrato(s) exclusivo(s): {descrever_conflitos(choques)}."}
                        )
            antes = cmi.situacao
            cmi.situacao = nova
            cmi.situacao_motivo = s.validated_data["motivo"]
            cmi.atualizado_por = request.user
            cmi.save()
            registar(
                "angariacao.situacao",
                modulo=self.modulo,
                objeto=cmi,
                request=request,
                dados={"de": antes, "para": nova, "motivo": cmi.situacao_motivo},
            )
        return Response(self.get_serializer(self.recarregar(cmi)).data)


def proximo_inicio(cmi: Angariacao):
    return cmi.data_fim_vigente + timedelta(days=1) if cmi.data_fim_vigente else hoje()
