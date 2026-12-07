from django.urls import path
from rest_framework.routers import DefaultRouter

from .publico import FotografiaPublicaView, RelatorioPublicoView
from .views import AngariacaoViewSet

router = DefaultRouter()
router.register("angariacoes", AngariacaoViewSet, basename="angariacao")
urlpatterns = [
    path("publico/relatorio/<str:codigo>/", RelatorioPublicoView.as_view(), name="relatorio-publico"),
    path("publico/relatorio/<str:codigo>/fotografia/", FotografiaPublicaView.as_view(), name="relatorio-publico-foto"),
    *router.urls,
]
