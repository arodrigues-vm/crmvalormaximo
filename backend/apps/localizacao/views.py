import re

from django.db.models import Max
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.decorators import api_view, parser_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from apps.contas.models import Operacao
from apps.contas.permissoes import pode
from apps.core.auditoria import registar

from .ctt import ErroCtt, importar, ruas_do_codigo, sem_acentos, texto_do_ficheiro
from .models import CodigoPostal, Concelho, Distrito, Freguesia

MAX_CODIGOS = 20


@api_view(["GET"])
def distritos(request):
    return Response(list(Distrito.objects.values("id", "codigo", "nome", "regiao_autonoma")))


@extend_schema(parameters=[OpenApiParameter("distrito", int), OpenApiParameter("pesquisa", str)])
@api_view(["GET"])
def concelhos(request):
    """Por distrito, ou pesquisa por nome (insensível a acentos) em todo o país."""
    p = request.query_params
    if p.get("distrito"):
        qs = Concelho.objects.filter(distrito_id=p["distrito"])
    elif (p.get("pesquisa") or "").strip():
        qs = Concelho.objects.filter(nome__unaccent__icontains=p["pesquisa"].strip())[:30]
    else:
        return Response([])
    return Response(
        [
            {"id": c.id, "codigo": c.codigo, "nome": c.nome, "distrito": c.distrito.nome}
            for c in qs.select_related("distrito")
        ]
    )


@extend_schema(parameters=[OpenApiParameter("concelho", int), OpenApiParameter("pesquisa", str)])
@api_view(["GET"])
def freguesias(request):
    """Por concelho, ou pesquisa por nome (insensível a acentos) em todo o país."""
    p = request.query_params
    qs = Freguesia.objects.select_related("concelho__distrito").filter(ativa=True)
    if p.get("concelho"):
        qs = qs.filter(concelho_id=p["concelho"])
    elif (p.get("pesquisa") or "").strip():
        qs = qs.filter(nome__unaccent__icontains=p["pesquisa"].strip())[:30]
    else:
        return Response([])
    return Response(
        [
            {
                "id": f.id,
                "codigo": f.codigo,
                "nome": f.nome,
                "concelho": f.concelho.nome,
                "distrito": f.concelho.distrito.nome,
            }  # fmt: skip
            for f in qs
        ]
    )


def _codigo_postal_json(c: CodigoPostal, rua: str, ruas: list[str]) -> dict:
    return {
        "codigo": c.codigo,
        "designacao": c.designacao,
        "localidade": c.localidade,
        # A rua só vem preenchida quando é certa: escolhida na lista ou a única do código (D-84).
        "rua": rua,
        "arruamentos": " · ".join(ruas[:8]) + (" …" if len(ruas) > 8 else ""),
        "concelho": {"id": c.concelho_id, "nome": c.concelho.nome},
        "distrito": {"id": c.concelho.distrito_id, "nome": c.concelho.distrito.nome},
    }


@extend_schema(parameters=[OpenApiParameter("pesquisa", str)])
@api_view(["GET"])
def codigos_postais(request):
    """Pesquisa (D-82): pelo início do código («4000», «4000-12») ou por palavras (localidade, rua), sem acentos."""
    termo = (request.query_params.get("pesquisa") or "").strip()
    qs = CodigoPostal.objects.select_related("concelho__distrito")
    palavras: list[str] = []
    if re.fullmatch(r"\d{4}(-\d{0,3})?|\d{5,7}", termo):
        digitos = termo.replace("-", "")
        prefixo = digitos[:4] + ("-" + digitos[4:] if len(digitos) > 4 else "")
        qs = qs.filter(codigo__startswith=prefixo)
        uma_linha_por_rua = len(digitos) == 7  # código completo: escolhe-se a rua
    elif len(termo) >= 3:
        palavras = [p for p in sem_acentos(termo).split() if len(p) >= 3] or [sem_acentos(termo)]
        for palavra in palavras[:5]:
            qs = qs.filter(pesquisa__contains=palavra)
        uma_linha_por_rua = True
    else:
        return Response([])
    certos, outros = [], []  # certos: uma rua com todas as palavras procuradas
    for c in qs.order_by("codigo")[: MAX_CODIGOS * 10 if palavras else MAX_CODIGOS]:
        ruas = ruas_do_codigo(c.arruamentos)
        if not uma_linha_por_rua or len(ruas) <= 1:
            rua = ruas[0] if len(ruas) == 1 else ""
            completa = not palavras or all(p in sem_acentos(f"{rua} {c.localidade} {c.designacao}") for p in palavras)
            (certos if completa else outros).append(_codigo_postal_json(c, rua, ruas))
            continue
        # Pesquisa pela rua: só as ruas com as palavras que não são da localidade (se nenhuma tiver, todas).
        local = sem_acentos(f"{c.localidade} {c.designacao}")
        da_rua = [p for p in palavras if p not in local]
        escolhidas = [r for r in ruas if all(p in sem_acentos(r) for p in da_rua)]
        if escolhidas:
            certos += [_codigo_postal_json(c, r, ruas) for r in escolhidas]
        else:
            outros += [_codigo_postal_json(c, r, ruas) for r in ruas]
        if len(certos) >= MAX_CODIGOS:
            break
    itens = certos + outros
    return Response(itens[:MAX_CODIGOS])


@api_view(["GET", "POST"])
@parser_classes([MultiPartParser])
def codigos_postais_importacao(request):
    """Estado da lista de códigos postais (GET) e importação do ficheiro dos CTT pelo Administrador (POST)."""
    if request.method == "POST":
        if not pode(request.user, "configuracoes", Operacao.ADMINISTRAR):
            raise PermissionDenied("Só o Administrador pode importar os códigos postais.")
        f = request.FILES.get("ficheiro")
        if f is None:
            raise serializers.ValidationError({"ficheiro": "Escolha o ficheiro todos_cp.zip dos CTT."})
        try:
            r = importar(texto_do_ficheiro(f.name, f.read()))
        except ErroCtt as e:
            raise serializers.ValidationError({"ficheiro": str(e)}) from None
        registar("localizacao.codigos_postais_importados", modulo="configuracoes", request=request,
                 descricao=f.name, dados=r)  # fmt: skip
    return Response(
        {
            "total": CodigoPostal.objects.count(),
            "importado_em": CodigoPostal.objects.aggregate(m=Max("importado_em"))["m"],
            "pode_importar": pode(request.user, "configuracoes", Operacao.ADMINISTRAR),
        }
    )
