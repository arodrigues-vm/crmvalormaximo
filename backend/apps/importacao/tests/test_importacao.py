"""F5-01 — Importação seletiva (Cap. 28, AT-12). Só dados fictícios."""

import csv
import io
import time

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import Workbook

from apps.contas.models import Perfil
from apps.entidades.models import Entidade
from apps.imoveis.models import Imovel
from apps.importacao.destinos import _numero, sugerir
from apps.importacao.models import Linha, Lote
from apps.oportunidades.models import Oportunidade

pytestmark = pytest.mark.django_db
URL = "/api/importacao/lotes/"


@pytest.fixture
def admin(criar_utilizador):
    return criar_utilizador(Perfil.ADMINISTRADOR, nome="Admin Ensaio", email="admin.ensaio@exemplo.pt")


def ficheiro_csv(linhas, nome="contactos.csv", codificacao="cp1252", separador=";"):
    s = io.StringIO()
    csv.writer(s, delimiter=separador).writerows(linhas)
    return SimpleUploadedFile(nome, s.getvalue().encode(codificacao), content_type="text/csv")


def ficheiro_xlsx(folhas: dict, nome="dados.xlsx"):
    wb = Workbook()
    wb.remove(wb.active)
    for titulo, linhas in folhas.items():
        ws = wb.create_sheet(titulo)
        for lin in linhas:
            ws.append(lin)
    b = io.BytesIO()
    wb.save(b)
    return SimpleUploadedFile(nome, b.getvalue())


def carregar(api, destino, f, **extra):
    r = api.post(URL, {"destino": destino, "ficheiro": f, **extra}, format="multipart")
    assert r.status_code == 201, r.content
    return r.json()


def validar_tudo(api, lote_id):
    while True:
        p = api.post(f"{URL}{lote_id}/validar/").json()
        if p["validadas"] >= p["total"]:
            return p


def executar_tudo(api, lote_id):
    p = api.post(f"{URL}{lote_id}/executar/", {"confirmar": True}, format="json").json()
    while p["estado"] != "concluido":
        p = api.post(f"{URL}{lote_id}/executar/", {}, format="json").json()
    return p


OUTLOOK = ["Nome próprio", "Apelido", "Endereço de correio eletrónico", "Telemóvel", "Empresa", "ID"]


def test_outlook_csv_sugere_valida_e_importa_sem_consentimento(api, admin):
    api.force_authenticate(admin)
    f = ficheiro_csv([OUTLOOK, ["Ana", "Ficticia", "ana@exemplo.pt", "912 345 678", "Empresa A", "C1"],
                      ["Bruno", "Ensaio", "bruno@exemplo.pt", "", "", "C2"]])  # fmt: skip
    lote = carregar(api, "entidades", f, origem_descricao="Outlook (ensaio)")
    assert lote["referencia"].startswith("IMP-") and lote["total_linhas"] == 2
    assert lote["mapeamento"] == {"0": "nome", "1": "apelido", "2": "email", "3": "telefone_1", "4": "empresa",
                                  "5": "id_externo"}  # fmt: skip
    p = validar_tudo(api, lote["id"])
    assert p["resumo"] == {"valida": 2}
    assert Entidade.objects.count() == 0  # a prévia não grava nada
    assert api.post(f"{URL}{lote['id']}/executar/", {}, format="json").status_code == 400  # exige confirmação
    p = executar_tudo(api, lote["id"])
    assert p["resumo"] == {"criada": 2}
    ana = Entidade.objects.get(email="ana@exemplo.pt")
    assert ana.telefones.get().numero_e164 == "+351912345678" and ana.empresa == "Empresa A"
    assert ana.consentimento_marketing == Entidade.Consentimento.DESCONHECIDO  # nunca presumido
    assert Linha.objects.get(lote_id=lote["id"], numero=2).chave_externa == "C1"
    rel = api.get(f"{URL}{lote['id']}/relatorio/")
    assert rel.status_code == 200 and ana.referencia in rel.content.decode()


