from django.http import HttpResponse
from django.utils import timezone
from django.utils.text import slugify
from rest_framework import serializers

from apps.configuracao.personalizados import ECRAS
from apps.core.auditoria import registar

from . import catalogo
from .ficheiros import GERADORES, TIPOS


def validar_formato(f):
    if f not in GERADORES:
        raise serializers.ValidationError({"formato": "Escolha xlsx, csv ou pdf."})
    return f


def descrever(u, ecra, d) -> str:
    partes = [ECRAS[ecra][2]]
    p = d["filtros"].get("periodo")
    if p:
        partes.append(f"{catalogo.colunas(ecra)[p['campo']].nome}: {p['de'] or '…'} a {p['ate'] or '…'}")
    if d["filtros"].get("listas") or d["filtros"].get("responsaveis"):
        partes.append("com filtros")
    partes.append(f"gerado por {u.nome} em {timezone.localtime():%d/%m/%Y %H:%M}")
    return " · ".join(partes)


def ficheiro(u, ecra, definicao, formato, titulo, request, qs=None, origem="relatorio"):
    """Revalida as permissões (exportar), gera em memória e regista a exportação na auditoria."""
    from apps.contas.models import Operacao

    d, cols, consulta = catalogo.consultar(u, ecra, definicao, Operacao.EXPORTAR, qs=qs)
    total = consulta.count()
    if total > catalogo.MAX_LINHAS:
        raise serializers.ValidationError(
            {"detail": f"São {total} registos; o máximo por exportação é {catalogo.MAX_LINHAS}. Use mais filtros."}
        )
    dados = catalogo.linhas(cols, consulta, catalogo.MAX_LINHAS)
    tot = catalogo.totais(cols, dados)
    titulo = (titulo or f"Relatório de {ECRAS[ecra][2]}").strip()[:120]
    conteudo = GERADORES[formato](titulo, cols, dados, tot, descrever(u, ecra, d))
    registar("relatorio.exportado", modulo=catalogo.modulo_de(ecra), request=request,
             dados={"ecra": ecra, "formato": formato, "origem": origem, "registos": len(dados), **d})  # fmt: skip
    nome = f"{slugify(titulo) or 'relatorio'}-{timezone.localdate():%Y%m%d}.{formato}"
    r = HttpResponse(conteudo, content_type=TIPOS[formato])
    r["Content-Disposition"] = f'attachment; filename="{nome}"'
    r["Cache-Control"] = "no-store"
    return r
