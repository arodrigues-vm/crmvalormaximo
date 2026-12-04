"""Campos acrescentados nas listas e filtros, e campos calculados (D-67)."""

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.configuracao.calculos import ErroFormula, validar_formula
from apps.contas.models import Perfil
from apps.entidades.models import Entidade
from apps.imoveis.models import Imovel

pytestmark = pytest.mark.django_db

CAMPOS = reverse("campos-personalizados")


def criar_campo(api, ecra="imoveis", esperado=201, **dados):
    r = api.post(CAMPOS, {"ecra": ecra, **dados}, format="json")
    assert r.status_code == esperado, r.content
    return r.json()


@pytest.fixture
def admin(api, criar_utilizador):
    u = criar_utilizador(Perfil.ADMINISTRADOR)
    api.force_authenticate(u)
    return u


def test_formula_so_aceita_o_permitido():
    assert validar_formula("imoveis", "[preco]  /  [area_util]") == "[preco] / [area_util]"
    for mau, texto in [
        ("", "Escreva"),
        ("[preco] ** 2", "só pode ter"),
        ("__import__('os')", "só pode ter"),
        ("preco * 2", "Palavra desconhecida"),
        ("[nao_existe] + 1", "não existe"),
        ("[preco] + hoje", "datas"),
        ("hoje", "resultado tem de ser um número"),
        ("[preco] * (2", "bem escrita"),
        ("[referencia] + 1", "não existe"),  # texto: não é número nem data
    ]:
        with pytest.raises(ErroFormula, match=texto):
            validar_formula("imoveis", mau)


def test_campo_calculado_na_ficha_lista_e_relatorio(api, admin):
    obras = criar_campo(api, nome="Valor das obras", tipo="moeda")
    r = api.get(CAMPOS, {"ecra": "imoveis"}).json()
    refs = {x["chave"]: x for x in r["referencias"]}
    assert refs["preco"]["tipo"] == "numero" and obras["chave"] in refs and "referencia" not in refs
    erro = criar_campo(api, esperado=400, nome="Mau", tipo="calculado", formula="[preco] ** 2", formato="moeda")
    assert "formula" in erro
    calc = criar_campo(
        api, nome="Preço com obras", tipo="calculado", formula=f"[preco] + [{obras['chave']}]", formato="moeda",
        na_lista=True,
    )  # fmt: skip
    assert calc["formula_legivel"] == "[Preço] + [Valor das obras]"
    # Um calculado não pode ser filtro nem pode usar-se a si próprio.
    r = api.patch(reverse("campo-personalizado", args=[calc["id"]]), {"nos_filtros": True}, format="json")
    assert r.status_code == 400
    r = api.patch(reverse("campo-personalizado", args=[calc["id"]]), {"formula": f"[{calc['chave']}]"}, format="json")
    assert r.status_code == 400
    # Um campo usado numa fórmula não se remove.
    assert api.delete(reverse("campo-personalizado", args=[obras["id"]])).status_code == 409

    i = Imovel.objects.create(
        responsavel=admin, preco=Decimal("200000"), campos_personalizados={obras["chave"]: "15000.00"}
    )
    sem = Imovel.objects.create(responsavel=admin, preco=Decimal("100000"))
    # Enviar o valor de um calculado não tem efeito: calcula-se sempre no servidor e nunca se grava.
    d = api.get(reverse("imovel-detail", args=[i.pk])).json()
    assert d["campos_personalizados"][calc["chave"]] == "215000.00"
    r = api.patch(reverse("imovel-detail", args=[i.pk]),
                  {"versao": d["versao"], "campos_personalizados": {calc["chave"]: "1"}}, format="json")  # fmt: skip
    assert r.status_code == 200, r.content
    i.refresh_from_db()
    assert calc["chave"] not in i.campos_personalizados
    # Valor em falta = resultado desconhecido (nunca zero).
    linhas = {x["id"]: x for x in api.get(reverse("imovel-list")).json()["results"]}
    assert linhas[i.pk]["campos_lista"][calc["chave"]] == "215000.00"
    assert linhas[sem.pk]["campos_lista"][calc["chave"]] is None
    # Relatórios: o calculado é uma coluna de valores.
    r = api.post(reverse("relatorios-gerar"),
                 {"ecra": "imoveis", "colunas": ["referencia", calc["chave"]]}, format="json")  # fmt: skip
    assert r.status_code == 200, r.content
    assert "215" in str(r.json())


