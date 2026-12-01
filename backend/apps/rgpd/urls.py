from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("rgpd/regras", views.RegraViewSet, basename="rgpd-regra")
urlpatterns = [
    path("rgpd/entidades/<int:pk>/exportar/", views.exportar, name="rgpd-exportar"),
    path("rgpd/entidades/<int:pk>/anonimizacao/", views.anonimizacao, name="rgpd-anonimizacao"),
    path("rgpd/relatorio/", views.relatorio, name="rgpd-relatorio"),
    *router.urls,
]
