"""F5-05 — RGPD: exportação dos dados pessoais, anonimização controlada, regras de conservação. Dados fictícios."""

import json

import pytest

from apps.configuracao.models import Parametro
from apps.contas.models import Perfil
from apps.core.models import Interacao, RegistoAuditoria
from apps.entidades.models import Entidade, TelefoneEntidade
from apps.oportunidades.models import Oportunidade
from apps.rgpd.models import RegraConservacao

pytestmark = pytest.mark.django_db


@pytest.fixture
def admin(criar_utilizador):
    return criar_utilizador(Perfil.ADMINISTRADOR)


@pytest.fixture
def rita(admin):
    e = Entidade.objects.create(nome="Rita", apelido="Ficticia", nif="123456789", email="rita@exemplo.pt",
                                responsavel=admin)  # fmt: skip
    TelefoneEntidade.objects.create(entidade=e, numero="912345678", numero_e164="+351912345678", principal=True)
    Oportunidade.objects.create(entidade=e, responsavel=admin)
    return e


def test_exportar_dados_pessoais(api, admin, rita, criar_utilizador, equipa_sul):
    api.force_authenticate(admin)
    r = api.get(f"/api/rgpd/entidades/{rita.pk}/exportar/")
    assert r.status_code == 200 and "attachment" in r["Content-Disposition"]
    d = json.loads(r.content)
    assert d["entidade"]["email"] == "rita@exemplo.pt" and len(d["oportunidades"]) == 1
    assert RegistoAuditoria.objects.filter(acao="entidade.dados_exportados").exists()
    api.force_authenticate(criar_utilizador(Perfil.CONSULTOR, equipa_sul))
    assert api.get(f"/api/rgpd/entidades/{rita.pk}/exportar/").status_code == 404


def test_anonimizar_so_com_parametro_confirmacao_e_sem_obrigacoes(api, admin, rita):
    api.force_authenticate(admin)
    url = f"/api/rgpd/entidades/{rita.pk}/anonimizacao/"
    assert api.get(url).json() == {"ativa": False, "bloqueios": {}, "ligados": {"Oportunidades": 1}}
    assert api.post(url, {"confirmacao": rita.referencia}, format="json").status_code == 400  # desligada
    Parametro.objects.update_or_create(chave="rgpd_anonimizacao_ativa", defaults={"valor": True})
    assert api.post(url, {"confirmacao": "ENT-999999"}, format="json").status_code == 400  # confirmação errada
    from apps.configuracao.models import ValorLista

    canal = ValorLista.objects.filter(lista__chave="tipos_interacao").first()
    Interacao.objects.create(tipo_conteudo_id=_ct(Entidade), objeto_id=rita.pk, resumo="Ligou a Rita, NIF 123",
                             tipo=canal, momento="2026-01-01T10:00:00Z", criado_por=admin)  # fmt: skip
    r = api.post(url, {"confirmacao": rita.referencia.lower()}, format="json")
    assert r.status_code == 200, r.content
    rita.refresh_from_db()
    assert rita.nome == "Anonimizado" and rita.email == "" and rita.nif == "" and rita.oposicao_marketing
    assert not TelefoneEntidade.objects.filter(entidade=rita).exists()
    assert rita.historico.count() == 0 and Interacao.objects.get().resumo == "[anonimizado]"
    assert Oportunidade.objects.get().entidade == rita  # nada apagado em cascata
    assert not RegistoAuditoria.objects.filter(descricao__icontains="Ficticia").exists()
    assert RegistoAuditoria.objects.filter(acao="entidade.anonimizada").exists()


def test_obrigacao_de_conservar_bloqueia(api, admin, rita):
    from apps.propostas.models import Proposta

    Parametro.objects.update_or_create(chave="rgpd_anonimizacao_ativa", defaults={"valor": True})
    Proposta.objects.create(entidade=rita, responsavel=admin, imovel_descricao="T2 (ficticio)")
    api.force_authenticate(admin)
    url = f"/api/rgpd/entidades/{rita.pk}/anonimizacao/"
    assert "Propostas" in api.get(url).json()["bloqueios"]
    r = api.post(url, {"confirmacao": rita.referencia}, format="json")
    assert r.status_code == 400 and "obrigação de conservar" in r.json()["detail"]


def test_regras_sem_prazos_inventados_e_relatorio(api, admin, criar_utilizador, equipa_norte):
    assert RegraConservacao.objects.count() == 6 and not RegraConservacao.objects.exclude(prazo_meses=None).exists()
    api.force_authenticate(admin)
    r = RegraConservacao.objects.get(chave="auditoria")
    url = f"/api/rgpd/regras/{r.pk}/"
    assert api.patch(url, {"ativa": True, "prazo_meses": 1}, format="json").status_code == 400  # falta a base legal
    x = api.patch(url, {"ativa": True, "prazo_meses": 1, "base_legal": "Exemplo (ensaio)",
                        "fonte_validacao": "Jurista (ensaio)"}, format="json")  # fmt: skip
    assert x.status_code == 200 and x.json()["validada_por_nome"] == admin.nome
    RegistoAuditoria.objects.create(acao="teste.antigo")
    RegistoAuditoria.objects.filter(acao="teste.antigo").update(momento="2020-01-01T00:00:00Z")
    rel = {r["chave"]: r for r in api.get("/api/rgpd/relatorio/").json()}
    assert rel["auditoria"]["total"] >= 1 and rel["contactos_sem_negocio"]["total"] is None
    assert RegistoAuditoria.objects.filter(acao="teste.antigo").exists()  # o relatório não apaga nada
    api.force_authenticate(criar_utilizador(Perfil.CONSULTOR, equipa_norte))
    assert api.patch(url, {"prazo_meses": 2}, format="json").status_code == 403


def _ct(modelo):
    from django.contrib.contenttypes.models import ContentType

    return ContentType.objects.get_for_model(modelo).pk
