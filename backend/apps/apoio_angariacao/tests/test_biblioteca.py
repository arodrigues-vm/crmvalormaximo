"""Apoio à Angariação — Fase A (D-60): importação idempotente, edição no ecrã com versões, permissões configuráveis."""

import pytest
from django.urls import reverse

from apps.apoio_angariacao import validacao
from apps.apoio_angariacao.importacao import importar
from apps.apoio_angariacao.models import FaseChecklist, Guiao, Objecao, PerguntaTreino, Principio, SimulacaoTreino
from apps.configuracao.models import CampoPersonalizado
from apps.contas.models import Perfil, PermissaoUtilizador
from apps.core.models import RegistoAuditoria

pytestmark = pytest.mark.django_db


@pytest.fixture
def consultor(criar_utilizador, equipa_norte):
    return criar_utilizador(Perfil.CONSULTOR, equipa_norte)


@pytest.fixture
def responsavel(criar_utilizador, equipa_norte):
    return criar_utilizador(Perfil.RESPONSAVEL, equipa_norte)


def test_conteudo_importado_na_instalacao_e_valido():
    """O CRM nasce com os textos da app (38 guiões, 24 objeções, 7 fases / 60 itens, 25 perguntas, 5 simulações)."""
    assert Guiao.objects.count() == 38 and Objecao.objects.count() == 24 and SimulacaoTreino.objects.count() == 5
    assert sum(len(f.itens) for f in FaseChecklist.objects.all()) == 60
    assert PerguntaTreino.objects.count() == 25 and Principio.objects.count() > 40
    assert not Guiao.objects.filter(origem=None).exists() and not Objecao.objects.filter(momento=None).exists()
    for g in Guiao.objects.all():
        validacao.passos_guiao(g.passos)
    for s in SimulacaoTreino.objects.all():
        validacao.arvore(s.inicio, s.nos, s.finais)
    for q in PerguntaTreino.objects.all():
        validacao.opcoes_pergunta(q.opcoes, q.certa)


def test_reimportar_nao_duplica_nem_apaga_edicoes():
    g = Guiao.objects.get(chave="frio")
    g.titulo = "Primeiro contacto (ajustado)"
    g.save()
    r = importar()
    assert r["criados"] == 0 and Guiao.objects.count() == 38
    assert Guiao.objects.get(chave="frio").titulo == "Primeiro contacto (ajustado)"
    importar(repor=True)
    assert Guiao.objects.get(chave="frio").titulo == "Primeiro contacto com proprietário particular"


def test_todos_consultam_so_quem_tem_permissao_edita(api, consultor, responsavel):
    g = Guiao.objects.get(chave="frio")
    api.force_authenticate(consultor)
    r = api.get(reverse("guiao-list"))
    assert r.status_code == 200 and len(r.json()) == 38 and r.json()[0]["acoes"] == {"editar": False}
    url = reverse("guiao-detail", args=[g.pk])
    assert api.patch(url, {"titulo": "X", "versao": g.versao}, format="json").status_code == 403
    # D-60 c: o Administrador pode dar a uma pessoa a permissão de editar.
    PermissaoUtilizador.objects.create(utilizador=consultor, modulo="apoio-angariacao", operacao="editar",
                                       ambito="todos")  # fmt: skip
    assert api.patch(url, {"titulo": "Ajustado", "versao": g.versao}, format="json").status_code == 200
    api.force_authenticate(responsavel)
    corpo = {"titulo": "Guião novo", "passos": [{"tipo": "fala", "texto": "Olá {proprietario}"}]}
    r = api.post(reverse("guiao-list"), corpo, format="json")
    assert r.status_code == 201 and r.json()["referencia"].startswith("GUI-") and not r.json()["tem_original"]


