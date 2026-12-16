"""Códigos postais dos CTT (D-82): importação pelo Administrador e pesquisa. Dados FICTÍCIOS (ruas inventadas)."""

import io
import zipfile

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.urls import reverse

from apps.contas.models import Perfil
from apps.core.models import RegistoAuditoria
from apps.localizacao.models import CodigoPostal

pytestmark = pytest.mark.django_db

# Formato dos CTT: DD;CC;LLLL;LOCALIDADE;ART_COD;ART_TIPO;PRI_PREP;ART_TITULO;SEG_PREP;ART_DESIG;ART_LOCAL;TROÇO;
# PORTA;CLIENTE;CP4;CP3;CPALF. 13/12 = Porto; 01/01 = Águeda.
LINHAS = [
    "13;12;0001;Porto;1;Rua;do;;;Ensaio Fictício;;;;;4999;001;PORTO",
    "13;12;0001;Porto;2;Travessa;da;;;Experiência;;;;;4999;001;PORTO",
    "01;01;0002;Águeda;;;;;;;;;;;3799;100;ÁGUEDA",
]


def zip_ctt(linhas=LINHAS, nome="todos_cp.txt"):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr(nome, "\r\n".join(linhas).encode("latin-1"))
    return SimpleUploadedFile("todos_cp.zip", b.getvalue(), content_type="application/zip")


def test_administrador_importa_e_todos_pesquisam(api, criar_utilizador, tmp_path):
    url = reverse("codigos-postais-importacao")
    consultor = criar_utilizador(Perfil.CONSULTOR)
    api.force_authenticate(consultor)
    assert api.get(url).json() == {"total": 0, "importado_em": None, "pode_importar": False}
    assert api.post(url, {"ficheiro": zip_ctt()}, format="multipart").status_code == 403
    api.force_authenticate(criar_utilizador(Perfil.ADMINISTRADOR))
    r = api.post(url, {"ficheiro": zip_ctt()}, format="multipart")
    assert r.status_code == 200, r.content
    assert r.json()["total"] == 2 and r.json()["pode_importar"]
    cp = CodigoPostal.objects.get(codigo="4999-001")
    assert cp.concelho.nome == "Porto" and cp.designacao == "PORTO"
    assert cp.arruamentos == "Rua do Ensaio Fictício · Travessa da Experiência"
    assert RegistoAuditoria.objects.filter(acao="localizacao.codigos_postais_importados").exists()
    # Importar de novo substitui (idempotente).
    assert api.post(url, {"ficheiro": zip_ctt(LINHAS[2:])}, format="multipart").json()["total"] == 1

    api.force_authenticate(consultor)
    pesquisa = reverse("codigos-postais")
    ficheiro = tmp_path / "todos_cp.zip"
    ficheiro.write_bytes(zip_ctt().read())
    call_command("importar_codigos_postais", ficheiro)
    d = api.get(pesquisa, {"pesquisa": "4999-0"}).json()
    assert [x["codigo"] for x in d] == ["4999-001"]
    assert d[0]["concelho"]["nome"] == "Porto" and d[0]["distrito"]["nome"] == "Porto"
    assert [x["codigo"] for x in api.get(pesquisa, {"pesquisa": "3799100"}).json()] == ["3799-100"]
    assert [x["codigo"] for x in api.get(pesquisa, {"pesquisa": "travessa experiencia"}).json()] == ["4999-001"]
    assert [x["codigo"] for x in api.get(pesquisa, {"pesquisa": "agueda"}).json()] == ["3799-100"]
    assert api.get(pesquisa, {"pesquisa": "4"}).json() == []


