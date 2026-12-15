from django.urls import path

from . import views

urlpatterns = [
    path("distritos/", views.distritos, name="distritos"),
    path("concelhos/", views.concelhos, name="concelhos"),
    path("freguesias/", views.freguesias, name="freguesias"),
    path("codigos-postais/", views.codigos_postais, name="codigos-postais"),
    path("codigos-postais/importacao/", views.codigos_postais_importacao, name="codigos-postais-importacao"),
]
