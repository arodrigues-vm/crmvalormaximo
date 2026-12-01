"""API da importação (F5-01). Só quem tem o módulo «importacao» (por omissão, o Administrador); cada registo é ainda
criado com as permissões do módulo de destino."""

import csv
import io

from django.db import transaction
from django.http import HttpResponse
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.contas.models import Operacao
from apps.contas.permissoes import filtrar, pode
from apps.core.auditoria import registar

from . import leitura, servicos
from .destinos import CONFIG, catalogo
from .models import DESTINOS, Linha, Lote, ModeloMapeamento

MODULO = "importacao"


class LoteSerializer(serializers.ModelSerializer):
    destino_nome = serializers.CharField(source="get_destino_display", read_only=True)
    estado_nome = serializers.CharField(source="get_estado_display", read_only=True)
    responsavel_nome = serializers.CharField(source="responsavel.nome", read_only=True)

    class Meta:
        model = Lote
        fields = ["id", "referencia", "destino", "destino_nome", "nome_ficheiro", "folhas", "folha", "origem_descricao",
                  "cabecalhos", "mapeamento", "fixos", "filtros", "estado", "estado_nome", "total_linhas", "resumo",
                  "dados_limpos_em", "responsavel_nome", "criado_em", "versao"]  # fmt: skip
        read_only_fields = fields


class LinhaSerializer(serializers.ModelSerializer):
    estado_nome = serializers.CharField(source="get_estado_display", read_only=True)

    class Meta:
        model = Linha
        fields = ["id", "numero", "dados", "chave_externa", "estado", "estado_nome", "erros", "avisos", "duplicados",
                  "decisao", "existente_id", "registo_id", "registo_referencia"]  # fmt: skip


class ModeloSerializer(serializers.ModelSerializer):
    class Meta:
        model = ModeloMapeamento
        fields = ["id", "nome", "destino", "mapeamento", "fixos"]


def _exigir(u, op=Operacao.CONSULTAR):
    if not pode(u, MODULO, op):
        raise PermissionDenied("Sem acesso à importação de dados.")


class LoteViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def _qs(self):
        _exigir(self.request.user)
        return filtrar(self.request.user, MODULO, Operacao.CONSULTAR, Lote.objects.ativos()).select_related(
            "responsavel")  # fmt: skip

    def _lote(self, pk, editar=True) -> Lote:
        lote = self._qs().filter(pk=pk).first()
        if lote is None:
            from rest_framework.exceptions import NotFound

            raise NotFound("Lote inexistente ou sem acesso.")
        if editar:
            _exigir(self.request.user, Operacao.CRIAR)
        return lote

    def list(self, request):
        return Response(LoteSerializer(self._qs()[:200], many=True).data)

    def retrieve(self, request, pk=None):
        lote = self._lote(pk, editar=False)
        amostra = list(lote.linhas.order_by("numero").values_list("dados", flat=True)[:5])
        return Response({**LoteSerializer(lote).data, "amostra": amostra, "campos": catalogo(lote.destino),
                         "progresso": servicos.progresso(lote)})  # fmt: skip

    @extend_schema(summary="Carregar um ficheiro (Excel ou CSV) para um lote novo")
    def create(self, request):
        _exigir(request.user, Operacao.CRIAR)
        destino = request.data.get("destino")
        if destino not in CONFIG:
            raise serializers.ValidationError({"destino": "Escolha o destino (Entidades, Imóveis…)."})
        if not pode(request.user, destino, Operacao.CRIAR):
            raise PermissionDenied("Não pode criar registos nesse módulo.")
        f = request.FILES.get("ficheiro")
        if f is None:
            raise serializers.ValidationError({"ficheiro": "Escolha o ficheiro."})
        if f.size > leitura.MAX_BYTES:
            raise serializers.ValidationError({"ficheiro": "O ficheiro tem mais de 20 MB. Divida-o em partes."})
        tabela = leitura.ler(f.name, f.read(), request.data.get("folha") or None)
        lote = servicos.criar_lote(request.user, destino, f.name, tabela, request.data.get("origem_descricao", ""))
        registar("importacao.lote_criado", modulo=MODULO, objeto=lote, request=request,
                 dados={"destino": destino, "linhas": lote.total_linhas, "ficheiro": f.name})  # fmt: skip
        return Response(LoteSerializer(lote).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        """Mapeamento, valores fixos, filtros, origem (e trocar de folha, enviando de novo o ficheiro)."""
        lote = self._lote(pk)
        if lote.estado not in (Lote.Estado.CARREGADO, Lote.Estado.EM_REVISAO):
            raise serializers.ValidationError({"detail": "Este lote já não se pode alterar."})
        d = request.data
        with transaction.atomic():
            if "ficheiro" in request.FILES and d.get("folha"):
                f = request.FILES["ficheiro"]
                servicos.trocar_folha(lote, leitura.ler(f.name, f.read(), d["folha"]))
            if "origem_descricao" in d:
                lote.origem_descricao = str(d["origem_descricao"])[:200]
            if any(k in d for k in ("mapeamento", "fixos", "filtros")):
                lote.mapeamento = servicos.validar_configuracao(
                    lote, d.get("mapeamento", lote.mapeamento), d.get("fixos", lote.fixos),
                    d.get("filtros", lote.filtros))  # fmt: skip
                lote.fixos = {k: str(v) for k, v in (d.get("fixos", lote.fixos) or {}).items() if str(v).strip()}
                lote.filtros = d.get("filtros", lote.filtros) or {}
                lote.atualizado_por = request.user
                servicos.reiniciar(lote)
            else:
                lote.save()
        return self.retrieve(request, pk)

    @action(detail=True, methods=["post"])
    def validar(self, request, pk=None):
        """Ensaia o próximo bloco de linhas (o ecrã chama até `validadas == total`)."""
        lote = self._lote(pk)
        return Response(servicos.validar_bloco(lote, request.user))

    @action(detail=True, methods=["get"])
    def linhas(self, request, pk=None):
        lote = self._lote(pk, editar=False)
        qs = lote.linhas.order_by("numero")
        if request.query_params.get("estado"):
            qs = qs.filter(estado__in=request.query_params["estado"].split(","))
        try:
            pagina = max(int(request.query_params.get("pagina", 1)), 1)
        except ValueError:
            pagina = 1
        total = qs.count()
        itens = qs[(pagina - 1) * 50 : pagina * 50]
        return Response({"count": total, "pagina": pagina, "results": LinhaSerializer(itens, many=True).data})

    @action(detail=True, methods=["post"])
    def decidir(self, request, pk=None):
        """Decisão para uma linha (`linha`) ou para todos os duplicados por decidir (`todas`)."""
        lote = self._lote(pk)
        if lote.estado != Lote.Estado.EM_REVISAO:
            raise serializers.ValidationError({"detail": "Este lote já não está em revisão."})
        decisao = request.data.get("decisao")
        if request.data.get("todas"):
            if decisao not in (Linha.Decisao.CRIAR, Linha.Decisao.IGNORAR):
                raise serializers.ValidationError({"decisao": "Para todas de uma vez: criar ou ignorar."})
            n = lote.linhas.filter(estado=Linha.Estado.DUPLICADO, decisao="").update(decisao=decisao)
            return Response({"alteradas": n, **servicos.progresso(lote)})
        lin = lote.linhas.filter(numero=request.data.get("linha")).first()
        if lin is None:
            raise serializers.ValidationError({"linha": "Linha inexistente."})
        servicos.decidir(lin, decisao, request.data.get("existente_id"))
        return Response(LinhaSerializer(lin).data)

    @action(detail=True, methods=["post"])
    def executar(self, request, pk=None):
        """Importa o próximo bloco. A primeira chamada exige `confirmar: true` (ação expressa)."""
        lote = self._lote(pk)
        if lote.estado == Lote.Estado.EM_REVISAO and not request.data.get("confirmar"):
            raise serializers.ValidationError({"confirmar": "Confirme a importação."})
        inicio = lote.estado == Lote.Estado.EM_REVISAO
        p = servicos.executar_bloco(lote, request.user)
        if inicio:
            registar("importacao.lote_confirmado", modulo=MODULO, objeto=lote, request=request)
        if p["estado"] == Lote.Estado.CONCLUIDO:
            registar("importacao.lote_concluido", modulo=MODULO, objeto=lote, request=request, dados=p["resumo"])
        return Response(p)

    @action(detail=True, methods=["post"])
    def cancelar(self, request, pk=None):
        lote = self._lote(pk)
        if lote.estado not in (Lote.Estado.CARREGADO, Lote.Estado.EM_REVISAO):
            raise serializers.ValidationError({"detail": "Só se cancela antes de confirmar a importação."})
        lote.estado = Lote.Estado.CANCELADO
        lote.atualizado_por = request.user
        lote.save()
        registar("importacao.lote_cancelado", modulo=MODULO, objeto=lote, request=request)
        return Response(LoteSerializer(lote).data)

    @action(detail=True, methods=["post"])
    def limpar(self, request, pk=None):
        """Apaga os dados brutos das linhas de um lote concluído ou cancelado (ficam os resultados)."""
        lote = self._lote(pk)
        if lote.estado not in (Lote.Estado.CONCLUIDO, Lote.Estado.CANCELADO):
            raise serializers.ValidationError({"detail": "Só depois de concluído ou cancelado."})
        servicos.limpar_dados(lote)
        registar("importacao.dados_limpos", modulo=MODULO, objeto=lote, request=request)
        return Response(LoteSerializer(lote).data)

    @action(detail=True, methods=["get"])
    def relatorio(self, request, pk=None):
        """Relatório CSV: uma linha por linha do ficheiro, com o resultado, o registo e os erros."""
        lote = self._lote(pk, editar=False)
        saida = io.StringIO()
        w = csv.writer(saida, delimiter=";")
        w.writerow(["Linha", "Resultado", "Registo", "Id externo", "Decisão", "Erros e avisos"])
        for lin in lote.linhas.order_by("numero"):
            decisao = lin.get_decisao_display() if lin.decisao else ""
            w.writerow([lin.numero, lin.get_estado_display(), lin.registo_referencia, lin.chave_externa, decisao,
                        " | ".join(lin.erros + lin.avisos)])  # fmt: skip
        r = HttpResponse("﻿" + saida.getvalue(), content_type="text/csv; charset=utf-8")
        r["Content-Disposition"] = f'attachment; filename="{lote.referencia}-relatorio.csv"'
        return r

    @action(detail=False, methods=["get"])
    def destinos(self, request):
        _exigir(request.user)
        return Response([{"valor": k, "nome": n, "pode": pode(request.user, k, Operacao.CRIAR)} for k, n in DESTINOS])


class ModeloViewSet(viewsets.ModelViewSet):
    """Mapeamentos guardados para reutilizar (por nome de coluna)."""

    serializer_class = ModeloSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None
    http_method_names = ["get", "post", "delete"]

    def get_queryset(self):
        _exigir(self.request.user)
        qs = ModeloMapeamento.objects.all()
        if self.request.query_params.get("destino"):
            qs = qs.filter(destino=self.request.query_params["destino"])
        return qs

    def perform_create(self, s):
        _exigir(self.request.user, Operacao.CRIAR)
        validos = {c["campo"] for c in catalogo(s.validated_data["destino"])}
        if any(v not in validos for v in s.validated_data["mapeamento"].values() if v):
            raise serializers.ValidationError({"mapeamento": "Campos inválidos."})
        m = s.save(criado_por=self.request.user)
        registar("importacao.modelo_criado", modulo=MODULO, objeto=m, request=self.request)

    def perform_destroy(self, m):
        _exigir(self.request.user, Operacao.CRIAR)
        registar("importacao.modelo_apagado", modulo=MODULO, objeto=m, request=self.request)
        m.delete()