@pytest.mark.parametrize(
    ("ficheiro", "erro"),
    [
        (SimpleUploadedFile("outro.pdf", b"x"), "todos_cp.zip"),
        (zip_ctt(nome="outro.txt"), "não tem o ficheiro"),
        (zip_ctt(["13;12;0001;Porto;4999;001"]), "17 campos"),
        (zip_ctt(["13;12;0001;Porto;;;;;;;;;;;49A9;001;PORTO"]), "inválido"),
    ],
)
def test_ficheiro_invalido_nao_mexe_nos_codigos(api, criar_utilizador, ficheiro, erro):
    api.force_authenticate(criar_utilizador(Perfil.ADMINISTRADOR))
    url = reverse("codigos-postais-importacao")
    api.post(url, {"ficheiro": zip_ctt()}, format="multipart")
    r = api.post(url, {"ficheiro": ficheiro}, format="multipart")
    assert r.status_code == 400 and erro in str(r.json()["ficheiro"])
    assert CodigoPostal.objects.count() == 2


def test_pesquisa_devolve_a_rua_d84(api, criar_utilizador):
    """D-84: código completo ou rua → uma linha por rua (com `rua`); parte do código → uma linha por código, com a
    rua só quando o código tem uma única rua."""
    api.force_authenticate(criar_utilizador(Perfil.ADMINISTRADOR))
    linhas = [*LINHAS, "13;12;0001;Porto;3;Largo;do;;;Teste Único;;;;;4999;002;PORTO"]
    api.post(reverse("codigos-postais-importacao"), {"ficheiro": zip_ctt(linhas)}, format="multipart")
    pesquisa = reverse("codigos-postais")
    completo = api.get(pesquisa, {"pesquisa": "4999-001"}).json()
    assert [(x["codigo"], x["rua"]) for x in completo] == [
        ("4999-001", "Rua do Ensaio Fictício"),
        ("4999-001", "Travessa da Experiência"),
    ]
    parcial = api.get(pesquisa, {"pesquisa": "4999"}).json()
    assert [(x["codigo"], x["rua"]) for x in parcial] == [("4999-001", ""), ("4999-002", "Largo do Teste Único")]
    assert parcial[0]["arruamentos"] == "Rua do Ensaio Fictício · Travessa da Experiência"
    # Pela rua: só a rua procurada.
    assert [x["rua"] for x in api.get(pesquisa, {"pesquisa": "travessa porto"}).json()] == ["Travessa da Experiência"]
    # Pela localidade: todas as ruas.
    assert len(api.get(pesquisa, {"pesquisa": "porto ensaio"}).json()) == 1
    # Sem ruas no ficheiro (meio rural): rua vazia.
    assert api.get(pesquisa, {"pesquisa": "3799-100"}).json()[0]["rua"] == ""
    # Importações antigas (só 8 ruas, com « …») continuam a funcionar.
    CodigoPostal.objects.filter(codigo="4999-002").update(arruamentos="Largo do Teste Único …")
    assert api.get(pesquisa, {"pesquisa": "4999-002"}).json()[0]["rua"] == "Largo do Teste Único"


def test_pesquisa_por_rua_mostra_primeiro_a_rua_certa(api, criar_utilizador):
    """«travessa ensaio»: primeiro o código em que uma só rua tem as duas palavras."""
    api.force_authenticate(criar_utilizador(Perfil.ADMINISTRADOR))
    linhas = [
        "13;12;0001;Porto;1;Travessa;do;;;Outro Nome;;;;;4999;010;PORTO",
        "13;12;0001;Porto;2;Rua;do;;;Ensaio Velho;;;;;4999;010;PORTO",
        "13;12;0001;Porto;3;Travessa;do;;;Ensaio Novo;;;;;4999;020;PORTO",
    ]
    api.post(reverse("codigos-postais-importacao"), {"ficheiro": zip_ctt(linhas)}, format="multipart")
    d = api.get(reverse("codigos-postais"), {"pesquisa": "travessa ensaio"}).json()
    assert (d[0]["codigo"], d[0]["rua"]) == ("4999-020", "Travessa do Ensaio Novo")
    assert {x["codigo"] for x in d[1:]} == {"4999-010"}
