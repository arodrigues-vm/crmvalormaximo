"""Página pública do relatório para os proprietários (D-72): só de leitura, sem entrar no CRM.

O código da ligação é aleatório e longo. Qualquer código inválido, desligado ou de um contrato que já não está em
vigor recebe a mesma resposta (404), sem dizer porquê. Os dados são os do dia, com as regras do relatório (D-70):
nunca contactos dos interessados.
"""

from django.db.models import F
from django.http import FileResponse, Http404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import LigacaoRelatorio

INDISPONIVEL = "Esta ligação já não está disponível. Peça uma nova ao seu consultor."


def _ligacao(codigo) -> LigacaoRelatorio:
    lig = (
        LigacaoRelatorio.objects.select_related("angariacao__imovel", "angariacao__responsavel")
        .filter(codigo=codigo)
        .first()
    )
    if lig is None or not lig.disponivel(timezone.localdate()):
        raise Http404(INDISPONIVEL)
    return lig


def _cabecalhos(r):
    r["Cache-Control"] = "no-store"
    r["X-Robots-Tag"] = "noindex, nofollow"
    r["Referrer-Policy"] = "no-referrer"
    return r


class RelatorioPublicoView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "relatorio_publico"

    @extend_schema(summary="Relatório público para os proprietários (D-72)", responses=None)
    def get(self, request, codigo):
        from apps.relatorios.relatorio_proprietario import dados, para_json

        lig = _ligacao(codigo)
        cmi = lig.angariacao
        hoje = timezone.localdate()
        de = lig.de or cmi.data_inicio or timezone.localtime(cmi.criado_em).date()
        ate = max(de, hoje)
        rel = dados(cmi, de, ate, lig.seccoes, lig.mensagem, anonimo=lig.nomes == "anonimo",
                    apresentacao=lig.apresentacao or None)  # fmt: skip
        LigacaoRelatorio.objects.filter(pk=lig.pk).update(acessos=F("acessos") + 1, ultimo_acesso=timezone.now())
        corpo = para_json(rel)
        corpo["mensagem"] = rel.mensagem
        return _cabecalhos(Response(corpo))


class FotografiaPublicaView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "relatorio_publico"

    @extend_schema(summary="Fotografia do imóvel no relatório público (D-72)", responses=None)
    def get(self, request, codigo):
        im = _ligacao(codigo).angariacao.imovel
        if not im.fotografia_miniatura:
            raise Http404
        r = FileResponse(im.fotografia_miniatura.open("rb"), content_type="image/webp")
        return _cabecalhos(r)