def test_duplicados_exigem_decisao_e_nunca_fundem(api, admin):
    api.force_authenticate(admin)
    existente = Entidade.objects.create(nome="Carla", apelido="Antiga", email="carla@exemplo.pt", responsavel=admin)
    f = ficheiro_csv([["Nome", "Apelido", "Email", "Empresa"],
                      ["Carla", "Nova", "carla@exemplo.pt", "Empresa C"],
                      ["Dora", "Um", "dora@exemplo.pt", ""],
                      ["Dora", "Dois", "dora@exemplo.pt", ""],
                      ["Eva", "Ficticia", "eva@exemplo.pt", ""]])  # fmt: skip
    lote = carregar(api, "entidades", f)
    p = validar_tudo(api, lote["id"])
    assert p["resumo"] == {"duplicado": 2, "valida": 2} and p["por_decidir"] == 2
    linhas = api.get(f"{URL}{lote['id']}/linhas/?estado=duplicado").json()["results"]
    assert linhas[0]["duplicados"][0]["id"] == existente.pk and linhas[1]["duplicados"][0]["linha"] == 3
    r = api.post(f"{URL}{lote['id']}/executar/", {"confirmar": True}, format="json")
    assert r.status_code == 400  # duplicados por decidir
    d = f"{URL}{lote['id']}/decidir/"
    assert api.post(d, {"linha": 2, "decisao": "completar", "existente_id": 999}, format="json").status_code == 400
    assert (
        api.post(d, {"linha": 2, "decisao": "completar", "existente_id": existente.pk}, format="json").status_code
        == 200
    )
    assert api.post(d, {"linha": 4, "decisao": "ligar"}, format="json").status_code == 200
    p = executar_tudo(api, lote["id"])
    assert p["resumo"] == {"completada": 1, "criada": 2, "ligada": 1}
    existente.refresh_from_db()
    assert existente.apelido == "Antiga" and existente.empresa == "Empresa C"  # só os campos vazios
    assert Entidade.objects.filter(email="dora@exemplo.pt").count() == 1
    l4 = Linha.objects.get(lote_id=lote["id"], numero=4)
    assert l4.registo_id == Linha.objects.get(lote_id=lote["id"], numero=3).registo_id


def test_erros_filtros_e_valores_fixos(api, admin):
    from apps.configuracao.models import Lista, ValorLista

    ValorLista.objects.create(lista=Lista.objects.get(chave="origens_contacto"), nome="Recomendação")
    api.force_authenticate(admin)
    f = ficheiro_csv([["Nome", "Origem", "Nascimento", "Tipo", "Criado em"],
                      ["Filipa", "recomendacao", "31/12/1980", "Cliente", "2024-05-01"],
                      ["Gil", "Origem que não existe", "1980-02-30", "Cliente", "2024-06-01"],
                      ["Hugo", "", "", "Fornecedor", "2024-06-01"],
                      ["Inês", "", "", "Cliente", "2019-01-01"]], codificacao="utf-8")  # fmt: skip
    lote = carregar(api, "entidades", f)
    filtros = {"categoria": {"coluna": 3, "valores": ["Cliente"]}, "periodo": {"coluna": 4, "de": "2023-01-01"}}
    m = {"0": "nome", "1": "origem", "2": "data_nascimento"}
    corpo = {"mapeamento": m, "fixos": {"observacoes": "Importado do Excel antigo"}, "filtros": filtros}
    r = api.patch(f"{URL}{lote['id']}/", corpo, format="json")
    assert r.status_code == 200, r.content
    p = validar_tudo(api, lote["id"])
    assert p["resumo"] == {"valida": 1, "invalida": 1, "excluida": 2}
    gil = api.get(f"{URL}{lote['id']}/linhas/?estado=invalida").json()["results"][0]
    assert any("não existe na lista" in e for e in gil["erros"]) and any("data" in e for e in gil["erros"])
    p = executar_tudo(api, lote["id"])
    assert p["resumo"] == {"criada": 1, "rejeitada": 1, "excluida": 2}
    assert Entidade.objects.get(nome="Filipa").observacoes == "Importado do Excel antigo"


