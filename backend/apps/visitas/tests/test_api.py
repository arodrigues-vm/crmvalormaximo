from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.configuracao.models import ValorLista
from apps.contas.models import Perfil
from apps.core.models import RegistoAuditoria
from apps.entidades.models import Entidade
from apps.imoveis.models import Imovel
from apps.visitas.models import Interesse, Visita

pytestmark = pytest.mark.django_db
HOJE = timezone.localdate()


def v(lista, nome):
    return ValorLista.objects.get(lista__chave=lista, nome=nome).pk


@pytest.fixture
def u(criar_utilizador):
    return criar_utilizador(Perfil.CONSULTOR)


@pytest.fixture
def cliente(u):
    return Entidade.objects.create(nome="Bruno Ensaio", responsavel=u)


@pytest.fixture
def agentes(u):
    from apps.agentes.models import Agencia, Agente

    fora = Agencia.objects.create(nome="Outra Agência Ensaio", tipo_id=v("tipos_agencia", "Externa"), responsavel=u)

    class A:
        rede = Agente.objects.create(nome="Agente da Rede Ensaio", tipo_id=v("tipos_agente", "Agente da rede"),
                                     responsavel=u)  # fmt: skip
        externo = Agente.objects.create(nome="Agente Externo Ensaio", agencia=fora,
                                        tipo_id=v("tipos_agente", "Agente externo"), responsavel=u)  # fmt: skip

    return A


@pytest.fixture
def imovel(u):
    return Imovel.objects.create(responsavel=u, localidade="Maia")


AGENTES = {}


@pytest.fixture(autouse=True)
def _agentes_por_omissao(agentes):
    AGENTES.update(agente_comprador=agentes.rede.pk, agente_imovel=agentes.rede.pk)  # ignorados: vêm das fichas


def criar(api, u, cliente, imovel, **extra):
    api.force_authenticate(u)
    corpo = {
        "entidade": cliente.pk,
        "imovel": imovel.pk if imovel else None,
        "data": str(HOJE + timedelta(days=2)),
        "hora_entrada": "10:00",
        **AGENTES,
    }
    corpo.update(extra)
    r = api.post(reverse("visita-list"), corpo, format="json")
    assert r.status_code == 201, r.content
    return r.json()


def test_criar_visita_agendada_cria_interesse(api, u, cliente, imovel):
    vis = criar(api, u, cliente, imovel)
    assert vis["referencia"].startswith("VIS-") and vis["estado_nome"] == "Agendada"
    i = Interesse.objects.get(entidade=cliente, imovel=imovel)
    assert i.origem.nome == "Visita" and i.estado.nome == "Ativo" and i.ultima_visita is None
    # Segunda visita ao mesmo imóvel não duplica o interesse.
    criar(api, u, cliente, imovel)
    assert Interesse.objects.filter(entidade=cliente, imovel=imovel).count() == 1
    assert RegistoAuditoria.objects.filter(acao="interesse.criado").count() == 1


def test_realizada_com_avaliacao_atualiza_ultima_visita(api, u, cliente, imovel):
    vis = criar(api, u, cliente, imovel, data=str(HOJE), hora_entrada="00:00")
    r = api.patch(
        reverse("visita-detail", args=[vis["id"]]),
        {
            "estado": v("estados_visita", "Realizada"), "hora_saida": "00:40", "versao": vis["versao"],
            "av_localizacao": v("avaliacoes_visita", "Muito bom"), "av_preco": v("avaliacoes_visita", "Mau"),
            "mais_gostou": "Vista", "menos_gostou": "Preço", "compraria": v("sim_nao", "Não sabe"),
        },
        format="json",
    )  # fmt: skip
    assert r.status_code == 200, r.content
    d = r.json()
    assert d["nomes"]["av_localizacao"] == "Muito bom" and d["nomes"]["compraria"] == "Não sabe"
    assert Interesse.objects.get(entidade=cliente, imovel=imovel).ultima_visita == HOJE


