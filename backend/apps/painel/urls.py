from django.urls import path

from . import views

urlpatterns = [
    path("painel/", views.painel, name="painel"),
    path("painel/repor/", views.repor, name="painel-repor"),
    path("painel/widgets/<slug:chave>/", views.widget, name="painel-widget"),
    path("estatisticas/", views.estatisticas, name="estatisticas"),
]
