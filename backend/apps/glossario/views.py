from django.db.models import Q
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.configuracao.campos import opcoes_lista
from apps.core.vistas import RegistoViewSet

from .models import Termo
from .serializers import TermoSerializer


class TermoViewSet(RegistoViewSet):
    """Glossário: ordenado por Termo; pesquisa no termo e na descrição (sem acentos)."""

    modulo = "glossario"
    modelo = Termo
    nome_registo = "termo"
    serializer_class = TermoSerializer
    campos_auditados = ["termo", "categoria_id", "descricao", "observacoes", "responsavel_id"]

    def base_queryset(self):
        return Termo.objects.select_related("categoria", "responsavel")

    def filtros(self, qs):
        p = self.request.query_params
        termo = (p.get("pesquisa") or "").strip()
        if termo:
            palavras = Q()
            for palavra in termo.split()[:5]:
                palavras &= Q(termo__unaccent__icontains=palavra) | Q(descricao__unaccent__icontains=palavra)
            qs = qs.filter(Q(referencia__iexact=termo) | palavras)
        if p.get("categoria"):
            qs = qs.filter(categoria_id=p["categoria"])
        letra = (p.get("letra") or "").strip()[:1]
        if letra:
            qs = qs.filter(termo__unaccent__istartswith=letra)
        return qs.order_by("termo", "id")

    @extend_schema(parameters=[OpenApiParameter(n, str) for n in ("pesquisa", "categoria", "letra")])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @action(detail=False, methods=["get"])
    def opcoes(self, request):
        return Response({"categorias": opcoes_lista("categorias_glossario"), **self.permissoes_gerais(request)})
