from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("automacoes", views.AutomacaoViewSet, basename="automacao")
urlpatterns = [
    path("notificacoes/", views.lista, name="notificacoes"),
    path("notificacoes/<int:pk>/lida/", views.marcar_lida, name="notificacao-lida"),
    path("notificacoes/todas-lidas/", views.marcar_todas, name="notificacoes-todas-lidas"),
    path("notificacoes/preferencias/", views.preferencias, name="notificacoes-preferencias"),
    path("notificacoes/configuracao/", views.configuracao_view, name="notificacoes-configuracao"),
    path("notificacoes/push/chave/", views.chave_push, name="push-chave"),
    path("notificacoes/push/aparelhos/", views.subscrever, name="push-subscrever"),
    path("notificacoes/push/aparelhos/<int:pk>/", views.remover_aparelho, name="push-remover"),
    path("notificacoes/teste/", views.testar, name="notificacoes-teste"),
    *router.urls,
]
