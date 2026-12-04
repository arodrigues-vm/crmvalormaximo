"""Partilha e transferência de registos (F1-06, AT-02, D-65)."""

import pytest
from django.urls import reverse

from apps.contas.models import Equipa, Perfil
from apps.core.models import MovimentoTitularidade, RegistoAuditoria
from apps.entidades.models import Entidade
from apps.imoveis.models import Imovel
from apps.notificacoes.models import Notificacao

pytestmark = pytest.mark.django_db


@pytest.fixture
def pessoas(criar_utilizador):
    norte, sul = Equipa.objects.create(nome="Norte"), Equipa.objects.create(nome="Sul")
    return {
        "resp": criar_utilizador(Perfil.RESPONSAVEL, equipa=norte),
        "ana": criar_utilizador(Perfil.CONSULTOR, equipa=norte),
        "rui": criar_utilizador(Perfil.CONSULTOR, equipa=norte),
        "sul": criar_utilizador(Perfil.CONSULTOR, equipa=sul),
        "assist": criar_utilizador(Perfil.ASSISTENTE, equipa=norte),
        "admin": criar_utilizador(Perfil.ADMINISTRADOR),
    }


def url(ecra, pk):
    return reverse("titularidade", args=[ecra, pk])


def test_responsavel_transfere_na_equipa_sem_propagar(api, pessoas):
    ana, rui, resp = pessoas["ana"], pessoas["rui"], pessoas["resp"]
    imovel = Imovel.objects.create(responsavel=ana)
    cliente = Entidade.objects.create(nome="Cliente Ensaio", responsavel=ana)
    api.force_authenticate(resp)
    estado = api.get(url("imoveis", imovel.pk)).json()
    assert estado["pode_transferir"] and {p["id"] for p in estado["destinos_transferir"]} >= {ana.pk, rui.pk}
    assert pessoas["sul"].pk not in {p["id"] for p in estado["destinos_transferir"]}
    # Motivo obrigatório; fora da equipa recusado.
    r = api.post(url("imoveis", imovel.pk), {"tipo": "transferencia", "para": rui.pk, "motivo": ""}, format="json")
    assert r.status_code == 400 and "motivo" in r.json()
    r = api.post(url("imoveis", imovel.pk), {"tipo": "transferencia", "para": pessoas["sul"].pk,
                                             "motivo": "Férias"}, format="json")  # fmt: skip
    assert r.status_code == 400
    corpo = {"tipo": "transferencia", "para": rui.pk, "motivo": "Férias da Ana", "manter_partilha": True,
             "a_pedido_de": ana.pk}  # fmt: skip
    r = api.post(url("imoveis", imovel.pk), corpo, format="json")
    assert r.status_code == 201, r.content
    imovel.refresh_from_db()
    assert imovel.responsavel == rui and list(imovel.partilhada_com.all()) == [ana]
    mov = MovimentoTitularidade.objects.get()
    assert (mov.de, mov.para, mov.requerente, mov.decidido_por, mov.estado) == (ana, rui, ana, resp, "executado")
    aud = RegistoAuditoria.objects.get(acao="imovel.transferido")
    assert aud.dados["motivo"] == "Férias da Ana" and aud.dados["autorizado_por"] == resp.pk
    assert Notificacao.objects.filter(utilizador=rui, tipo="registo_recebido").exists()
    # Não passa outros registos relacionados.
    cliente.refresh_from_db()
    assert cliente.responsavel == ana
    assert imovel.historico.first().responsavel_id == rui.pk


def test_consultor_pede_e_responsavel_decide(api, pessoas):
    ana, rui, resp = pessoas["ana"], pessoas["rui"], pessoas["resp"]
    imovel = Imovel.objects.create(responsavel=ana)
    api.force_authenticate(ana)
    estado = api.get(url("imoveis", imovel.pk)).json()
    assert not estado["pode_transferir"] and estado["pode_pedir"]
    r = api.post(url("imoveis", imovel.pk), {"tipo": "partilha", "para": rui.pk, "motivo": "Ajuda na visita"},
                 format="json")  # fmt: skip
    assert r.status_code == 201, r.content
    pedido = r.json()["movimentos"][0]
    assert pedido["estado"] == "pendente" and pedido["pode_cancelar"] and not pedido["pode_decidir"]
    imovel.refresh_from_db()
    assert not imovel.partilhada_com.exists()
    # Pedido repetido recusado; o próprio não aprova.
    r = api.post(url("imoveis", imovel.pk), {"tipo": "partilha", "para": rui.pk, "motivo": "Outra vez"},
                 format="json")  # fmt: skip
    assert r.status_code == 400
    decidir = reverse("titularidade-decidir", args=["imoveis", imovel.pk, pedido["id"]])
    assert api.post(decidir, {"decisao": "aprovar"}, format="json").status_code == 403
    # O Responsável da equipa é avisado e vê o pedido.
    assert Notificacao.objects.filter(utilizador=resp, tipo="aprovacao_pendente").exists()
    api.force_authenticate(resp)
    assert [p["id"] for p in api.get(reverse("titularidade-pendentes")).json()] == [pedido["id"]]
    # Recusar exige motivo.
    assert api.post(decidir, {"decisao": "recusar"}, format="json").status_code == 400
    r = api.post(decidir, {"decisao": "aprovar", "motivo": "Ok"}, format="json")
    assert r.status_code == 200, r.content
    imovel.refresh_from_db()
    assert list(imovel.partilhada_com.all()) == [rui]
    mov = MovimentoTitularidade.objects.get(pk=pedido["id"])
    assert mov.requerente == ana and mov.decidido_por == resp and mov.estado == "executado"
    assert Notificacao.objects.filter(utilizador=ana, chave=f"titularidade-decisao-{mov.pk}").exists()
    assert api.post(decidir, {"decisao": "recusar", "motivo": "x"}, format="json").status_code == 400


