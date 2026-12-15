"""Apoio à Angariação — Fase C (D-60): reunião de angariação com a checklist em fotografia."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.angariacoes.models import Angariacao
from apps.apoio_angariacao.models import FaseChecklist
from apps.configuracao.models import ValorLista
from apps.contas.models import Perfil
from apps.entidades.models import Entidade
from apps.imoveis.models import Imovel, Proprietario
from apps.oportunidades.models import Oportunidade

pytestmark = pytest.mark.django_db


def v(lista, nome=None, categoria=None):
    qs = ValorLista.objects.filter(lista__chave=lista)
    return qs.get(nome=nome) if nome else qs.filter(categoria=categoria).first()


@pytest.fixture
def u(criar_utilizador, equipa_norte):
    return criar_utilizador(Perfil.CONSULTOR, equipa_norte)


@pytest.fixture
def op(u):
    e = Entidade.objects.create(nome="Maria", apelido="Costa", responsavel=u)
    marido = Entidade.objects.create(nome="Rui", apelido="Costa", responsavel=u)
    imovel = Imovel.objects.create(responsavel=u, localidade="Maia")
    Proprietario.objects.create(imovel=imovel, entidade=marido)
    return Oportunidade.objects.create(entidade=e, imovel=imovel, responsavel=u)


def criar(api, op, **extra):
    r = api.post(reverse("reuniao-angariacao-list"), {"oportunidade": op.pk,
                 "data": (timezone.now() + timedelta(days=1)).isoformat(), **extra}, format="json")  # fmt: skip
    assert r.status_code == 201, r.content
    return r.json()


def test_fotografia_da_checklist_e_participantes(api, u, op):
    api.force_authenticate(u)
    r = criar(api, op)
    assert r["referencia"].startswith("REU-") and r["progresso"] == {"feitos": 0, "total": 60}
    assert sorted(r["participantes_nomes"]) == ["Maria Costa", "Rui Costa"]
    # Mudar a biblioteca depois não altera a reunião.
    f = FaseChecklist.objects.order_by("ordem").first()
    f.itens = [{**f.itens[0], "texto": "Texto novo"}, *f.itens[1:]]
    f.save()
    r2 = api.get(reverse("reuniao-angariacao-detail", args=[r["id"]])).json()
    assert r2["checklist"][0]["itens"][0]["texto"] != "Texto novo"


def test_marcar_itens_sem_mudar_a_estrutura(api, u, op):
    api.force_authenticate(u)
    r = criar(api, op)
    url = reverse("reuniao-angariacao-detail", args=[r["id"]])
    ck = r["checklist"]
    ck[0]["itens"][0]["feito"] = True
    ck[0]["itens"][0]["texto"] = "Tentativa de mudar o texto"
    x = api.patch(url, {"checklist": ck, "versao": r["versao"]}, format="json")
    assert x.status_code == 200 and x.json()["progresso"]["feitos"] == 1
    assert x.json()["checklist"][0]["itens"][0]["texto"] != "Tentativa de mudar o texto"
    assert api.patch(url, {"checklist": ck[:1], "versao": x.json()["versao"]}, format="json").status_code == 400


def test_resultado_servicos_e_cmi(api, u, op):
    api.force_authenticate(u)
    r = criar(api, op)
    url = reverse("reuniao-angariacao-detail", args=[r["id"]])
    staging = v("servicos_angariacao", "Home staging")
    staging.ativo = False
    staging.save()
    opcoes = api.get(reverse("reuniao-angariacao-opcoes") + f"?oportunidade={op.pk}").json()
    assert "Home staging" not in [s["nome"] for s in opcoes["servicos"]]
    corpo = {"servicos": [staging.pk], "versao": r["versao"]}
    assert api.patch(url, corpo, format="json").status_code == 400  # serviço não disponível (D-60 e)
    outro = Angariacao.objects.create(imovel=Imovel.objects.create(responsavel=u), responsavel=u)
    assert api.patch(url, {"angariacao": outro.pk, "versao": r["versao"]}, format="json").status_code == 400
    cmi = Angariacao.objects.create(imovel=op.imovel, responsavel=u)
    foto = v("servicos_angariacao", "Fotografia profissional")
    x = api.patch(url, {"servicos": [foto.pk], "angariacao": cmi.pk, "versao": r["versao"],
                        "resultado": v("resultados_reuniao", categoria="acordo_exclusivo").pk,
                        "regime_pretendido": v("regimes_cmi", "Exclusivo").pk}, format="json")  # fmt: skip
    assert x.status_code == 200, x.content
    d = x.json()
    assert d["resultado_categoria"] == "acordo_exclusivo" and d["servicos_nomes"] == ["Fotografia profissional"]
    assert d["angariacao_referencia"] == cmi.referencia
    assert api.get(reverse("reuniao-angariacao-list") + f"?oportunidade={op.pk}").json()["count"] == 1


def test_acesso(api, u, op, criar_utilizador, equipa_sul):
    api.force_authenticate(u)
    r = criar(api, op)
    api.force_authenticate(criar_utilizador(Perfil.CONSULTOR, equipa_sul))
    assert api.get(reverse("reuniao-angariacao-detail", args=[r["id"]])).status_code == 404
    corpo = {"oportunidade": op.pk, "data": timezone.now().isoformat()}
    assert api.post(reverse("reuniao-angariacao-list"), corpo, format="json").status_code == 403


def test_corrigir_participantes_e_opcoes_sem_acesso(api, u, op, criar_utilizador, equipa_sul):
    api.force_authenticate(u)
    r = criar(api, op)
    Angariacao.objects.create(imovel=op.imovel, responsavel=u)
    url = reverse("reuniao-angariacao-detail", args=[r["id"]])
    x = api.patch(url, {"participantes": [op.entidade_id], "versao": r["versao"]}, format="json")
    assert x.status_code == 200 and x.json()["participantes_nomes"] == ["Maria Costa"]
    api.force_authenticate(criar_utilizador(Perfil.CONSULTOR, equipa_sul))
    opcoes = api.get(reverse("reuniao-angariacao-opcoes") + f"?oportunidade={op.pk}").json()
    assert opcoes["angariacoes"] == []


def test_cmi_quando_a_oportunidade_nao_tem_imovel_ligado(api, u, op):
    """D-80: oportunidade só com o imóvel descrito — aparecem os CMI dos imóveis do proprietário e liga-se um."""
    api.force_authenticate(u)
    casa = Imovel.objects.create(responsavel=u, localidade="Porto")
    Proprietario.objects.create(imovel=casa, entidade=op.entidade)
    op.imovel = None
    op.save()
    r = criar(api, op)
    cmi = Angariacao.objects.create(imovel=casa, responsavel=u)
    alheio = Angariacao.objects.create(imovel=Imovel.objects.create(responsavel=u), responsavel=u)
    opcoes = api.get(reverse("reuniao-angariacao-opcoes") + f"?oportunidade={op.pk}").json()
    assert [a["id"] for a in opcoes["angariacoes"]] == [cmi.pk]
    assert opcoes["oportunidade_tem_imovel"] is False
    url = reverse("reuniao-angariacao-detail", args=[r["id"]])
    assert api.patch(url, {"angariacao": alheio.pk, "versao": r["versao"]}, format="json").status_code == 400
    x = api.patch(url, {"angariacao": cmi.pk, "versao": r["versao"]}, format="json")
    assert x.status_code == 200, x.content
    assert x.json()["angariacao_referencia"] == cmi.referencia and x.json()["imovel"] == casa.pk