def test_validacoes(api, u, cliente, imovel):
    api.force_authenticate(u)
    url = reverse("visita-list")
    base = {"entidade": cliente.pk, "imovel": imovel.pk, "data": str(HOJE + timedelta(days=3)), **AGENTES}
    r = api.post(url, {**base, "estado": v("estados_visita", "Realizada")}, format="json")
    assert r.status_code == 400 and "estado" in str(r.json())
    r = api.post(url, {**base, "hora_entrada": "11:00", "hora_saida": "10:00"}, format="json")
    assert r.status_code == 400 and "hora_saida" in str(r.json())


def test_cancelada_nao_cria_interesse(api, u, cliente, imovel):
    criar(api, u, cliente, imovel, estado=v("estados_visita", "Cancelada"))
    assert not Interesse.objects.exists()


def test_acesso(api, u, cliente, imovel, criar_utilizador):
    outro = criar_utilizador(Perfil.CONSULTOR)
    vis = criar(api, u, cliente, imovel)
    api.force_authenticate(outro)
    assert api.get(reverse("visita-detail", args=[vis["id"]])).status_code == 404
    # Não pode marcar visitas para clientes/imóveis a que não tem acesso.
    r = api.post(
        reverse("visita-list"), {"entidade": cliente.pk, "imovel": imovel.pk, "data": str(HOJE)}, format="json"
    )
    assert r.status_code == 400


def test_interesse_manual_unico(api, u, cliente, imovel):
    api.force_authenticate(u)
    url = reverse("interesse-list")
    r = api.post(url, {"entidade": cliente.pk, "imovel": imovel.pk, "grau": v("graus_interesse", "Alto"),
                       "origem": v("origens_interesse", "Contacto telefónico")}, format="json")  # fmt: skip
    assert r.status_code == 201, r.content
    assert r.json()["referencia"].startswith("INT-") and r.json()["estado_nome"] == "Ativo"
    r2 = api.post(url, {"entidade": cliente.pk, "imovel": imovel.pk}, format="json")
    assert r2.status_code == 400
    # A visita seguinte reaproveita o interesse existente.
    criar(api, u, cliente, imovel)
    assert Interesse.objects.count() == 1 and Visita.objects.count() == 1
    filtrado = api.get(reverse("interesse-list"), {"imovel": imovel.pk}).json()
    assert filtrado["count"] == 1


def test_responsaveis_vem_das_fichas(api, u, cliente, imovel, agentes, criar_utilizador):
    """D-46: responsável pelo imóvel = o da ficha do imóvel; pela entidade = o da ficha da entidade."""
    api.force_authenticate(u)
    url = reverse("visita-list")
    r = api.post(url, {"entidade": cliente.pk, "imovel": imovel.pk, "data": str(HOJE)}, format="json")
    assert r.status_code == 201, r.content
    assert r.json()["consultor_imovel"] == u.pk and r.json()["consultor_comprador"] == u.pk
    assert r.json()["responsavel_imovel_nome"] == u.nome and r.json()["agente_imovel"] is None
    # Imóvel de angariação externa: o responsável é o agente indicado na ficha do imóvel.
    imovel.angariacao_id = v("tipos_angariacao", "Externa")
    imovel.save()
    r = api.post(url, {"entidade": cliente.pk, "imovel": imovel.pk, "data": str(HOJE)}, format="json")
    assert r.status_code == 400 and "imovel" in r.json()  # o imóvel ainda não tem agente
    imovel.agente_responsavel = agentes.externo
    imovel.save()
    r = api.post(url, {"entidade": cliente.pk, "imovel": imovel.pk, "data": str(HOJE)}, format="json")
    assert r.json()["agente_imovel"] == agentes.externo.pk and r.json()["consultor_imovel"] is None


def origem(cat):
    return ValorLista.objects.get(lista__chave="origens_negocio", categoria=cat).pk