def test_responsavel_de_outra_equipa_nao_autoriza(api, pessoas, criar_utilizador):
    outro = criar_utilizador(Perfil.RESPONSAVEL, equipa=pessoas["sul"].equipa)
    imovel = Imovel.objects.create(responsavel=pessoas["ana"])
    api.force_authenticate(pessoas["ana"])
    corpo = {"tipo": "transferencia", "para": pessoas["rui"].pk, "motivo": "Mudança de zona"}
    pedido = api.post(url("imoveis", imovel.pk), corpo, format="json").json()["movimentos"][0]
    api.force_authenticate(outro)
    decidir = reverse("titularidade-decidir", args=["imoveis", imovel.pk, pedido["id"]])
    assert api.post(decidir, {"decisao": "aprovar"}, format="json").status_code == 404  # nem vê o registo
    # Quem pediu pode cancelar.
    api.force_authenticate(pessoas["ana"])
    assert api.post(decidir, {"decisao": "cancelar"}, format="json").status_code == 200
    assert MovimentoTitularidade.objects.get(pk=pedido["id"]).estado == "cancelado"


def test_assistente_so_ve_atribuidos_ou_partilhados(api, pessoas):
    """AT-02: o Assistente só vê o que lhe foi atribuído ou partilhado; deixar de partilhar retira o acesso."""
    assist, admin = pessoas["assist"], pessoas["admin"]
    e = Entidade.objects.create(nome="Cliente Ensaio", responsavel=pessoas["ana"])
    api.force_authenticate(assist)
    assert api.get(reverse("entidade-detail", args=[e.pk])).status_code == 404
    assert api.get(url("entidades", e.pk)).status_code == 404
    api.force_authenticate(admin)
    r = api.post(url("entidades", e.pk), {"tipo": "partilha", "para": assist.pk, "motivo": "Apoio administrativo"},
                 format="json")  # fmt: skip
    assert r.status_code == 201, r.content
    api.force_authenticate(assist)
    assert api.get(reverse("entidade-detail", args=[e.pk])).status_code == 200
    # O assistente não pode transferir nem partilhar, só pedir (edita os partilhados).
    estado = api.get(url("entidades", e.pk)).json()
    assert not estado["pode_transferir"] and not estado["pode_partilhar"]
    api.force_authenticate(admin)
    r = api.post(url("entidades", e.pk), {"tipo": "fim_partilha", "para": assist.pk, "motivo": "Terminou"},
                 format="json")  # fmt: skip
    assert r.status_code == 201
    api.force_authenticate(assist)
    assert api.get(reverse("entidade-detail", args=[e.pk])).status_code == 404


def test_editar_responsavel_na_ficha_fica_registado(api, pessoas):
    imovel = Imovel.objects.create(responsavel=pessoas["ana"])
    api.force_authenticate(pessoas["admin"])
    r = api.patch(reverse("imovel-detail", args=[imovel.pk]), {"responsavel": pessoas["rui"].pk,
                                                               "versao": imovel.versao}, format="json")  # fmt: skip
    assert r.status_code == 200, r.content
    mov = MovimentoTitularidade.objects.get()
    assert mov.de == pessoas["ana"] and mov.para == pessoas["rui"] and mov.estado == "executado"


def test_ecras_sem_titularidade(api, pessoas):
    api.force_authenticate(pessoas["admin"])
    assert api.get(reverse("titularidade", args=["glossario", 1])).status_code == 404
    assert api.get(reverse("titularidade", args=["inexistente", 1])).status_code == 404
