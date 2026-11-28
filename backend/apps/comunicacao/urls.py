from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import EnvioViewSet, RemetenteViewSet, avisos_brevo, limite_utilizador, limites

router = DefaultRouter()
router.register("comunicacao/remetentes", RemetenteViewSet, basename="remetente")
router.register("comunicacao/envios", EnvioViewSet, basename="envio-email")
urlpatterns = [
    path("comunicacao/limites/", limites, name="email-limites"),
    path("comunicacao/limites/<int:pk>/", limite_utilizador, name="email-limite-utilizador"),
    path("comunicacao/brevo/avisos/", avisos_brevo, name="brevo-avisos"),
    *router.urls,
]
