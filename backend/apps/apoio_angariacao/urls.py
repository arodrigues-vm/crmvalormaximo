from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("angariacao/guioes", views.GuiaoViewSet, basename="guiao")
router.register("angariacao/objecoes", views.ObjecaoViewSet, basename="objecao")
router.register("angariacao/checklist", views.FaseChecklistViewSet, basename="fase-checklist")
router.register("angariacao/perguntas", views.PerguntaTreinoViewSet, basename="pergunta-treino")
router.register("angariacao/simulacoes", views.SimulacaoTreinoViewSet, basename="simulacao-treino")
router.register("angariacao/principios", views.PrincipioViewSet, basename="principio")
urlpatterns = [path("angariacao/opcoes/", views.opcoes, name="angariacao-opcoes"), *router.urls]
