from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.agentes.models import Agencia, Agente
from apps.configuracao.models import ValorLista
from apps.contas.models import Perfil
from apps.core.models import RegistoAuditoria
from apps.entidades.models import Entidade
from apps.imoveis.models import Imovel, Proprietario
from apps.propostas.models import Proposta
from apps.visitas.models import Visita

pytestmark = pytest.mark.django_db
HOJE = timezone.localdate()


def v(lista, nome):
    return ValorLista.objects.get(lista__chave=lista, nome=nome).pk


@pytest.fixture
def u(criar_utilizador):
    return criar_utilizador(Perfil.CONSULTOR)


@pytest.fixture
def cenario(u):
    fora = Agencia.objects.create(nome="Outra Agência Ensaio", tipo_id=v("tipos_agencia", "Externa"), responsavel=u)
    agente = Agente.objects.create(nome="Agente Externo Ensaio", agencia=fora,
                                   tipo_id=v("tipos_agente", "Agente externo"), responsavel=u)  # fmt: skip
    comprador = Entidade.objects.create(nome="Bruno Comprador", responsavel=u)
    dona = Entidade.objects.create(nome="Ana Proprietária", responsavel=u)
    imovel = Imovel.objects.create(responsavel=u, localidade="Maia", preco=Decimal("250000"))
    Proprietario.objects.create(imovel=imovel, entidade=dona, quota=100)
    visita = Visita.objects.create(
        imovel=imovel,
        entidade=comprador,
        data=HOJE,
        responsavel=u,
        agente_comprador=agente,
        agente_imovel=agente,
        estado_id=v("estados_visita", "Realizada"),
    )

    class C:
        pass

    C.agente, C.comprador, C.dona, C.imovel, C.visita = agente, comprador, dona, imovel, visita
    return C


def corpo(c, **extra):
    base = {
        "visita": c.visita.pk, "imovel": c.imovel.pk, "entidade": c.comprador.pk,
        "agente_comprador": c.agente.pk, "agente_imovel": c.agente.pk,
        "ronda_inicial": {"autor": "comprador", "valor": "230000", "sinal_valor": "10", "sinal_unidade": "percentagem",
                          "modo_pagamento": v("modos_pagamento", "Financiamento"),
                          "data_cpcv": str(HOJE + timedelta(days=30)),
                          "data_escritura": str(HOJE + timedelta(days=90))},
    }  # fmt: skip
    base.update(extra)
    return base


def test_previa_nao_grava_e_preenche_participantes(api, u, cenario):
    api.force_authenticate(u)
    r = api.get(reverse("proposta-previa"), {"visita": cenario.visita.pk})
    assert r.status_code == 200, r.content
    d = r.json()
    assert [p["nome"] for p in d["participantes"]] == ["Bruno Comprador", "Ana Proprietária"]
    assert d["participantes"][1]["quota"] == "100.0000" and d["valor_sugerido"] == "250000.00"
    assert Proposta.objects.count() == 0


def test_gerar_proposta_da_visita_sem_duplicados(api, u, cenario):
    api.force_authenticate(u)
    previa = api.get(reverse("proposta-previa"), {"visita": cenario.visita.pk}).json()
    participantes = [
        {"entidade": p["entidade"], "papel": p["papel"], "quota": p["quota"]} for p in previa["participantes"]
    ]
    r = api.post(reverse("proposta-list"), corpo(cenario, participantes=participantes), format="json")
    assert r.status_code == 201, r.content
    p = r.json()
    assert p["referencia"].startswith("PRP-") and p["estado_nome"] == "Em negociação"
    assert p["valor_atual"] == "230000.00" and len(p["rondas"]) == 1
    assert [x["papel_nome"] for x in p["participantes_detalhe"]] == ["Comprador", "Proprietário"]
    # Proteção contra duplicados (AT-08).
    assert api.post(reverse("proposta-list"), corpo(cenario), format="json").status_code == 400
    assert api.get(reverse("proposta-previa"), {"visita": cenario.visita.pk}).status_code == 409
    # A ficha da visita mostra a proposta gerada, em vez de «Gerar Proposta» (incidente 14).
    vis = api.get(reverse("visita-detail", args=[cenario.visita.pk])).json()
    assert vis["proposta"] == {"id": p["id"], "referencia": p["referencia"]}
    # Fotografia: mudar os proprietários do imóvel não altera a proposta (AT-11).
    cenario.imovel.proprietarios.all().delete()
    detalhe = api.get(reverse("proposta-detail", args=[p["id"]])).json()
    assert [x["nome"] for x in detalhe["participantes_detalhe"]] == ["Bruno Comprador", "Ana Proprietária"]