def test_relacoes_entre_lotes_e_xlsx_com_folhas(api, admin):
    api.force_authenticate(admin)
    lote = carregar(api, "entidades", ficheiro_csv([["ID", "Nome", "NIF"], ["P1", "Joana", "123456789"]]))
    validar_tudo(api, lote["id"])
    executar_tudo(api, lote["id"])
    joana = Entidade.objects.get(nome="Joana")
    xlsx = ficheiro_xlsx({"Notas": [["x"], ["y"]],
                          "Imóveis": [["Ref", "Proprietário", "Tipologia", "Preço", "Localidade"],
                                      ["I1", "P1", "T3", "250.000,00 €", "Vila Ensaio"]]})  # fmt: skip
    lote = carregar(api, "imoveis", xlsx, folha="Imóveis")
    assert lote["folhas"] == ["Notas", "Imóveis"] and lote["folha"] == "Imóveis"
    api.patch(f"{URL}{lote['id']}/", {"mapeamento": {"0": "id_externo", "1": "proprietario_1", "2": "tipologia",
              "3": "preco", "4": "localidade"}, "fixos": {"operacao": "Venda"}}, format="json")  # fmt: skip
    assert validar_tudo(api, lote["id"])["resumo"] == {"valida": 1}
    executar_tudo(api, lote["id"])
    im = Imovel.objects.get(localidade="Vila Ensaio")
    assert str(im.preco) == "250000.00" and im.proprietarios.get().entidade == joana
    # Oportunidade ligada ao proprietário pelo NIF e ao imóvel pelo id externo.
    lote = carregar(api, "oportunidades", ficheiro_csv([["NIF", "Imóvel"], ["123 456 789", "I1"]]))
    api.patch(f"{URL}{lote['id']}/", {"mapeamento": {"0": "entidade", "1": "imovel"}}, format="json")
    assert validar_tudo(api, lote["id"])["resumo"] == {"valida": 1}
    executar_tudo(api, lote["id"])
    op = Oportunidade.objects.get()
    assert op.entidade == joana and op.imovel == im


def test_acesso_cancelar_e_limpar(api, admin, criar_utilizador, equipa_norte):
    api.force_authenticate(criar_utilizador(Perfil.CONSULTOR, equipa_norte))
    f = ficheiro_csv([["Nome"], ["Kátia"]])
    assert api.post(URL, {"destino": "entidades", "ficheiro": f}, format="multipart").status_code == 403
    api.force_authenticate(admin)
    lote = carregar(api, "entidades", ficheiro_csv([["Nome"], ["Kátia"]]))
    assert api.post(f"{URL}{lote['id']}/cancelar/").json()["estado"] == "cancelado"
    assert api.post(f"{URL}{lote['id']}/validar/").status_code == 400
    api.post(f"{URL}{lote['id']}/limpar/")
    assert Linha.objects.get(lote_id=lote["id"]).dados == [] and Entidade.objects.count() == 0
    assert api.post(URL, {"destino": "entidades", "ficheiro": SimpleUploadedFile("x.pdf", b"%PDF")},
                    format="multipart").status_code == 400  # fmt: skip


def test_mais_de_2000_registos(api, admin):
    """Ensaio de escala (Cap. 28): 2 100 entidades fictícias, por blocos, sem limite imposto."""
    api.force_authenticate(admin)
    linhas = [["Nome", "Apelido", "Email"]] + [[f"Pessoa{i}", "Ficticia", f"p{i}@exemplo.pt"] for i in range(2100)]
    lote = carregar(api, "entidades", ficheiro_csv(linhas, codificacao="utf-8"))
    t0 = time.monotonic()
    assert validar_tudo(api, lote["id"])["resumo"] == {"valida": 2100}
    assert executar_tudo(api, lote["id"])["resumo"] == {"criada": 2100}
    assert Entidade.objects.count() == 2100 and Lote.objects.get().estado == "concluido"
    assert time.monotonic() - t0 < 300


def test_conversoes():
    assert str(_numero("250.000,00 €")) == "250000.00" and str(_numero("1,5")) == "1.5"
    assert str(_numero("250000.50")) == "250000.50" and str(_numero("1.250")) == "1250"
    assert sugerir("entidades", ["First Name", "Last Name", "E-mail Address", "Mobile Phone"]) == {
        "0": "nome", "1": "apelido", "2": "email", "3": "telefone_1"}  # fmt: skip


