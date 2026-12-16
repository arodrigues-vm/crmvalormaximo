import pytest
from django.urls import reverse

from apps.configuracao.models import ValorLista
from apps.contas.models import Perfil

pytestmark = pytest.mark.django_db


def v(lista, nome):
    return ValorLista.objects.get(lista__chave=lista, nome=nome).pk


def test_agencia_e_agente(api, criar_utilizador):
    resp = criar_utilizador(Perfil.RESPONSAVEL)
    api.force_authenticate(resp)
    r = api.post(
        reverse("agencia-list"),
        {"nome": "Agência Ensaio", "tipo": v("tipos_agencia", "Externa"), "licenca_ami": "12345",
         "telefone": "912 345 678"},
        format="json",
    )  # fmt: skip
    assert r.status_code == 201, r.content
    ag = r.json()
    assert ag["referencia"].startswith("AGC-") and ag["telefone_e164"] == "+351912345678"
    assert ag["status_nome"] == "Ativo" and ag["tipo_categoria"] == "externa"
    r = api.post(
        reverse("agente-list"),
        {"nome": "Rita Ensaio", "agencia": ag["id"], "tipo": v("tipos_agente", "Agente externo")},
        format="json",
    )
    assert r.status_code == 201, r.content
    assert r.json()["agencia_nome"] == "Agência Ensaio"
    # Pesquisa também pelo nome da agência.
    assert api.get(reverse("agente-list"), {"pesquisa": "agencia ensaio"}).json()["count"] == 1
    assert api.get(reverse("agencia-detail", args=[ag["id"]])).json()["n_agentes"] == 1


def test_telefone_invalido_e_sem_utilizador(api, criar_utilizador):
    adm = criar_utilizador(Perfil.ADMINISTRADOR)
    api.force_authenticate(adm)
    r = api.post(reverse("agente-list"), {"nome": "X", "telefone": "123"}, format="json")
    assert r.status_code == 400 and "telefone" in str(r.json())
    # D-77: os agentes são da Rede ou externos; já não se ligam a utilizadores da aplicação.
    r = api.post(reverse("agente-list"), {"nome": "A", "utilizador": adm.pk}, format="json")
    assert r.status_code == 201 and "utilizador" not in r.json()
    assert "utilizadores" not in api.get(reverse("agente-opcoes")).json()


def test_tipos_de_agente_com_categoria_e_filtro(api, criar_utilizador):
    """D-77: o Tipo de agente tem categoria (rede/externa) e a pesquisa filtra por ela."""
    api.force_authenticate(criar_utilizador(Perfil.ADMINISTRADOR))
    tipos = {t["nome"]: t.get("categoria") for t in api.get(reverse("agente-opcoes")).json()["tipos"]}
    assert tipos == {"Agente da rede": "rede", "Agente externo": "externa"}
    for nome, tipo in (("Rui Rede", "Agente da rede"), ("Eva Externa", "Agente externo")):
        api.post(reverse("agente-list"), {"nome": nome, "tipo": v("tipos_agente", tipo)}, format="json")
    r = api.get(reverse("agente-list"), {"categoria_tipo": "rede"}).json()
    assert [a["nome"] for a in r["results"]] == ["Rui Rede"] and r["results"][0]["tipo_categoria"] == "rede"


def test_consultor_cria_e_edita_os_seus(api, criar_utilizador):
    """D-38: o Consultor regista agentes (ex.: o agente externo de uma visita) e edita os que criou."""
    cons = criar_utilizador(Perfil.CONSULTOR)
    outro = criar_utilizador(Perfil.CONSULTOR)
    api.force_authenticate(cons)
    r = api.post(reverse("agente-list"), {"nome": "Agente Externo Ensaio"}, format="json")
    assert r.status_code == 201, r.content
    a = r.json()
    assert api.patch(reverse("agente-detail", args=[a["id"]]), {"email": "a@exemplo.pt", "versao": a["versao"]},
                     format="json").status_code == 200  # fmt: skip
    api.force_authenticate(outro)
    assert api.get(reverse("agente-detail", args=[a["id"]])).status_code == 200  # todos consultam
    r = api.patch(reverse("agente-detail", args=[a["id"]]), {"email": "b@exemplo.pt", "versao": 2}, format="json")
    assert r.status_code in (403, 404)


def test_filtro_com_identificador_invalido_da_400(api, criar_utilizador):
    """«?agencia=nova» dava erro do servidor (500); agora é um pedido inválido (400)."""
    api.force_authenticate(criar_utilizador(Perfil.RESPONSAVEL))
    r = api.get(reverse("agente-list"), {"agencia": "nova"})
    assert r.status_code == 400 and "agencia" in r.json()
    assert api.get(reverse("agencia-list"), {"tipo": "x"}).status_code == 400
    assert api.get(reverse("agente-list"), {"agencia": "1"}).status_code == 200