def test_rondas_e_estados(api, u, cenario):
    api.force_authenticate(u)
    p = api.post(reverse("proposta-list"), corpo(cenario), format="json").json()
    url = reverse("proposta-rondas", args=[p["id"]])
    r = api.post(url, {"autor": "proprietario", "valor": "245000", "condicoes": "Mantém os móveis"}, format="json")
    assert r.status_code == 201, r.content
    d = r.json()
    assert d["valor_atual"] == "245000.00" and d["ultima_ronda_autor"] == "Proprietário" and len(d["rondas"]) == 2
    assert RegistoAuditoria.objects.filter(acao="proposta.ronda").count() == 1
    # Sem o termo «ronda» (pedido do proprietário, 17/12/2026): a 1.ª é «Proposta», a do proprietário «Contraproposta».
    assert [x["designacao"] for x in d["rondas"]] == ["Proposta", "Contraproposta"]
    aceite = api.patch(
        reverse("proposta-detail", args=[p["id"]]), {"estado": v("estados_proposta", "Aceite"), "versao": d["versao"]},
        format="json",
    )  # fmt: skip
    assert aceite.status_code == 200
    # Proposta aceite já não recebe rondas.
    assert api.post(url, {"autor": "comprador", "valor": "240000"}, format="json").status_code == 400


def test_so_uma_aceite_por_imovel_e_imovel_externo(api, u, cenario):
    api.force_authenticate(u)
    corpo1 = corpo(cenario, visita=None, estado=v("estados_proposta", "Aceite"))
    assert api.post(reverse("proposta-list"), corpo1, format="json").status_code == 201
    r = api.post(
        reverse("proposta-list"), corpo(cenario, visita=None, estado=v("estados_proposta", "Aceite")), format="json"
    )
    assert r.status_code == 400 and "estado" in str(r.json())
    externo = corpo(cenario, visita=None, imovel=None, imovel_descricao="Moradia T4", imovel_localizacao="Matosinhos",
                    imovel_origem=origem("externa"))  # fmt: skip
    r = api.post(reverse("proposta-list"), externo, format="json")
    assert r.status_code == 201 and r.json()["imovel_descricao_completa"] == "Moradia T4 · Matosinhos"


def origem(cat):
    return ValorLista.objects.get(lista__chave="origens_negocio", categoria=cat).pk


def test_comprador_da_rede_ou_externo_e_transacao(api, u, cenario):
    """D-77: imóvel registado com comprador de fora → só o nome e o agente dessa categoria; sem participante
    comprador. A transação gerada herda a origem e o nome."""
    api.force_authenticate(u)
    dados = corpo(cenario, visita=None, entidade=None, cliente_origem=origem("externa"), cliente_nome="Sr. Costa")
    r = api.post(reverse("proposta-list"), dados, format="json")
    assert r.status_code == 201, r.content
    p = r.json()
    assert p["entidade"] is None and p["entidade_nome"] == "Sr. Costa" and p["cliente_origem_nome"] == "Externo"
    assert p["responsavel_comprador_nome"] == "Agente Externo Ensaio (Outra Agência Ensaio)"
    assert p["consultor_comprador"] is None
    assert p["participantes_detalhe"] == []
    api.patch(reverse("proposta-detail", args=[p["id"]]), {"versao": p["versao"],
              "estado": v("estados_proposta", "Aceite")}, format="json")  # fmt: skip
    previa = api.get(reverse("transacao-previa"), {"proposta": p["id"]}).json()
    assert previa["entidade_nome"] == "Sr. Costa"
    r = api.post(reverse("transacao-list"), {"proposta": p["id"], "angariacao": None, "valor": "230000",
                 "operacao": v("operacoes", "Venda")}, format="json")  # fmt: skip
    assert r.status_code == 201, r.content
    t = r.json()
    assert t["entidade"] is None and t["entidade_nome"] == "Sr. Costa" and t["cliente_origem_nome"] == "Externo"
    assert t["responsavel_comprador_nome"] == "Agente Externo Ensaio (Outra Agência Ensaio)"


