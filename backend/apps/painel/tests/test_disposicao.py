"""Tamanho dos quadros do Dashboard e disposição de partida por perfil (solução A, decisão D-61)."""

import pytest
from django.urls import reverse

from apps.comissoes.tests.test_api import pessoas  # noqa: F401 — fixture
from apps.contas.models import Perfil
from apps.core.models import RegistoAuditoria
from apps.painel.models import PainelPerfil
from apps.painel.servicos import WIDGETS

pytestmark = pytest.mark.django_db


def test_largura_e_altura_por_quadro(api, pessoas):  # noqa: F811
    api.force_authenticate(pessoas.ana)
    inicial = api.get(reverse("painel")).json()
    por_chave = {w["chave"]: w for w in inicial["widgets"]}
    assert por_chave["o_meu_dia"]["largura"] == "1" and por_chave["alertas"]["largura"] == "1/3"
    assert all(w["altura"] == "auto" for w in inicial["widgets"])
    assert [o["valor"] for o in inicial["larguras"]] == ["1/4", "1/3", "1/2", "2/3", "3/4", "1"]
    escolha = [{"chave": "alertas", "ativo": True, "largura": "1/2", "altura": "grande"}]
    r = api.put(reverse("painel"), {"widgets": escolha, "contadores": []}, format="json")
    assert r.status_code == 200, r.content
    assert {k: r.json()["widgets"][0][k] for k in ("chave", "largura", "altura")} == {
        "chave": "alertas", "largura": "1/2", "altura": "grande"}  # fmt: skip
    for mau in ({"largura": "5/7"}, {"altura": "enorme"}):
        w = [{"chave": "alertas", "ativo": True, **mau}]
        assert api.put(reverse("painel"), {"widgets": w, "contadores": []}, format="json").status_code == 400


def test_disposicao_de_partida_por_perfil(api, pessoas):  # noqa: F811
    url = reverse("painel-perfil", args=[Perfil.CONSULTOR])
    # Só o Administrador.
    api.force_authenticate(pessoas.ana)
    assert api.get(url).status_code == 403
    assert api.put(url, {"widgets": [], "contadores": []}, format="json").status_code == 403
    api.force_authenticate(pessoas.admin)
    assert api.get(reverse("painel-perfil", args=["desconhecido"])).status_code == 404
    base = api.get(url).json()
    assert base["personalizado"] is False and len(base["widgets"]) == len(WIDGETS)
    escolha = [{"chave": "tarefas", "ativo": True, "titulo": "Hoje", "largura": "2/3", "altura": "media"},
               {"chave": "marketing", "ativo": False}]  # fmt: skip
    r = api.put(url, {"widgets": escolha, "contadores": ["imoveis"]}, format="json")
    assert r.status_code == 200, r.content
    assert RegistoAuditoria.objects.filter(acao="painel_perfil.alterado").exists()
    assert PainelPerfil.objects.get(perfil=Perfil.CONSULTOR).historico.exists()

    # Um consultor sem escolha própria parte da disposição do perfil.
    api.force_authenticate(pessoas.ana)
    d = api.get(reverse("painel")).json()
    assert d["origem"] == "perfil" and d["personalizado"] is False
    assert d["widgets"][0] | {"nome": "", "descricao": ""} == {
        "chave": "tarefas", "ativo": True, "titulo": "Hoje", "largura": "2/3", "altura": "media",
        "nome": "", "descricao": "", "fundo": "normal", "fundo_campos": "normal", "fundos": {}}  # fmt: skip
    assert d["contadores"] == ["imoveis"]
    # Ajusta à sua maneira; «Repor o inicial» volta à do perfil.
    api.put(reverse("painel"), {"widgets": [{"chave": "alertas", "ativo": True}], "contadores": []}, format="json")
    assert api.get(reverse("painel")).json()["origem"] == "pessoal"
    assert api.post(reverse("painel-repor")).json()["widgets"][0]["chave"] == "tarefas"

    # Outros perfis não são afetados; repor o perfil volta à de origem.
    api.force_authenticate(pessoas.admin)
    assert api.get(reverse("painel")).json()["origem"] == "sistema"
    assert api.delete(url).json()["personalizado"] is False
    assert RegistoAuditoria.objects.filter(acao="painel_perfil.reposto").exists()
    api.force_authenticate(pessoas.ana)
    assert api.get(reverse("painel")).json()["origem"] == "sistema"


def test_aplicar_a_quem_ja_personalizou(api, pessoas):  # noqa: F811
    """Quem já personalizou mantém o seu, a menos que o Administrador aplique o do perfil a todos."""
    api.force_authenticate(pessoas.ana)
    api.put(reverse("painel"), {"widgets": [{"chave": "alertas", "ativo": True}], "contadores": []}, format="json")
    api.force_authenticate(pessoas.admin)
    url = reverse("painel-perfil", args=[Perfil.CONSULTOR])
    assert api.get(url).json()["pessoais"] == 1
    escolha = {"widgets": [{"chave": "tarefas", "ativo": True}, {"chave": "alertas", "ativo": False}],
               "contadores": []}  # fmt: skip
    assert api.put(url, escolha, format="json").json()["pessoais"] == 1
    api.force_authenticate(pessoas.ana)
    d = api.get(reverse("painel")).json()
    assert d["origem"] == "pessoal" and d["perfil_definido"] is True  # o ecrã avisa e oferece «Repor o inicial»

    api.force_authenticate(pessoas.admin)
    r = api.put(url, {**escolha, "aplicar_a_todos": True}, format="json").json()
    assert r["pessoais"] == 0
    assert RegistoAuditoria.objects.filter(acao="painel_perfil.aplicado_a_todos").exists()
    api.force_authenticate(pessoas.ana)
    d = api.get(reverse("painel")).json()
    assert d["origem"] == "perfil" and d["widgets"][0]["chave"] == "tarefas"
    assert next(w for w in d["widgets"] if w["chave"] == "alertas")["ativo"] is False


