"""Transações (F3-05/F3-06, AT-09, AT-11, D-47)."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.angariacoes.models import Angariacao
from apps.configuracao.models import ValorLista
from apps.contas.models import Perfil
from apps.core.models import RegistoAuditoria
from apps.entidades.models import Entidade
from apps.imoveis.models import Imovel, Proprietario
from apps.propostas.models import Participante, Proposta, Ronda
from apps.transacoes.models import Transacao

pytestmark = pytest.mark.django_db
HOJE = timezone.localdate()


def v(lista, nome):
    return ValorLista.objects.get(lista__chave=lista, nome=nome)


def estado(nome):
    return v("estados_transacao", nome).pk


@pytest.fixture
def u(criar_utilizador, equipa_norte):
    return criar_utilizador(Perfil.CONSULTOR, equipa_norte)


@pytest.fixture
def cenario(u):
    comprador = Entidade.objects.create(nome="Bruno Comprador", responsavel=u)
    dona = Entidade.objects.create(nome="Ana Proprietária", responsavel=u)
    imovel = Imovel.objects.create(
        responsavel=u, localidade="Maia", preco=Decimal("250000"), operacao=v("operacoes", "Venda"),
        estado_comercializacao=v("estados_comercializacao", "Disponível"),
    )  # fmt: skip
    Proprietario.objects.create(imovel=imovel, entidade=dona, quota=100)
    cmi = Angariacao.objects.create(imovel=imovel, responsavel=u, operacao=v("operacoes", "Venda"))
    proposta = Proposta.objects.create(
        imovel=imovel, entidade=comprador, responsavel=u, consultor_comprador=u, consultor_imovel=u,
        estado=v("estados_proposta", "Aceite"),
    )  # fmt: skip
    Participante.objects.create(proposta=proposta, entidade=comprador, papel=v("papeis_participante", "Comprador"))
    Participante.objects.create(
        proposta=proposta, entidade=dona, papel=v("papeis_participante", "Proprietário"), quota=100, ordem=1
    )
    Ronda.objects.create(
        proposta=proposta, numero=1, autor="comprador", data=HOJE, valor=Decimal("235000"),
        sinal_valor=Decimal("10"), sinal_unidade="percentagem", data_cpcv=HOJE + timedelta(days=20),
        data_escritura=HOJE + timedelta(days=80),
    )  # fmt: skip

    class C:
        pass

    C.comprador, C.dona, C.imovel, C.cmi, C.proposta = comprador, dona, imovel, cmi, proposta
    return C


def gerar(api, c, **extra):
    corpo = {"proposta": c.proposta.pk, "angariacao": c.cmi.pk, "valor": "235000", **extra}
    return api.post(reverse("transacao-list"), corpo, format="json")


def mudar(api, t, nome, **extra):
    return api.post(reverse("transacao-mudar-estado", args=[t["id"]]), {"estado": estado(nome), **extra}, format="json")


def test_previa_so_de_proposta_aceite_e_sem_gravar(api, u, cenario):
    api.force_authenticate(u)
    url = reverse("transacao-previa")
    cenario.proposta.estado = v("estados_proposta", "Em negociação")
    cenario.proposta.save()
    r = api.get(url, {"proposta": cenario.proposta.pk})
    assert r.status_code == 409 and r.json()["codigo"] == "nao_aceite"
    cenario.proposta.estado = v("estados_proposta", "Aceite")
    cenario.proposta.save()
    d = api.get(url, {"proposta": cenario.proposta.pk}).json()
    assert d["valor"] == "235000.00" and d["sinal_unidade"] == "percentagem"
    assert d["cmi_sugerido"] == cenario.cmi.pk and len(d["cmis"]) == 1
    assert [p["nome"] for p in d["participantes"]] == ["Bruno Comprador", "Ana Proprietária"]
    assert Transacao.objects.count() == 0


def test_gerar_exige_cmi_expresso_e_nao_duplica(api, u, cenario):
    api.force_authenticate(u)
    r = api.post(reverse("transacao-list"), {"proposta": cenario.proposta.pk, "valor": "1"}, format="json")
    assert r.status_code == 400 and "angariacao" in r.json()  # o imóvel tem CMI: escolha expressa
    outro = Angariacao.objects.create(imovel=Imovel.objects.create(responsavel=u), responsavel=u)
    assert gerar(api, cenario, angariacao=outro.pk).status_code == 400  # CMI de outro imóvel
    r = gerar(api, cenario)
    assert r.status_code == 201, r.content
    t = r.json()
    assert t["referencia"].startswith("TRA-") and t["estado_nome"] == "Em preparação"
    assert t["imovel"] == cenario.imovel.pk and t["entidade"] == cenario.comprador.pk
    assert t["operacao_categoria"] == "venda" and t["responsavel_imovel_nome"] == u.nome
    assert [p["nome"] for p in t["participantes_detalhe"]] == ["Bruno Comprador", "Ana Proprietária"]
    assert gerar(api, cenario).status_code == 400
    previa = api.get(reverse("transacao-previa"), {"proposta": cenario.proposta.pk})
    assert previa.status_code == 409 and previa.json()["transacao"] == t["id"]
    assert RegistoAuditoria.objects.filter(acao="transacao.criado").exists()


def test_participantes_historicos_estaveis(api, u, cenario):
    """AT-11: mudanças posteriores na proposta ou no imóvel não reescrevem a transação."""
    api.force_authenticate(u)
    t = gerar(api, cenario).json()
    Participante.objects.filter(proposta=cenario.proposta, entidade=cenario.dona).delete()
    Proprietario.objects.filter(imovel=cenario.imovel).delete()
    r = api.get(reverse("transacao-detail", args=[t["id"]]))
    assert [p["nome"] for p in r.json()["participantes_detalhe"]] == ["Bruno Comprador", "Ana Proprietária"]


def test_estados_e_efeitos_confirmaveis(api, u, cenario):
    api.force_authenticate(u)
    t = gerar(api, cenario).json()
    assert mudar(api, t, "CPCV assinado").status_code == 400  # falta a data do CPCV
    assert mudar(api, t, "CPCV assinado", data_cpcv=str(HOJE + timedelta(days=1))).status_code == 400  # futuro
    r = mudar(api, t, "CPCV assinado", data_cpcv=str(HOJE))
    assert r.status_code == 200 and r.json()["estado_nome"] == "CPCV assinado"
    assert mudar(api, t, "Concluída").status_code == 400  # falta a data da escritura
    efeitos = api.get(reverse("transacao-efeitos", args=[t["id"]]), {"estado": estado("Concluída")}).json()
    assert {e["chave"] for e in efeitos if not e["chave"].startswith("tarefa_")} == {"imovel_estado", "cmi_concluir"}
    # Só se aplica o que foi confirmado: o CMI fica como estava.
    r = mudar(api, t, "Concluída", data_escritura=str(HOJE), efeitos=["imovel_estado"])
    assert r.status_code == 200, r.content
    cenario.imovel.refresh_from_db()
    cenario.cmi.refresh_from_db()
    assert cenario.imovel.estado_comercializacao.nome == "Vendido"
    assert cenario.cmi.situacao == Angariacao.Situacao.EM_CURSO
    assert api.delete(reverse("transacao-detail", args=[t["id"]])).status_code == 400  # concluída
    # Reabrir: exige motivo e propõe desfazer o que foi aplicado.
    assert mudar(api, t, "Em preparação").status_code == 400
    efeitos = api.get(reverse("transacao-efeitos", args=[t["id"]]), {"estado": estado("Em preparação")}).json()
    assert [e["chave"] for e in efeitos] == ["desfazer_imovel_estado"]
    r = mudar(api, t, "Em preparação", motivo="Escritura anulada", efeitos=["desfazer_imovel_estado"])
    assert r.status_code == 200
    cenario.imovel.refresh_from_db()
    assert cenario.imovel.estado_comercializacao.nome == "Disponível"
    assert r.json()["efeitos_aplicados"][0]["revertido"] is True
    assert mudar(api, t, "Cancelada").status_code == 400  # motivo obrigatório
    assert mudar(api, t, "Cancelada", motivo="Desistência").json()["estado_nome"] == "Cancelada"


def test_escritura_marcada_nao_no_passado_nem_antes_do_cpcv(api, u, cenario):
    """Piloto, incidente 15: a escritura marcada não pode ser anterior a hoje nem ao CPCV."""
    api.force_authenticate(u)
    cenario.proposta.rondas.update(data=HOJE - timedelta(days=10))
    t = gerar(api, cenario).json()
    assert mudar(api, t, "CPCV assinado", data_cpcv=str(HOJE - timedelta(days=3))).status_code == 200
    r = mudar(api, t, "Escritura marcada", data_escritura_prevista=str(HOJE - timedelta(days=2)))
    assert r.status_code == 400 and "anterior a hoje" in str(r.json()["data_escritura_prevista"])
    r = mudar(api, t, "Escritura marcada", data_escritura_prevista=str(HOJE + timedelta(days=30)))
    assert r.status_code == 200 and r.json()["estado_nome"] == "Escritura marcada"
    # A escritura efetiva também não pode ser antes do CPCV.
    r = mudar(api, t, "Concluída", data_escritura=str(HOJE - timedelta(days=5)))
    assert r.status_code == 400 and "CPCV" in str(r.json()["data_escritura"])
    assert mudar(api, t, "Concluída", data_escritura=str(HOJE)).status_code == 200


def test_arrendamento_sem_cpcv_e_imovel_nao_registado_sem_cmi(api, u, cenario):
    api.force_authenticate(u)
    externa = Proposta.objects.create(
        imovel_descricao="Moradia T4", entidade=cenario.comprador, responsavel=u,
        estado=v("estados_proposta", "Aceite"),
    )  # fmt: skip
    r = api.post(reverse("transacao-list"), {"proposta": externa.pk, "valor": "900"}, format="json")
    assert r.status_code == 400 and "operacao" in r.json()
    arrendamento = v("operacoes", "Arrendamento").pk
    r = api.post(
        reverse("transacao-list"), {"proposta": externa.pk, "valor": "900", "operacao": arrendamento}, format="json"
    )
    assert r.status_code == 201, r.content
    t = r.json()
    assert t["angariacao"] is None and t["imovel_descricao_completa"] == "Moradia T4"
    assert mudar(api, t, "CPCV assinado", data_cpcv=str(HOJE)).status_code == 400
    assert mudar(api, t, "Concluída", data_escritura=str(HOJE)).status_code == 200


def test_sem_acesso_a_proposta(api, u, cenario, criar_utilizador, equipa_sul):
    outro = criar_utilizador(Perfil.CONSULTOR, equipa_sul)
    api.force_authenticate(outro)
    assert api.get(reverse("transacao-previa"), {"proposta": cenario.proposta.pk}).status_code == 404
    assert gerar(api, cenario).status_code == 400


def test_datas_efetivas_nao_antes_da_proposta_aceite(api, u, cenario):
    """Piloto, incidente 16: o CPCV e a escritura nunca podem ser anteriores à data da proposta aceite."""
    api.force_authenticate(u)
    cenario.proposta.rondas.update(data=HOJE - timedelta(days=5))
    t = gerar(api, cenario).json()
    r = mudar(api, t, "CPCV assinado", data_cpcv=str(HOJE - timedelta(days=6)))
    assert r.status_code == 400 and "aceitação da proposta" in str(r.json()["data_cpcv"])
    assert mudar(api, t, "CPCV assinado", data_cpcv=str(HOJE - timedelta(days=5))).status_code == 200
    # Também ao editar a transação.
    url = reverse("transacao-detail", args=[t["id"]])
    versao = api.get(url).json()["versao"]
    r = api.patch(url, {"data_escritura": str(HOJE - timedelta(days=30)), "versao": versao}, format="json")
    assert r.status_code == 400
    r = api.patch(url, {"data_cpcv": str(HOJE - timedelta(days=9)), "versao": versao}, format="json")
    assert r.status_code == 400 and "aceitação da proposta" in str(r.json()["data_cpcv"])


def test_cpcv_e_opcional_e_data_de_aceitacao(api, u, cenario):
    """D-88: pode ir-se direto à escritura (sem CPCV); as datas contam a partir da data de aceitação."""
    api.force_authenticate(u)
    cenario.proposta.rondas.update(data=HOJE - timedelta(days=10), data_cpcv=None, data_escritura=None)
    Proposta.objects.filter(pk=cenario.proposta.pk).update(data_aceitacao=HOJE - timedelta(days=4))
    t = gerar(api, cenario).json()
    url = reverse("transacao-detail", args=[t["id"]])
    r = api.patch(url, {"data_cpcv_prevista": str(HOJE - timedelta(days=5)), "versao": t["versao"]}, format="json")
    assert r.status_code == 400 and "aceitação da proposta (" in str(r.json()["data_cpcv_prevista"])
    previstas = {"data_cpcv_prevista": str(HOJE + timedelta(days=9)), "data_escritura_prevista": str(HOJE)}
    r = api.patch(url, {**previstas, "versao": t["versao"]}, format="json")
    assert r.status_code == 400 and "data_escritura_prevista" in r.json()
    # Sem CPCV: Em preparação → Escritura marcada → Concluída.
    r = mudar(api, t, "Escritura marcada", data_escritura_prevista=str(HOJE + timedelta(days=3)))
    assert r.status_code == 200, r.content
    r = mudar(api, t, "Concluída", data_escritura=str(HOJE - timedelta(days=5)))  # antes da aceitação
    assert r.status_code == 400
    r = mudar(api, t, "Concluída", data_escritura=str(HOJE - timedelta(days=4)))
    assert r.status_code == 200 and r.json()["data_cpcv"] is None


def test_propoe_atualizar_a_transacao_quando_a_proposta_muda(api, u, cenario):
    """D-88: corrigir a proposta não altera a transação sozinho; o CRM mostra as diferenças e só aplica as
    escolhidas."""
    api.force_authenticate(u)
    t = gerar(api, cenario, data_cpcv_prevista=str(HOJE + timedelta(days=20)), sinal_valor="10",
              sinal_unidade="percentagem").json()  # fmt: skip
    url_dif = reverse("transacao-diferencas-proposta", args=[t["id"]])
    assert api.get(url_dif).json() == [{
        "chave": "data_escritura_prevista", "nome": "Data prevista da escritura", "transacao": "—",
        "proposta": f"{HOJE + timedelta(days=80):%d/%m/%Y}",
        "valores": {"data_escritura_prevista": str(HOJE + timedelta(days=80))},
    }]  # fmt: skip
    ronda = cenario.proposta.rondas.get()
    r = api.patch(reverse("proposta-editar-ronda", args=[cenario.proposta.pk, ronda.pk]),
                  {"data_cpcv": None, "valor": "240000"}, format="json")  # fmt: skip
    assert r.status_code == 200, r.content
    assert api.get(reverse("transacao-detail", args=[t["id"]])).json()["data_cpcv_prevista"] is not None
    difs = {x["chave"]: x for x in api.get(url_dif).json()}
    assert set(difs) == {"valor", "data_cpcv_prevista", "data_escritura_prevista"}
    assert difs["valor"]["transacao"] == "235 000,00 €" and difs["valor"]["proposta"] == "240 000,00 €"
    url = reverse("transacao-atualizar-da-proposta", args=[t["id"]])
    assert api.post(url, {"campos": ["inexistente"]}, format="json").status_code == 400
    r = api.post(url, {"campos": ["data_cpcv_prevista", "valor"]}, format="json")
    assert r.status_code == 200, r.content
    d = r.json()
    assert d["data_cpcv_prevista"] is None and d["valor"] == "240000.00" and d["data_escritura_prevista"] is None
    assert [x["chave"] for x in api.get(url_dif).json()] == ["data_escritura_prevista"]
    assert RegistoAuditoria.objects.filter(acao="transacao.atualizada_da_proposta").count() == 1
    # Concluída: deixa de propor.
    assert mudar(api, t, "Concluída", data_escritura=str(HOJE)).status_code == 200
    assert api.get(url_dif).json() == []


def test_eliminar_com_motivo_desfaz_so_o_confirmado(api, u, cenario):
    """D-89: eliminar exige motivo; uma concluída pode ser eliminada e propõe desfazer as alterações; com comissão
    ativa não se elimina."""
    api.force_authenticate(u)
    t = gerar(api, cenario).json()
    assert (
        mudar(api, t, "Concluída", data_escritura=str(HOJE), efeitos=["imovel_estado", "cmi_concluir"]).status_code
        == 200
    )
    url = reverse("transacao-detail", args=[t["id"]])
    r = api.delete(url, {}, format="json")
    assert r.status_code == 400 and "motivo" in r.json()
    antes = api.get(reverse("transacao-antes-de-eliminar", args=[t["id"]])).json()
    assert antes["comissao"] is None
    assert {e["chave"] for e in antes["efeitos"]} == {"desfazer_imovel_estado", "desfazer_cmi_concluir"}
    from apps.comissoes.models import Comissao

    c = Comissao.objects.create(transacao_id=t["id"], responsavel=u)
    r = api.delete(url, {"motivo": "Registo em duplicado"}, format="json")
    assert r.status_code == 400 and c.referencia in r.json()["detail"]
    c.enviar_para_lixeira(u)
    r = api.delete(url, {"motivo": "Registo em duplicado", "efeitos": ["desfazer_imovel_estado"]}, format="json")
    assert r.status_code == 204, r.content
    cenario.imovel.refresh_from_db()
    cenario.cmi.refresh_from_db()
    assert cenario.imovel.estado_comercializacao.nome == "Disponível"
    assert cenario.cmi.situacao == Angariacao.Situacao.CONCLUIDA  # não confirmado: fica como estava
    assert Transacao.objects.get(pk=t["id"]).eliminado_em is not None
    reg = RegistoAuditoria.objects.get(acao="transacao.lixeira")
    assert reg.dados["motivo"] == "Registo em duplicado"


def test_regime_do_negocio_pleno_ou_partilha():
    """D-93: pleno = transação de angariação + transação de venda; partilha = só uma."""
    t = Transacao(consultor_imovel_id=1, consultor_comprador_id=2)
    assert t.regime_negocio == {
        "tipo": "pleno", "nome": "Pleno", "n_transacoes": 2,
        "componentes": [{"lado": "angariacao", "nome": "Angariação"}, {"lado": "venda", "nome": "Venda"}],
    }  # fmt: skip
    t = Transacao(consultor_imovel_id=None, consultor_comprador_id=2)
    assert (t.regime_negocio["nome"], t.regime_negocio["n_transacoes"]) == ("Partilha", 1)
    t = Transacao(consultor_imovel_id=None, consultor_comprador_id=None)  # responsáveis por indicar
    assert (t.regime_negocio["tipo"], t.regime_negocio["n_transacoes"]) == ("nenhuma", 0)
