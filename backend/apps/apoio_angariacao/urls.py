from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views
from .reunioes import ReuniaoViewSet

router = DefaultRouter()
router.register("angariacao/guioes", views.GuiaoViewSet, basename="guiao")
router.register("angariacao/objecoes", views.ObjecaoViewSet, basename="objecao")
router.register("angariacao/checklist", views.FaseChecklistViewSet, basename="fase-checklist")
router.register("angariacao/perguntas", views.PerguntaTreinoViewSet, basename="pergunta-treino")
router.register("angariacao/simulacoes", views.SimulacaoTreinoViewSet, basename="simulacao-treino")
router.register("angariacao/principios", views.PrincipioViewSet, basename="principio")
router.register("angariacao/contactos", views.RegistoContactoViewSet, basename="contacto-angariacao")
router.register("angariacao/sugestoes", views.SugestaoGuiaoViewSet, basename="sugestao-guiao")
router.register("angariacao/reunioes", ReuniaoViewSet, basename="reuniao-angariacao")
urlpatterns = [
    path("angariacao/opcoes/", views.opcoes, name="angariacao-opcoes"),
    path("angariacao/contactar/", views.contactar, name="angariacao-contactar"),
    path("angariacao/reativa/", views.reativa, name="angariacao-reativa"),
    path("angariacao/preco/<int:pk>/", views.preco, name="angariacao-preco"),
    path("angariacao/estatisticas/", views.estatisticas_angariacao, name="angariacao-estatisticas"),
    *router.urls,
]