def test_imovel_nao_registado_rede_ou_externo(api, u, cliente, agentes):
    """D-77: imóvel não registado → diz-se se é da Rede ou Externo e o agente tem de ser dessa categoria.
    O cliente é sempre da Equipa (vem das Entidades)."""
    api.force_authenticate(u)
    url = reverse("visita-list")
    base = {"entidade": cliente.pk, "data": str(HOJE), "imovel_descricao_livre": "Moradia T4 com piscina",
            "imovel_localizacao": "Junto à praia de Matosinhos"}  # fmt: skip
    r = api.post(url, {"entidade": cliente.pk, "data": str(HOJE)}, format="json")
    assert r.status_code == 400 and "imovel" in r.json()
    r = api.post(url, base, format="json")
    assert r.status_code == 400 and "imovel_origem" in r.json()
    r = api.post(url, {**base, "imovel_origem": origem("externa")}, format="json")
    assert "agente_imovel" in r.json()
    r = api.post(url, {**base, "imovel_origem": origem("externa"), "agente_imovel": agentes.rede.pk}, format="json")
    assert r.status_code == 400 and r.json()["agente_imovel"] == ["Escolha um agente externo."]
    r = api.post(url, {**base, "imovel_origem": origem("equipa"), "agente_imovel": agentes.rede.pk}, format="json")
    assert "imovel_origem" in r.json()  # o imóvel de fora não pode ser «da Equipa»
    vis = criar(api, u, cliente, None, **{**base, "imovel_origem": origem("externa"),
                                         "agente_imovel": agentes.externo.pk})  # fmt: skip
    assert vis["imovel"] is None and vis["imovel_descricao"] == "Moradia T4 com piscina · Junto à praia de Matosinhos"
    assert vis["agente_imovel_nome"] == "Agente Externo Ensaio (Outra Agência Ensaio)"
    assert vis["nomes"]["imovel_origem"] == "Externo" and vis["consultor_comprador"] == u.pk
    assert vis["cliente_origem"] is None  # com o imóvel de fora, o cliente é da Equipa
    assert not Interesse.objects.exists()  # sem imóvel registado não há interesse


def test_cliente_da_rede_ou_externo_so_com_nome(api, u, cliente, imovel, agentes):
    """D-77: imóvel registado e cliente da Rede/Externo → só o nome em texto (sem ficha) e o agente dessa
    categoria; não cria interesse. Cliente da Equipa → ficha em Entidades, responsável da ficha."""
    api.force_authenticate(u)
    url = reverse("visita-list")
    base = {"imovel": imovel.pk, "data": str(HOJE), "cliente_origem": origem("rede")}
    r = api.post(url, base, format="json")
    assert r.status_code == 400 and {"cliente_nome", "agente_comprador"} <= set(r.json())
    r = api.post(url, {**base, "cliente_nome": "Sr. Silva", "agente_comprador": agentes.externo.pk}, format="json")
    assert r.json() == {"agente_comprador": ["Escolha um agente da Rede."]}
    vis = criar(api, u, cliente, imovel, cliente_origem=origem("rede"), cliente_nome="Sr. Silva",
                agente_comprador=agentes.rede.pk)  # fmt: skip
    assert vis["entidade"] is None and vis["entidade_nome"] == "Sr. Silva"  # a ficha enviada é ignorada
    assert vis["responsavel_comprador_nome"] == "Agente da Rede Ensaio" and vis["consultor_comprador"] is None
    assert vis["nomes"]["cliente_origem"] == "Rede" and not Interesse.objects.exists()
    assert api.get(url, {"pesquisa": "silva"}).json()["count"] == 1
    # Passar a cliente da Equipa: exige a ficha; o responsável passa a vir dela e o nome escrito apaga-se.
    det = reverse("visita-detail", args=[vis["id"]])
    r = api.patch(det, {"versao": vis["versao"], "cliente_origem": origem("equipa")}, format="json")
    assert r.status_code == 400 and "entidade" in r.json()
    r = api.patch(det, {"versao": vis["versao"], "cliente_origem": origem("equipa"), "entidade": cliente.pk},
                  format="json")  # fmt: skip
    assert r.status_code == 200, r.content
    assert r.json()["cliente_nome"] == "" and r.json()["consultor_comprador"] == u.pk
    assert r.json()["agente_comprador"] is None and Interesse.objects.count() == 1