def test_cmi_visitas_e_propostas_como_destinos(api, admin):
    """D-76: CMI, visitas e propostas importam-se pelas mesmas regras do ecrã, ligados por id externo/referência."""
    from apps.angariacoes.models import Angariacao
    from apps.propostas.models import Proposta
    from apps.visitas.models import Visita

    api.force_authenticate(admin)
    destinos = {d["valor"] for d in api.get(f"{URL}destinos/").json()}
    assert {"angariacoes", "visitas", "propostas"} <= destinos
    lote = carregar(api, "entidades", ficheiro_csv([["ID", "Nome", "NIF"], ["P1", "Joana", "123456789"],
                                                    ["C1", "Bruno", "234567899"]]))  # fmt: skip
    validar_tudo(api, lote["id"])
    executar_tudo(api, lote["id"])
    lote = carregar(api, "imoveis", ficheiro_csv([["Ref", "Proprietário", "Tipologia", "Preço", "Localidade"],
                                                  ["I1", "P1", "T3", "250.000,00", "Vila Ensaio"]]))  # fmt: skip
    api.patch(f"{URL}{lote['id']}/", {"mapeamento": {"0": "id_externo", "1": "proprietario_1", "2": "tipologia",
              "3": "preco", "4": "localidade"}, "fixos": {"operacao": "Venda"}}, format="json")  # fmt: skip
    validar_tudo(api, lote["id"])
    executar_tudo(api, lote["id"])
    imovel = Imovel.objects.get(localidade="Vila Ensaio")
    joana, bruno = Entidade.objects.get(nome="Joana"), Entidade.objects.get(nome="Bruno")

    # CMI: o imóvel é obrigatório; as partes vêm dos proprietários do imóvel.
    lote = carregar(api, "angariacoes", ficheiro_csv([["Imóvel", "Início", "Prazo"], ["I1", "01/11/2026", "6"],
                                                      ["", "01/11/2026", "6"]]))  # fmt: skip
    api.patch(f"{URL}{lote['id']}/", {"mapeamento": {"0": "imovel", "1": "data_inicio", "2": "prazo_meses"}},
              format="json")  # fmt: skip
    resumo = validar_tudo(api, lote["id"])["resumo"]
    assert resumo.get("valida") == 1 and resumo.get("invalida") == 1, resumo
    executar_tudo(api, lote["id"])
    cmi = Angariacao.objects.get()
    assert cmi.imovel == imovel and cmi.prazo_meses == 6
    assert set(cmi.intervenientes.values_list("entidade", flat=True)) == {joana.pk}

    # Visita: cliente pelo NIF, imóvel pela referência do CRM.
    lote = carregar(api, "visitas", ficheiro_csv([["Cliente", "Imóvel", "Data"],
                                                  ["234567899", imovel.referencia, "15/11/2026"]]))  # fmt: skip
    api.patch(f"{URL}{lote['id']}/", {"mapeamento": {"0": "entidade", "1": "imovel", "2": "data"}}, format="json")
    assert validar_tudo(api, lote["id"])["resumo"] == {"valida": 1}
    executar_tudo(api, lote["id"])
    v = Visita.objects.get()
    assert (v.entidade, v.imovel, str(v.data)) == (bruno, imovel, "2026-11-15")
    # A mesma visita outra vez é um possível duplicado: exige decisão.
    lote = carregar(api, "visitas", ficheiro_csv([["Cliente", "Imóvel", "Data"],
                                                  ["C1", "I1", "15/11/2026"]]))  # fmt: skip
    api.patch(f"{URL}{lote['id']}/", {"mapeamento": {"0": "entidade", "1": "imovel", "2": "data"}}, format="json")
    assert validar_tudo(api, lote["id"])["resumo"] == {"duplicado": 1}

    # Proposta: o valor é obrigatório e cria a 1.ª ronda.
    lote = carregar(api, "propostas", ficheiro_csv([["Comprador", "Imóvel", "Valor", "Data", "Condições"],
                                                    ["C1", "I1", "240.000,00 €", "20/11/2026", "Sinal de 10%"],
                                                    ["C1", "I1", "", "", ""]]))  # fmt: skip
    api.patch(f"{URL}{lote['id']}/", {"mapeamento": {"0": "entidade", "1": "imovel", "2": "ronda_valor",
              "3": "ronda_data", "4": "ronda_condicoes"}}, format="json")  # fmt: skip
    resumo = validar_tudo(api, lote["id"])["resumo"]
    assert resumo.get("valida") == 1 and resumo.get("invalida") == 1, resumo
    executar_tudo(api, lote["id"])
    p = Proposta.objects.get()
    r = p.rondas.get()
    assert (p.entidade, p.imovel, str(r.valor), str(r.data), r.autor) == (
        bruno, imovel, "240000.00", "2026-11-20", "comprador")  # fmt: skip
    assert r.condicoes == "Sinal de 10%"