def test_dias_entre_datas_e_divisao_por_zero(api, admin):
    entrada = criar_campo(api, nome="Entrada", tipo="data")
    saida = criar_campo(api, nome="Saída", tipo="data")
    m2 = criar_campo(api, nome="Preço por m2", tipo="calculado", formula="[preco] / [area_util]", formato="decimal")
    dias = criar_campo(api, nome="Dias", tipo="calculado",
                       formula=f"[{saida['chave']}] - [{entrada['chave']}]", formato="inteiro")  # fmt: skip
    i = Imovel.objects.create(
        responsavel=admin, preco=Decimal("100000"), area_util=Decimal("0"),
        campos_personalizados={entrada["chave"]: "2026-01-01", saida["chave"]: "2026-03-01"},
    )  # fmt: skip
    cp = api.get(reverse("imovel-detail", args=[i.pk])).json()["campos_personalizados"]
    assert cp[dias["chave"]] == "59" and cp[m2["chave"]] is None


def test_colunas_e_filtros_nas_listas_respeitam_permissoes(api, admin, criar_utilizador):
    clube = criar_campo(api, ecra="entidades", nome="Clube", tipo="texto", na_lista=True, nos_filtros=True)
    vip = criar_campo(api, ecra="entidades", nome="VIP", tipo="sim_nao", nos_filtros=True)
    rendimento = criar_campo(api, ecra="entidades", nome="Rendimento", tipo="moeda", nos_filtros=True, na_lista=True)
    ligado = criar_campo(api, ecra="entidades", nome="Amigo", tipo="relacao", modulo_relacao="entidades",
                         na_lista=True)  # fmt: skip
    assert criar_campo(api, ecra="entidades", esperado=400, nome="X", tipo="relacao", modulo_relacao="entidades",
                       nos_filtros=True)  # fmt: skip
    ana, rui = criar_utilizador(Perfil.CONSULTOR), criar_utilizador(Perfil.CONSULTOR)
    secreta = Entidade.objects.create(nome="Secreta Ensaio", responsavel=rui)
    a = Entidade.objects.create(
        nome="Alfa Ensaio",
        responsavel=ana,
        campos_personalizados={
            clube["chave"]: "Benfica",
            vip["chave"]: True,
            rendimento["chave"]: "3000.00",
            ligado["chave"]: secreta.pk,
        },
    )
    b = Entidade.objects.create(
        nome="Beta Ensaio",
        responsavel=ana,
        campos_personalizados={clube["chave"]: "Porto", rendimento["chave"]: "900.00"},
    )
    Entidade.objects.create(nome="Gama Ensaio", responsavel=rui, campos_personalizados={clube["chave"]: "Benfica"})
    api.force_authenticate(ana)
    url = reverse("entidade-list")

    def ids(**p):
        r = api.get(url, p)
        assert r.status_code == 200, r.content
        return {x["id"] for x in r.json()["results"]}

    linhas = {x["id"]: x for x in api.get(url).json()["results"]}
    assert linhas[a.pk]["campos_lista"][clube["chave"]] == "Benfica"
    # Registo ligado a que não tem acesso: aparece anónimo.
    assert linhas[a.pk]["campos_lista"][ligado["chave"]] == "Registo a que não tem acesso"
    assert ids(**{clube["chave"]: "benf"}) == {a.pk}  # só os que pode ver
    assert ids(**{vip["chave"]: "sim"}) == {a.pk}
    assert ids(**{vip["chave"]: "nao"}) >= {b.pk} and a.pk not in ids(**{vip["chave"]: "nao"})
    assert ids(**{f"{rendimento['chave']}__de": "1000"}) == {a.pk}
    assert ids(**{f"{rendimento['chave']}__ate": "1000,50"}) == {b.pk}
    assert api.get(url, {f"{rendimento['chave']}__de": "muito"}).status_code == 400
    # Campo que não está marcado para filtros: o parâmetro é ignorado.
    assert ids(**{ligado["chave"]: "1"}) >= {a.pk, b.pk}
    # Exportação usa os mesmos filtros.
    r = api.get(reverse("entidade-exportar"), {"formato": "csv", clube["chave"]: "Porto"})
    assert r.status_code == 200 and b"Beta" in r.content and b"Alfa" not in r.content