def test_validacoes(api, u, cenario):
    api.force_authenticate(u)
    assert api.post(reverse("proposta-list"), corpo(cenario, ronda_inicial=None), format="json").status_code == 400
    sem = corpo(cenario)
    del sem["ronda_inicial"]
    assert api.post(reverse("proposta-list"), sem, format="json").status_code == 400
    mau = corpo(cenario)
    mau["ronda_inicial"] = {**mau["ronda_inicial"], "data_escritura": str(HOJE)}
    r = api.post(reverse("proposta-list"), mau, format="json")
    assert r.status_code == 400 and "data_escritura" in str(r.json())


def test_sem_acesso(api, u, cenario, criar_utilizador):
    outro = criar_utilizador(Perfil.CONSULTOR)
    api.force_authenticate(outro)
    assert api.get(reverse("proposta-previa"), {"visita": cenario.visita.pk}).status_code == 404


def test_editar_ronda(api, u, cenario):
    """D-42: uma ronda registada pode ser corrigida; os valores anteriores ficam na auditoria."""
    api.force_authenticate(u)
    p = api.post(reverse("proposta-list"), corpo(cenario), format="json").json()
    ronda = p["rondas"][0]
    r = api.patch(reverse("proposta-editar-ronda", args=[p["id"], ronda["id"]]), {"valor": "232000"}, format="json")
    assert r.status_code == 200, r.content
    d = r.json()
    assert d["valor_atual"] == "232000.00" and d["rondas"][0]["data"] == ronda["data"]
    aud = RegistoAuditoria.objects.get(acao="proposta.ronda_alterada")
    assert aud.dados["antes"] == {"valor": "230000.00"}


def test_data_de_aceitacao_e_datas_previstas(api, u, cenario):
    """D-88: a data de aceitação (hoje por omissão) não pode ser futura nem antes da última proposta/contraproposta;
    as datas previstas e a validade não podem ser anteriores ao dia da proposta/contraproposta."""
    api.force_authenticate(u)
    errada = corpo(cenario)
    errada["ronda_inicial"] = {**errada["ronda_inicial"], "data_cpcv": str(HOJE - timedelta(days=1))}
    r = api.post(reverse("proposta-list"), errada, format="json")
    assert r.status_code == 400 and "data_cpcv" in str(r.json())
    p = api.post(reverse("proposta-list"), corpo(cenario), format="json").json()
    assert p["data_aceitacao"] is None
    ronda = p["rondas"][0]
    url_ronda = reverse("proposta-editar-ronda", args=[p["id"], ronda["id"]])
    r = api.patch(url_ronda, {"validade": str(HOJE - timedelta(days=2))}, format="json")
    assert r.status_code == 400 and "validade" in r.json()
    url = reverse("proposta-detail", args=[p["id"]])
    aceite = v("estados_proposta", "Aceite")
    r = api.patch(url, {"estado": aceite, "data_aceitacao": str(HOJE + timedelta(days=1)), "versao": p["versao"]},
                  format="json")  # fmt: skip
    assert r.status_code == 400 and "data_aceitacao" in r.json()
    r = api.patch(url, {"estado": aceite, "data_aceitacao": str(HOJE - timedelta(days=1)), "versao": p["versao"]},
                  format="json")  # fmt: skip
    assert r.status_code == 400 and "última proposta" in str(r.json()["data_aceitacao"])
    r = api.patch(url, {"estado": aceite, "versao": p["versao"]}, format="json")
    assert r.status_code == 200 and r.json()["data_aceitacao"] == str(HOJE)
    # Voltar a «Em negociação» apaga a data de aceitação.
    r = api.patch(url, {"estado": v("estados_proposta", "Em negociação"), "versao": r.json()["versao"]}, format="json")
    assert r.status_code == 200 and r.json()["data_aceitacao"] is None


