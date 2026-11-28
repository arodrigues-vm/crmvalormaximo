"""Relatórios, exportações e ficha do imóvel (F4-08, D-58, AT-01/AT-14)."""

import csv
import io
from datetime import date

import pytest
from django.urls import reverse
from openpyxl import load_workbook

from apps.configuracao.models import CampoPersonalizado, Disposicao, ValorLista
from apps.contas.models import Perfil
from apps.core.models import RegistoAuditoria
from apps.entidades.models import Entidade
from apps.imoveis.models import Imovel
from apps.relatorios.models import ModeloRelatorio

pytestmark = pytest.mark.django_db


@pytest.fixture
def u(criar_utilizador, equipa_norte):
    return criar_utilizador(Perfil.CONSULTOR, equipa_norte, nome="Ana Consultora")


@pytest.fixture
def outro(criar_utilizador, equipa_sul):
    return criar_utilizador(Perfil.CONSULTOR, equipa_sul)


@pytest.fixture
def assistente(criar_utilizador, equipa_norte):
    return criar_utilizador(Perfil.ASSISTENTE, equipa_norte)


@pytest.fixture
def dados(u, outro):
    st = ValorLista.objects.filter(lista__chave="status_entidade").first()
    a = Entidade.objects.create(nome="Bruno", apelido="Alves", email="bruno@exemplo.pt", responsavel=u, status=st,
                                localidade="Maia")  # fmt: skip
    b = Entidade.objects.create(nome="Carla", apelido="Dias", responsavel=u, localidade="Porto")
    Entidade.objects.create(nome="Alheia", responsavel=outro)
    Entidade.objects.filter(pk=b.pk).update(criado_em="2025-01-10T10:00:00Z")
    return a, b, st


def gerar(api, **corpo):
    return api.post(reverse("relatorios-gerar"), {"ecra": "entidades", **corpo}, format="json")


def test_catalogo_so_com_os_modulos_permitidos(api, u):
    Disposicao.objects.create(modulo="entidades", blocos=[], rotulos={"localidade": "Cidade"})
    CampoPersonalizado.objects.create(ecra="entidades", chave="cp_hobby", nome="Passatempo", tipo="texto")
    api.force_authenticate(u)
    r = api.get(reverse("relatorios-catalogo"))
    assert r.status_code == 200
    ecras = {x["ecra"]: x for x in r.json()}
    assert "entidades" in ecras and "imoveis" in ecras
    cols = {c["chave"]: c for c in ecras["entidades"]["colunas"]}
    assert cols["localidade"]["nome"] == "Cidade"  # nomes alterados pelo Administrador (D-44)
    assert cols["cp_hobby"]["nome"] == "Passatempo"
    assert cols["status"]["lista"] == "status_entidade" and "status" in ecras["entidades"]["opcoes"]
    assert "campos_personalizados" not in cols and "versao" not in cols


def test_previa_sem_fuga_e_com_filtros(api, u, dados):
    a, b, st = dados
    api.force_authenticate(u)
    r = gerar(api, colunas=["nome_completo", "localidade"], ordem=[{"coluna": "nome_completo", "desc": False}])
    assert r.status_code == 200, r.content
    assert r.json()["total"] == 2  # a entidade de outro consultor não aparece
    assert [x[0] for x in r.json()["linhas"]] == ["Bruno Alves", "Carla Dias"]
    r = gerar(api, colunas=["nome_completo"], filtros={"listas": {"status": [st.pk]}})
    assert [x[0] for x in r.json()["linhas"]] == ["Bruno Alves"]
    hoje = date.today().isoformat()
    r = gerar(api, colunas=["nome_completo"], filtros={"periodo": {"campo": "criado_em", "de": hoje, "ate": hoje}})
    assert [x[0] for x in r.json()["linhas"]] == ["Bruno Alves"]
    assert gerar(api, colunas=["inexistente"]).status_code == 400
    assert gerar(api, colunas=["nome_completo"], ordem=[{"coluna": "telefone_principal"}]).status_code == 400


def test_exportar_formatos_e_auditoria(api, u, dados):
    api.force_authenticate(u)
    corpo = {"ecra": "entidades", "colunas": ["referencia", "nome_completo", "email"], "titulo": "Clientes"}
    r = api.post(reverse("relatorios-exportar"), {**corpo, "formato": "xlsx"}, format="json")
    assert r.status_code == 200 and r["Cache-Control"] == "no-store"
    assert "attachment" in r["Content-Disposition"]
    ws = load_workbook(io.BytesIO(r.content)).active
    assert ws["A1"].value == "Clientes" and [c.value for c in ws[4]] == ["Referência", "Nome completo", "Email"]
    assert ws.max_row == 6
    r = api.post(reverse("relatorios-exportar"), {**corpo, "formato": "csv"}, format="json")
    texto = r.content.decode("utf-8")
    assert texto.startswith("﻿")
    linhas = list(csv.reader(io.StringIO(texto[1:]), delimiter=";"))
    assert linhas[0] == ["Referência", "Nome completo", "Email"] and len(linhas) == 3
    r = api.post(reverse("relatorios-exportar"), {**corpo, "formato": "pdf"}, format="json")
    assert r.content.startswith(b"%PDF")
    assert RegistoAuditoria.objects.filter(acao="relatorio.exportado", utilizador=u).count() == 3
    assert api.post(reverse("relatorios-exportar"), {**corpo, "formato": "doc"}, format="json").status_code == 400


