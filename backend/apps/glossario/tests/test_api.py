import pytest
from django.urls import reverse

from apps.configuracao.models import ValorLista
from apps.contas.models import Perfil
from apps.glossario.models import Termo

pytestmark = pytest.mark.django_db


def test_criar_pesquisar_e_editar(api, criar_utilizador):
    resp = criar_utilizador(Perfil.RESPONSAVEL)
    api.force_authenticate(resp)
    geral = ValorLista.objects.get(lista__chave="categorias_glossario", nome="Geral").pk
    r = api.post(
        reverse("termo-list"),
        {"termo": "  CPCV ", "categoria": geral, "descricao": "Contrato-promessa de compra e venda."},
        format="json",
    )
    assert r.status_code == 201, r.content
    t = r.json()
    assert t["referencia"].startswith("GLO-") and t["termo"] == "CPCV" and t["categoria_nome"] == "Geral"
    # Termo repetido (sem distinguir maiúsculas) é recusado.
    r = api.post(reverse("termo-list"), {"termo": "cpcv"}, format="json")
    assert r.status_code == 400 and "termo" in r.json()
    api.post(reverse("termo-list"), {"termo": "Escritura", "descricao": "Ato notarial de compra."}, format="json")
    # Pesquisa no termo e na descrição, sem acentos; filtro por letra e categoria.
    lista = reverse("termo-list")
    assert api.get(lista, {"pesquisa": "promessa"}).json()["count"] == 1
    assert api.get(lista, {"pesquisa": "notarial"}).json()["results"][0]["termo"] == "Escritura"
    assert api.get(lista, {"letra": "e"}).json()["count"] == 1
    assert api.get(lista, {"categoria": geral}).json()["count"] == 1
    assert [x["termo"] for x in api.get(lista).json()["results"]] == ["CPCV", "Escritura"]
    # Edição com histórico.
    r = api.patch(reverse("termo-detail", args=[t["id"]]), {"descricao": "Nova", "versao": t["versao"]},
                  format="json")  # fmt: skip
    assert r.status_code == 200, r.content
    assert Termo.historico.filter(id=t["id"]).count() >= 2
    # Só o Administrador elimina (por omissão); depois de ir para a lixeira, o termo pode ser criado de novo.
    assert api.delete(reverse("termo-detail", args=[t["id"]])).status_code == 403
    api.force_authenticate(criar_utilizador(Perfil.ADMINISTRADOR))
    assert api.delete(reverse("termo-detail", args=[t["id"]])).status_code == 204
    assert api.post(reverse("termo-list"), {"termo": "CPCV"}, format="json").status_code == 201


def test_permissoes(api, criar_utilizador):
    resp = criar_utilizador(Perfil.RESPONSAVEL)
    api.force_authenticate(resp)
    t = api.post(reverse("termo-list"), {"termo": "IMT"}, format="json").json()
    cons = criar_utilizador(Perfil.CONSULTOR)
    api.force_authenticate(cons)
    # Todos consultam; o Consultor não cria nem edita.
    assert api.get(reverse("termo-detail", args=[t["id"]])).status_code == 200
    assert api.get(reverse("termo-opcoes")).json()["pode_criar"] is False
    assert api.post(reverse("termo-list"), {"termo": "IMI"}, format="json").status_code == 403
    r = api.patch(reverse("termo-detail", args=[t["id"]]), {"termo": "X", "versao": t["versao"]}, format="json")
    assert r.status_code in (403, 404)