def test_versoes_historico_e_repor(api, responsavel):
    g = Guiao.objects.get(chave="frio")
    original = g.passos
    api.force_authenticate(responsavel)
    url = reverse("guiao-detail", args=[g.pk])
    novos = [{"tipo": "fala", "texto": "Boa tarde, Senhor {proprietario}."}, {"tipo": "nota", "texto": "Sorria."}]
    r = api.patch(url, {"passos": novos, "versao": g.versao}, format="json")
    assert r.status_code == 200 and r.json()["passos"] == novos and r.json()["versao"] == g.versao + 1
    assert api.patch(url, {"titulo": "Y", "versao": g.versao}, format="json").status_code == 409
    hist = api.get(reverse("guiao-historico", args=[g.pk])).json()
    assert hist[0]["tipo"] == "alteração" and "passos" in hist[0]["campos"]
    anterior = hist[1]
    assert api.get(reverse("guiao-versao", args=[g.pk, anterior["id"]])).json()["passos"] == original
    r = api.post(reverse("guiao-repor-versao", args=[g.pk, anterior["id"]]))
    assert r.status_code == 200 and r.json()["passos"] == original
    api.patch(url, {"titulo": "Outro título", "versao": r.json()["versao"]}, format="json")
    r = api.post(reverse("guiao-repor-original", args=[g.pk]))
    assert r.json()["titulo"] == "Primeiro contacto com proprietário particular"
    assert RegistoAuditoria.objects.filter(acao="angariacao.guiao.reposto_original").exists()
    novo = api.post(reverse("guiao-list"), {"titulo": "Sem original"}, format="json").json()
    assert api.post(reverse("guiao-repor-original", args=[novo["id"]])).status_code == 400


def test_validacoes(api, responsavel):
    api.force_authenticate(responsavel)
    g = Guiao.objects.get(chave="frio")
    url = reverse("guiao-detail", args=[g.pk])
    assert api.patch(url, {"passos": [{"tipo": "grito", "texto": "x"}], "versao": g.versao},
                     format="json").status_code == 400  # fmt: skip
    q = PerguntaTreino.objects.first()
    r = api.patch(reverse("pergunta-treino-detail", args=[q.pk]), {"certa": 9, "versao": q.versao}, format="json")
    assert r.status_code == 400
    s = SimulacaoTreino.objects.first()
    nos = {**s.nos}
    primeiro = next(iter(nos))
    nos[primeiro] = {**nos[primeiro], "escolhas": [{"texto": "x", "pontos": 1, "seguinte": "nao-existe"}]}
    r = api.patch(reverse("simulacao-treino-detail", args=[s.pk]), {"nos": nos, "versao": s.versao}, format="json")
    assert r.status_code == 400
    f = FaseChecklist.objects.first()
    itens = [*f.itens, {"texto": "Levar a planta do imóvel", "detalhe": ""}]
    r = api.patch(reverse("fase-checklist-detail", args=[f.pk]), {"itens": itens, "versao": f.versao}, format="json")
    assert r.status_code == 200 and r.json()["itens"][-1] == {"texto": "Levar a planta do imóvel", "detalhe": "",
                                                              "fonte": "", "ativo": True}  # fmt: skip


def test_desativar_e_campos_acrescentados(api, consultor, responsavel):
    CampoPersonalizado.objects.create(ecra="guioes", chave="cp_resultado", nome="Resultado observado", tipo="texto")
    g = Guiao.objects.get(chave="frio")
    api.force_authenticate(responsavel)
    url = reverse("guiao-detail", args=[g.pk])
    r = api.patch(url, {"ativo": False, "campos_personalizados": {"cp_resultado": "Funciona bem"}, "versao": g.versao},
                  format="json")  # fmt: skip
    assert r.status_code == 200 and r.json()["campos_personalizados"] == {"cp_resultado": "Funciona bem"}
    assert len(api.get(reverse("guiao-list") + "?inativos=1").json()) == 38
    api.force_authenticate(consultor)
    assert len(api.get(reverse("guiao-list") + "?inativos=1").json()) == 37
    assert api.delete(url).status_code == 405
    opcoes = api.get(reverse("angariacao-opcoes")).json()
    assert opcoes["campos_variaveis"]["proprietario"] == "nome do proprietário" and opcoes["pode_editar"] is False
