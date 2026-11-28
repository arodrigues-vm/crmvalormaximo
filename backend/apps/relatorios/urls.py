from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import ModeloRelatorioViewSet, catalogo_view, exportar, gerar

router = DefaultRouter()
router.register("relatorios/modelos", ModeloRelatorioViewSet, basename="modelo-relatorio")
urlpatterns = [
    path("relatorios/catalogo/", catalogo_view, name="relatorios-catalogo"),
    path("relatorios/gerar/", gerar, name="relatorios-gerar"),
    path("relatorios/exportar/", exportar, name="relatorios-exportar"),
    *router.urls,
]
