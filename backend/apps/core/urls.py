from django.urls import include, path

from apps.configuracao import views as configuracao_views

from . import documentos, titularidade, views

urlpatterns = [
    path("saude/", views.saude, name="saude"),
    path("auth/", include("apps.contas.urls")),
    path("equipa/", include("apps.contas.urls_equipa")),
    path("telefone/paises/", views.paises, name="telefone-paises"),
    path("", include("apps.entidades.urls")),
    path("", include("apps.imoveis.urls")),
    path("", include("apps.angariacoes.urls")),
    path("", include("apps.oportunidades.urls")),
    path("", include("apps.procuras.urls")),
    path("", include("apps.agentes.urls")),
    path("", include("apps.glossario.urls")),
    path("", include("apps.visitas.urls")),
    path("", include("apps.propostas.urls")),
    path("", include("apps.transacoes.urls")),
    path("", include("apps.comissoes.urls")),
    path("", include("apps.faturacao.urls")),
    path("", include("apps.tarefas.urls")),
    path("", include("apps.agenda.urls")),
    path("", include("apps.marketing.urls")),
    path("", include("apps.marketing_entidades.urls")),
    path("", include("apps.painel.urls")),
    path("", include("apps.comunicacao.urls")),
    path("", include("apps.relatorios.urls")),
    path("", include("apps.notificacoes.urls")),
    path("", include("apps.apoio_angariacao.urls")),
    path("", include("apps.importacao.urls")),
    path("", include("apps.rgpd.urls")),
    path("localizacao/", include("apps.localizacao.urls")),
    path("listas/", include("apps.configuracao.urls")),
    path("parametros/", configuracao_views.parametros, name="parametros"),
    path("campos-personalizados/", configuracao_views.campos_personalizados, name="campos-personalizados"),
    path(
        "campos-personalizados/procurar/", configuracao_views.procurar_registos, name="campos-personalizados-procurar"
    ),
    path("campos-personalizados/<int:pk>/", configuracao_views.campo_personalizado, name="campo-personalizado"),
    path("disposicoes/<slug:modulo>/", configuracao_views.disposicao, name="disposicao"),
    path("documentos/", documentos.documentos, name="documentos"),
    path("documentos/opcoes/", documentos.documentos_opcoes, name="documentos-opcoes"),
    path("documentos/<int:pk>/", documentos.documento, name="documento"),
    path("titularidade/pendentes/", titularidade.pendentes, name="titularidade-pendentes"),
    path("titularidade/em-massa/", titularidade.em_massa, name="titularidade-em-massa"),
    path("titularidade/<slug:ecra>/<int:pk>/", titularidade.titularidade, name="titularidade"),
    path(
        "titularidade/<slug:ecra>/<int:pk>/<int:movimento>/decidir/",
        titularidade.decidir,
        name="titularidade-decidir",
    ),
    path("menu-lateral/", configuracao_views.menu_lateral, name="menu-lateral"),
    path("parametros/<slug:chave>/", configuracao_views.alterar_parametro, name="parametro"),
]