def test_sem_permissao_de_exportar(api, assistente, dados):
    api.force_authenticate(assistente)
    corpo = {"ecra": "entidades", "formato": "xlsx"}
    assert api.post(reverse("relatorios-exportar"), corpo, format="json").status_code == 403
    assert api.get(reverse("entidade-exportar") + "?formato=csv").status_code == 403


def test_exportar_lista_com_os_filtros_atuais(api, u, dados):
    api.force_authenticate(u)
    r = api.get(reverse("entidade-exportar") + "?formato=csv&pesquisa=Carla&colunas=nome_completo,localidade")
    assert r.status_code == 200, r.content
    linhas = list(csv.reader(io.StringIO(r.content.decode("utf-8")[1:]), delimiter=";"))
    assert linhas == [["Nome completo", "Localidade"], ["Carla Dias", "Porto"]]
    imovel = Imovel.objects.create(responsavel=u, localidade="Maia", preco="250000.00")
    r = api.get(reverse("imovel-exportar") + "?formato=xlsx")
    ws = load_workbook(io.BytesIO(r.content)).active
    assert ws.cell(row=5, column=1).value == imovel.referencia
    totais = [c.value for c in ws[ws.max_row]]
    assert 250000 in totais  # soma da coluna do preço


def test_modelos_guardados_e_partilha(api, u, outro):
    api.force_authenticate(u)
    url = reverse("modelo-relatorio-list")
    corpo = {"nome": "Os meus clientes", "ecra": "entidades", "colunas": ["nome_completo"], "todos": False}
    r = api.post(url, corpo, format="json")
    assert r.status_code == 201, r.content
    privado = r.json()["id"]
    r = api.post(url, {**corpo, "nome": "Para todos", "todos": True}, format="json")
    publico = r.json()["id"]
    assert api.post(url, {**corpo, "colunas": ["nao_existe"]}, format="json").status_code == 400
    api.force_authenticate(outro)
    assert [m["id"] for m in api.get(url).json()] == [publico]
    r = api.patch(reverse("modelo-relatorio-detail", args=[publico]), {"nome": "Meu"}, format="json")
    assert r.status_code == 403
    assert api.delete(reverse("modelo-relatorio-detail", args=[privado])).status_code == 404
    api.force_authenticate(u)
    r = api.patch(reverse("modelo-relatorio-detail", args=[privado]), {"nome": "Clientes"}, format="json")
    assert r.status_code == 200 and ModeloRelatorio.historico.filter(id=privado).count() == 2


def test_ficha_do_imovel_em_pdf(api, u, outro):
    imovel = Imovel.objects.create(responsavel=u, localidade="Maia", preco="250000.00", quartos=3,
                                   descricao="Apartamento com vista.", rua="Rua Secreta")  # fmt: skip
    api.force_authenticate(u)
    r = api.get(reverse("imovel-ficha-pdf", args=[imovel.pk]))
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    assert RegistoAuditoria.objects.filter(acao="imovel.ficha_pdf", objeto_id=str(imovel.pk)).exists()
    api.force_authenticate(outro)
    assert api.get(reverse("imovel-ficha-pdf", args=[imovel.pk])).status_code == 404


def test_ficha_nao_mostra_morada_nem_proprietarios(u):
    from reportlab import rl_config

    from apps.relatorios.ficha_imovel import gerar as gerar_ficha

    imovel = Imovel.objects.create(responsavel=u, localidade="Maia", rua="Rua Secreta", observacoes="Interno")
    antes, rl_config.pageCompression = rl_config.pageCompression, 0
    try:
        conteudo = gerar_ficha(imovel)
    finally:
        rl_config.pageCompression = antes
    assert b"Maia" in conteudo and b"Rua Secreta" not in conteudo and b"Interno" not in conteudo


def test_ficha_inclui_a_fotografia(u):
    from django.core.files.base import ContentFile
    from PIL import Image as PILImage

    from apps.relatorios.ficha_imovel import gerar as gerar_ficha

    buf = io.BytesIO()
    PILImage.new("RGB", (400, 300), "navy").save(buf, "WEBP")
    imovel = Imovel.objects.create(responsavel=u, localidade="Maia")
    imovel.fotografia.save("foto.webp", ContentFile(buf.getvalue()))
    sem = gerar_ficha(Imovel.objects.create(responsavel=u, localidade="Maia"))
    com = gerar_ficha(imovel)
    assert com.count(b"/Subtype /Image") > sem.count(b"/Subtype /Image")
