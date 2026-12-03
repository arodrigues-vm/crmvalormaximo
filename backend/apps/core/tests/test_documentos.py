"""Documentos (D-63): lista central das ligações externas, com a visibilidade das fichas de origem."""

import pytest
from django.urls import reverse

from apps.configuracao.models import ValorLista
from apps.contas.models import Perfil
from apps.core.models import RegistoAuditoria
from apps.imoveis.models import Imovel

pytestmark = pytest.mark.django_db


def v(lista, nome):
    return ValorLista.objects.get(lista__chave=lista, nome=nome).pk


def _ligar(api, imovel, titulo):
    r = api.post(reverse("imovel-ligacoes", args=[imovel.pk]),
                 {"tipo": v("tipos_ligacao", "Fotografias"), "titulo": titulo, "url": "https://exemplo.pt/x"},
                 format="json")  # fmt: skip
    assert r.status_code == 201, r.content


def test_lista_visibilidade_e_filtros(api, criar_utilizador):
    a = criar_utilizador(Perfil.CONSULTOR)
    b = criar_utilizador(Perfil.CONSULTOR)
    ia = Imovel.objects.create(responsavel=a, localidade="Lisboa")
    ib = Imovel.objects.create(responsavel=b)
    api.force_authenticate(a)
    _ligar(api, ia, "Fotografias da sala")
    api.force_authenticate(b)
    _ligar(api, ib, "Planta do imóvel")
    # Cada consultor só vê as ligações das suas fichas.
    api.force_authenticate(a)
    r = api.get(reverse("documentos"))
    assert r.status_code == 200, r.content
    itens = r.json()["results"]
    assert [x["titulo"] for x in itens] == ["Fotografias da sala"]
    assert itens[0]["ecra"] == "imoveis" and itens[0]["registo_id"] == ia.pk and itens[0]["pode_editar"]
    assert itens[0]["registo_titulo"].startswith(ia.referencia) and itens[0]["criado_por_nome"] == a.nome
    # O Administrador vê todas; pesquisa sem acentos e filtros.
    api.force_authenticate(criar_utilizador(Perfil.ADMINISTRADOR))
    url = reverse("documentos")
    assert api.get(url).json()["count"] == 2
    assert api.get(url, {"pesquisa": "planta imovel"}).json()["count"] == 1
    assert api.get(url, {"ecra": "entidades"}).json()["count"] == 0
    assert api.get(url, {"tipo": v("tipos_ligacao", "Fotografias")}).json()["count"] == 2
    assert api.get(url, {"desde": "2000-01-01", "ate": "2000-01-02"}).json()["count"] == 0
    # Fichas na lixeira deixam de aparecer.
    ib.enviar_para_lixeira(None)
    assert api.get(url).json()["count"] == 1
    opcoes = api.get(reverse("documentos-opcoes")).json()
    assert {"id": "imoveis", "nome": "Imóveis"} in opcoes["ecras"] and opcoes["tipos"]


def test_corrigir_e_remover(api, criar_utilizador):
    a = criar_utilizador(Perfil.CONSULTOR)
    b = criar_utilizador(Perfil.CONSULTOR)
    ia = Imovel.objects.create(responsavel=a)
    api.force_authenticate(a)
    _ligar(api, ia, "Fotos")
    lid = api.get(reverse("documentos")).json()["results"][0]["id"]
    # Outro consultor nem vê a ligação.
    api.force_authenticate(b)
    assert api.patch(reverse("documento", args=[lid]), {"titulo": "X"}, format="json").status_code == 404
    api.force_authenticate(a)
    r = api.patch(reverse("documento", args=[lid]), {"titulo": "Fotos da cozinha"}, format="json")
    assert r.status_code == 200 and r.json()["titulo"] == "Fotos da cozinha"
    aud = RegistoAuditoria.objects.get(acao="imovel.ligacao_alterada")
    assert aud.dados["antes"]["titulo"] == "Fotos" and aud.dados["via"] == "documentos"
    r = api.patch(reverse("documento", args=[lid]), {"url": "ftp://exemplo.pt"}, format="json")
    assert r.status_code == 400
    assert api.delete(reverse("documento", args=[lid])).status_code == 204
    assert RegistoAuditoria.objects.filter(acao="imovel.ligacao_removida").exists()
    assert api.get(reverse("documentos")).json()["count"] == 0