def test_realizada_hoje_so_depois_da_hora_de_entrada(api, u, cliente, imovel):
    """Pedido do proprietário (17/12/2026): às 8:55, uma visita de hoje às 11:00 ainda não pode estar «Realizada»."""
    from datetime import datetime
    from unittest import mock
    from zoneinfo import ZoneInfo

    vis = criar(api, u, cliente, imovel, data=str(HOJE), hora_entrada="11:00")
    url = reverse("visita-detail", args=[vis["id"]])
    realizada = v("estados_visita", "Realizada")
    lisboa = ZoneInfo("Europe/Lisbon")
    as_855 = datetime.combine(HOJE, datetime.min.time(), lisboa).replace(hour=8, minute=55)
    with mock.patch("apps.visitas.serializers.timezone.localtime", return_value=as_855):
        r = api.patch(url, {"estado": realizada, "versao": vis["versao"]}, format="json")
    assert r.status_code == 400 and "11:00" in str(r.json()["estado"])
    with mock.patch("apps.visitas.serializers.timezone.localtime", return_value=as_855.replace(hour=11, minute=5)):
        r = api.patch(url, {"estado": realizada, "versao": vis["versao"]}, format="json")
    assert r.status_code == 200, r.content
    # Sem hora de entrada, conta só a data.
    sem_hora = criar(api, u, cliente, imovel, data=str(HOJE), hora_entrada=None)
    with mock.patch("apps.visitas.serializers.timezone.localtime", return_value=as_855):
        r = api.patch(reverse("visita-detail", args=[sem_hora["id"]]),
                      {"estado": realizada, "versao": sem_hora["versao"]}, format="json")  # fmt: skip
    assert r.status_code == 200, r.content


def test_mantem_interesse_e_visitou_imovel_de_contacto(api, u, cliente, imovel):
    """D-89: visita realizada → «Visitou o imóvel de contacto» na entidade; «Mantém interesse?» atualiza o interesse."""
    vis = criar(api, u, cliente, imovel, data=str(HOJE), hora_entrada="00:00")
    url = reverse("visita-detail", args=[vis["id"]])
    # Só depois de realizada.
    r = api.patch(url, {"mantem_interesse": v("sim_nao", "Não"), "versao": vis["versao"]}, format="json")
    assert r.status_code == 400 and "mantem_interesse" in r.json()
    cliente.refresh_from_db()
    assert cliente.imovel_contacto_id is None
    r = api.patch(url, {"estado": v("estados_visita", "Realizada"), "mantem_interesse": v("sim_nao", "Não"),
                        "versao": vis["versao"]}, format="json")  # fmt: skip
    assert r.status_code == 200, r.content
    cliente.refresh_from_db()
    assert cliente.imovel_contacto_id == imovel.pk and cliente.visitou_imovel_contacto is True
    interesse = Interesse.objects.get(entidade=cliente, imovel=imovel)
    assert interesse.estado.nome == "Desistiu"
    r = api.patch(url, {"mantem_interesse": v("sim_nao", "Sim"), "versao": r.json()["versao"]}, format="json")
    interesse.refresh_from_db()
    assert r.status_code == 200 and interesse.estado.nome == "Ativo"
    assert RegistoAuditoria.objects.filter(acao="interesse.alterado").count() == 2


def test_imovel_de_contacto_diferente_nao_muda(api, u, cliente, imovel):
    outro = Imovel.objects.create(responsavel=u, localidade="Porto")
    Entidade.objects.filter(pk=cliente.pk).update(imovel_contacto=outro, visitou_imovel_contacto=False)
    criar(api, u, cliente, imovel, data=str(HOJE), hora_entrada="00:00", estado=v("estados_visita", "Realizada"))
    cliente.refresh_from_db()
    assert cliente.imovel_contacto_id == outro.pk and cliente.visitou_imovel_contacto is False


def test_aviso_de_proposta_aceite_do_imovel(api, u, cliente, imovel):
    from apps.propostas.models import Proposta

    api.force_authenticate(u)
    url = reverse("visita-proposta-aceite")
    assert api.get(url, {"imovel": imovel.pk}).json() == {}
    p = Proposta.objects.create(imovel=imovel, entidade=cliente, responsavel=u, data_aceitacao=HOJE,
                                estado_id=v("estados_proposta", "Aceite"))  # fmt: skip
    assert api.get(url, {"imovel": imovel.pk}).json() == {"referencia": p.referencia, "data_aceitacao": str(HOJE)}
    assert api.get(url, {"imovel": "x"}).json() == {}