def test_fundos_dos_quadros_e_dos_campos(api, pessoas):  # noqa: F811
    api.force_authenticate(pessoas.ana)
    inicial = api.get(reverse("painel")).json()
    assert {"normal", "dourado", "marinho"} <= {f["valor"] for f in inicial["fundos"]}
    assert all(w["fundo"] == "normal" and w["fundo_campos"] == "normal" for w in inicial["widgets"])
    escolha = [
        {"chave": "alertas", "ativo": True, "fundo": "vermelho", "fundo_campos": "marinho"},
        {"chave": "contadores", "ativo": True, "fundos": {"imoveis": "verde", "visitas": "normal"}},
    ]
    r = api.put(reverse("painel"), {"widgets": escolha, "contadores": ["imoveis"]}, format="json")
    assert r.status_code == 200, r.content
    w = {x["chave"]: x for x in r.json()["widgets"]}
    assert (w["alertas"]["fundo"], w["alertas"]["fundo_campos"]) == ("vermelho", "marinho")
    assert w["contadores"]["fundos"] == {"imoveis": "verde"}  # «normal» não se guarda
    for mau in ({"fundo": "fluorescente"}, {"fundos": {"nao_existe": "verde"}}, {"fundos": {"imoveis": "x"}}):
        corpo = {"widgets": [{"chave": "contadores", "ativo": True, **mau}], "contadores": []}
        assert api.put(reverse("painel"), corpo, format="json").status_code == 400
    # Também na disposição de partida do perfil.
    api.force_authenticate(pessoas.admin)
    url = reverse("painel-perfil", args=[Perfil.CONSULTOR])
    r = api.put(url, {"widgets": [{"chave": "tarefas", "ativo": True, "fundo": "dourado"}], "contadores": []},
                format="json")  # fmt: skip
    assert r.json()["widgets"][0]["fundo"] == "dourado"


def test_paleta_alargada_suaves_e_fortes(api, pessoas):  # noqa: F811
    """D-75: mais cores, separadas em tons suaves e fortes; as chaves antigas mantêm-se."""
    api.force_authenticate(pessoas.ana)
    fundos = {f["valor"]: f for f in api.get(reverse("painel")).json()["fundos"]}
    antigas = {"normal", "dourado", "azul", "verde", "vermelho", "laranja", "roxo", "cinzento", "marinho"}
    assert antigas <= set(fundos) and len(fundos) >= 20
    assert fundos["marinho"]["forte"] and fundos["bordeaux"]["forte"] and not fundos["rosa"]["forte"]
    escolha = [
        {"chave": "alertas", "ativo": True, "fundo": "bordeaux", "fundo_campos": "turquesa"},
        {"chave": "contadores", "ativo": True, "fundos": {"imoveis": "petroleo"}},
    ]
    r = api.put(reverse("painel"), {"widgets": escolha, "contadores": ["imoveis"]}, format="json")
    assert r.status_code == 200, r.content
    w = {x["chave"]: x for x in r.json()["widgets"]}
    assert (w["alertas"]["fundo"], w["alertas"]["fundo_campos"]) == ("bordeaux", "turquesa")
    assert w["contadores"]["fundos"] == {"imoveis": "petroleo"}


def test_cada_cor_tem_estilo_no_ecra():
    """Cada cor do servidor tem a sua regra no CSS do ecrã (para quadros e para campos)."""
    from pathlib import Path

    from apps.painel.cores import FUNDOS

    css = (Path(__file__).resolve().parents[4] / "frontend" / "src" / "estilos.css").read_text()
    for k in FUNDOS:
        if k != "normal":
            assert f".fundo-{k} {{" in css and f".campos-{k} {{" in css, k


def test_cores_vem_da_lista_configuravel(api, pessoas):  # noqa: F811
    """D-76: nomes, ordem e cores disponíveis vêm da lista «Cores do Dashboard»; desativar não estraga o que já
    estava guardado, mas deixa de se poder escolher."""
    from django.db import models

    from apps.configuracao.models import ValorLista

    api.force_authenticate(pessoas.ana)
    escolha = [{"chave": "alertas", "ativo": True, "fundo": "rosa"}]
    assert api.put(reverse("painel"), {"widgets": escolha, "contadores": []}, format="json").status_code == 200
    cores = ValorLista.objects.filter(lista__chave="cores_dashboard")
    cores.update(ordem=models.F("ordem") + 1)
    cores.filter(categoria="lima").update(nome="Pistáchio", ordem=0)
    cores.filter(categoria__in=["rosa", "grafite"]).update(ativo=False)
    fundos = api.get(reverse("painel")).json()["fundos"]
    assert [f["valor"] for f in fundos[:2]] == ["normal", "lima"] and fundos[1]["nome"] == "Pistáchio"
    valores = {f["valor"] for f in fundos}
    assert "grafite" not in valores and "rosa" in valores  # a já guardada continua a aparecer
    # Manter a guardada é permitido; escolher uma desativada não.
    assert api.put(reverse("painel"), {"widgets": escolha, "contadores": []}, format="json").status_code == 200
    mau = [{"chave": "alertas", "ativo": True, "fundo": "rosa", "fundo_campos": "grafite"}]
    r = api.put(reverse("painel"), {"widgets": mau, "contadores": []}, format="json")
    assert r.status_code == 400 and "Grafite" in str(r.json())