def test_com_transacao_continua_aceite(api, u, cenario):
    from apps.transacoes.models import Transacao

    api.force_authenticate(u)
    p = api.post(reverse("proposta-list"), corpo(cenario, estado=v("estados_proposta", "Aceite")), format="json").json()
    assert p["data_aceitacao"] == str(HOJE)
    Transacao.objects.create(proposta_id=p["id"], responsavel=u, valor=Decimal("230000"), data_cpcv=HOJE)
    url = reverse("proposta-detail", args=[p["id"]])
    r = api.patch(url, {"estado": v("estados_proposta", "Recusada"), "versao": p["versao"]}, format="json")
    assert r.status_code == 400 and "TRA-" in str(r.json()["estado"])


def test_so_visita_realizada_gera_proposta(api, u, cenario):
    """D-88: o servidor confirma que a visita está «Realizada» (não só o ecrã)."""
    api.force_authenticate(u)
    Visita.objects.filter(pk=cenario.visita.pk).update(estado_id=v("estados_visita", "Agendada"))
    assert api.get(reverse("proposta-previa"), {"visita": cenario.visita.pk}).status_code == 409
    r = api.post(reverse("proposta-list"), corpo(cenario), format="json")
    assert r.status_code == 400 and "Realizada" in str(r.json()["visita"])


def test_data_da_proposta_e_da_contraproposta(api, u, cenario):
    """D-89: a data pode ser anterior ao registo, mas não futura, nem antes da visita, nem fora de ordem; é a data de
    referência (as datas previstas contam a partir dela)."""
    api.force_authenticate(u)
    Visita.objects.filter(pk=cenario.visita.pk).update(data=HOJE - timedelta(days=20))
    antes_da_visita = corpo(cenario)
    antes_da_visita["ronda_inicial"] = {**antes_da_visita["ronda_inicial"], "data": str(HOJE - timedelta(days=21))}
    r = api.post(reverse("proposta-list"), antes_da_visita, format="json")
    assert r.status_code == 400 and "visita" in str(r.json()["ronda_inicial"])
    ok = corpo(cenario)
    ok["ronda_inicial"] = {**ok["ronda_inicial"], "data": str(HOJE - timedelta(days=15))}
    p = api.post(reverse("proposta-list"), ok, format="json").json()
    assert p["rondas"][0]["data"] == str(HOJE - timedelta(days=15))
    url = reverse("proposta-rondas", args=[p["id"]])
    futura = {"autor": "proprietario", "valor": "245000", "data": str(HOJE + timedelta(days=1))}
    assert api.post(url, futura, format="json").status_code == 400
    fora_de_ordem = {"autor": "proprietario", "valor": "245000", "data": str(HOJE - timedelta(days=16))}
    r = api.post(url, fora_de_ordem, format="json")
    assert r.status_code == 400 and "anterior" in str(r.json()["data"])
    r = api.post(url, {"autor": "proprietario", "valor": "245000", "data": str(HOJE - timedelta(days=10))},
                 format="json")  # fmt: skip
    assert r.status_code == 201, r.content
    assert r.json()["rondas"][1]["designacao"] == "Contraproposta"
    # Corrigir a 1.ª para depois da 2.ª não é possível.
    primeira = r.json()["rondas"][0]["id"]
    r = api.patch(reverse("proposta-editar-ronda", args=[p["id"], primeira]), {"data": str(HOJE - timedelta(days=9))},
                  format="json")  # fmt: skip
    assert r.status_code == 400 and "seguinte" in str(r.json()["data"])
