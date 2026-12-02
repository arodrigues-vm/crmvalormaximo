"""Menu lateral configurável (D-44): só o Administrador altera, validado, auditado e com histórico."""

import pytest

from apps.configuracao.models import MenuLateral
from apps.contas.models import Perfil
from apps.core.models import RegistoAuditoria

pytestmark = pytest.mark.django_db
URL = "/api/menu-lateral/"
MENU = {"grupos": [{"nome": "Dia a dia", "modulos": ["dashboard", "tarefas", "agenda"]},
                   {"nome": "Sistema", "modulos": ["configuracoes", "manual"]}],
        "ocultos": ["glossario"], "nomes": {"tarefas": "As minhas tarefas"}}  # fmt: skip


def test_administrador_configura_e_repoe(api, criar_utilizador):
    admin = criar_utilizador(Perfil.ADMINISTRADOR)
    api.force_authenticate(admin)
    assert api.get(URL).json() == {"estrutura": None}
    r = api.put(URL, {"estrutura": MENU}, format="json")
    assert r.status_code == 200, r.content
    assert r.json()["estrutura"]["nomes"] == {"tarefas": "As minhas tarefas"}
    assert RegistoAuditoria.objects.filter(acao="menu.alterado").exists()
    assert MenuLateral.objects.get().historico.count() == 1
    assert api.delete(URL).json() == {"estrutura": None} and not MenuLateral.objects.exists()


@pytest.mark.parametrize("mau", [
    {"grupos": []},
    {"grupos": [{"nome": "", "modulos": []}]},
    {"grupos": [{"nome": "A", "modulos": ["inexistente"]}]},
    {"grupos": [{"nome": "A", "modulos": ["tarefas"]}, {"nome": "B", "modulos": ["tarefas"]}]},
    {"grupos": [{"nome": "A", "modulos": []}], "ocultos": ["configuracoes"]},
    {"grupos": [{"nome": "A", "modulos": []}], "nomes": {"tarefas": "x" * 61}},
])  # fmt: skip
def test_validacao(api, criar_utilizador, mau):
    api.force_authenticate(criar_utilizador(Perfil.ADMINISTRADOR))
    assert api.put(URL, {"estrutura": mau}, format="json").status_code == 400


def test_so_o_administrador_altera_mas_todos_leem(api, criar_utilizador, equipa_norte):
    api.force_authenticate(criar_utilizador(Perfil.CONSULTOR, equipa_norte))
    assert api.get(URL).status_code == 200
    assert api.put(URL, {"estrutura": MENU}, format="json").status_code == 403
