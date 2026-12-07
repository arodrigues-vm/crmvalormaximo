"""Relatório da angariação para os proprietários (D-70)."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.agentes.models import Agencia, Agente
from apps.angariacoes.models import Angariacao, Interveniente
from apps.configuracao.models import ValorLista
from apps.contas.models import Perfil
from apps.core.models import RegistoAuditoria
from apps.entidades.models import Entidade, TelefoneEntidade
from apps.imoveis.models import Imovel
from apps.marketing.models import PlanoMarketing
from apps.propostas.models import Proposta, Ronda
from apps.relatorios.relatorio_proprietario import SECCOES, dados
from apps.tarefas.models import Tarefa
from apps.visitas.models import Interesse, Visita

pytestmark = pytest.mark.django_db
HOJE = timezone.localdate()
TODAS = list(SECCOES)


def v(lista, nome=None, categoria=None):
    qs = ValorLista.objects.filter(lista__chave=lista)
    return qs.get(nome=nome) if nome else qs.filter(categoria=categoria).first()


@pytest.fixture
def u(criar_utilizador, equipa_norte):
    return criar_utilizador(Perfil.CONSULTOR, equipa_norte)


@pytest.fixture
def cenario(u):
    imovel = Imovel.objects.create(responsavel=u, localidade="Maia", preco=Decimal("250000"))
    cmi = Angariacao.objects.create(imovel=imovel, responsavel=u, data_inicio=HOJE - timedelta(days=60),
                                    prazo_meses=6)  # fmt: skip
    dona = Entidade.objects.create(nome="Ana Proprietária", responsavel=u)
    Interveniente.objects.create(angariacao=cmi, entidade=dona, papel=ValorLista.objects.filter(
        lista__chave="papeis_interveniente_cmi").first())  # fmt: skip
    plano = PlanoMarketing.objects.create(imovel=imovel, angariacao=cmi, data_base=cmi.data_inicio, responsavel=u)
    feita = Tarefa.objects.create(titulo="Fotografias profissionais", plano=plano, responsavel=u,
                                  estado=v("estados_tarefa", categoria="concluida"))  # fmt: skip
    Tarefa.objects.filter(pk=feita.pk).update(concluida_em=timezone.now() - timedelta(days=10))
    Tarefa.objects.create(titulo="Publicar nos portais", plano=plano, responsavel=u, prazo=HOJE + timedelta(days=5),
                          estado=v("estados_tarefa", categoria="aberta"))  # fmt: skip
    Tarefa.objects.create(titulo="Ação cancelada", plano=plano, responsavel=u, prazo=HOJE + timedelta(days=5),
                          estado=v("estados_tarefa", categoria="cancelada"))  # fmt: skip
    Tarefa.objects.create(titulo="Pedir certidão", origem_modulo="angariacoes", origem_id=cmi.pk, responsavel=u,
                          prazo=HOJE - timedelta(days=3), estado=v("estados_tarefa", categoria="aberta"))  # fmt: skip

    externa = Agencia.objects.create(nome="Imobiliária Parceira Ensaio", tipo=v("tipos_agencia", categoria="externa"),
                                     responsavel=u)  # fmt: skip
    agente = Agente.objects.create(nome="Agente Parceiro", agencia=externa, responsavel=u)
    bruno = Entidade.objects.create(nome="Bruno Comprador", email="bruno@exemplo.pt",
                                    responsavel=u)  # fmt: skip
    TelefoneEntidade.objects.create(entidade=bruno, numero="912345678", numero_e164="+351912345678")
    carla = Entidade.objects.create(nome="Carla Parceira", responsavel=u)
    dario = Entidade.objects.create(nome="Dário Antigo", responsavel=u)
    Interesse.objects.create(entidade=bruno, imovel=imovel, responsavel=u, estado=v("estados_interesse", "Ativo"),
                             grau=v("graus_interesse", "Alto"))  # fmt: skip
    Interesse.objects.create(entidade=carla, imovel=imovel, responsavel=u, estado=v("estados_interesse", "Desistiu"))
    bom = v("avaliacoes_visita", "Bom")
    Visita.objects.create(imovel=imovel, entidade=bruno, data=HOJE - timedelta(days=5), responsavel=u,
                          estado=v("estados_visita", "Realizada"), av_localizacao=bom, av_preco=bom,
                          mais_gostou="A luz da sala", menos_gostou="A cozinha",
                          compraria=v("sim_nao", "Sim"))  # fmt: skip
    Visita.objects.create(imovel=imovel, entidade=carla, agente_comprador=agente, data=HOJE - timedelta(days=4),
                          responsavel=u, estado=v("estados_visita", "Realizada"))  # fmt: skip
    # Contacto anterior ao período escolhido no 2.º teste.
    Visita.objects.create(imovel=imovel, entidade=dario, data=HOJE - timedelta(days=50), responsavel=u,
                          estado=v("estados_visita", "Cancelada"))  # fmt: skip
    proposta = Proposta.objects.create(imovel=imovel, entidade=bruno, responsavel=u, consultor_imovel=u,
                                       estado=v("estados_proposta", categoria="negociacao"))  # fmt: skip
    Ronda.objects.create(proposta=proposta, numero=1, autor="comprador", data=HOJE - timedelta(days=2),
                         valor=Decimal("230000"))  # fmt: skip
    Ronda.objects.create(proposta=proposta, numero=2, autor="proprietario", data=HOJE - timedelta(days=1),
                         valor=Decimal("242000"))  # fmt: skip
    return cmi


def test_conteudo_do_relatorio(cenario):
    r = dados(cenario, cenario.data_inicio, HOJE, TODAS, "Olá")
    assert [t for _, t in r.marketing] == ["Fotografias profissionais"]
    assert [t for _, t in r.proximas] == ["Publicar nos portais"]  # a cancelada não aparece
    assert [t for _, t, _ in r.tarefas] == ["Pedir certidão"]
    contactos = {k.nome: k for k in r.contactos}
    assert set(contactos) == {"Bruno Comprador", "Carla Parceira", "Dário Antigo"}
    b, c = contactos["Bruno Comprador"], contactos["Carla Parceira"]
    assert (b.origem, b.visitas, b.proposta, b.interesse, b.grau) == ("Própria", 1, True, "Sim", "Alto")
    assert c.partilha and c.origem == "Partilha — Imobiliária Parceira Ensaio" and c.interesse == "Não"
    resumo = dict(r.resumo)
    assert resumo["Contactos gerados"] == 3 and resumo["… de agências parceiras (partilha)"] == 1
    assert resumo["Mantêm interesse"] == 1 and resumo["Visitas realizadas"] == 2 and resumo["Propostas recebidas"] == 1
    p = r.propostas[0]
    assert p["valor"].startswith("242") and p["rondas"] == 2 and "Proprietário" in p["ultima"]
    v1 = next(x for x in r.visitas if x["nome"] == "Bruno Comprador")
    assert ("Localização", "Bom") in v1["avaliacao"] and v1["mais"] == "A luz da sala"


def test_periodo_limita_contactos_visitas_e_acoes(cenario):
    r = dados(cenario, HOJE - timedelta(days=7), HOJE, TODAS)
    assert {k.nome for k in r.contactos} == {"Bruno Comprador", "Carla Parceira"}
    assert r.marketing == [] and len(r.visitas) == 2


def test_pdf_permissoes_auditoria_e_sem_contactos(api, u, cenario, criar_utilizador, equipa_norte):
    url = reverse("angariacao-relatorio-proprietario", args=[cenario.pk])
    outro = criar_utilizador(Perfil.CONSULTOR, equipa_norte)
    api.force_authenticate(outro)
    assert api.post(url, {"seccoes": TODAS}, format="json").status_code in (403, 404)
    api.force_authenticate(u)
    assert api.post(url, {"seccoes": ["nao_existe"]}, format="json").status_code == 400
    assert api.post(url, {"seccoes": TODAS, "de": str(HOJE), "ate": str(HOJE - timedelta(days=1))},
                    format="json").status_code == 400  # fmt: skip
    r = api.post(url, {"seccoes": TODAS, "mensagem": "Caros proprietários, segue o ponto de situação."},
                 format="json")  # fmt: skip
    assert r.status_code == 200 and r["Content-Type"] == "application/pdf"
    conteudo = b"".join(r.streaming_content) if r.streaming else r.content
    assert conteudo.startswith(b"%PDF")
    texto = _texto_pdf(conteudo)
    assert "Bruno Comprador" in texto and "Partilha" in texto
    assert "bruno@exemplo.pt" not in texto and "912345678" not in texto
    reg = RegistoAuditoria.objects.filter(acao="angariacao.relatorio_proprietario").latest("id")
    assert reg.dados["seccoes"] == TODAS


def _texto_pdf(conteudo):
    """Texto (aproximado) de um PDF do ReportLab: abre os blocos comprimidos e junta o que está entre parênteses."""
    import base64
    import re
    import zlib

    partes = []
    for bloco in re.findall(rb"stream\r?\n(.*?)endstream", conteudo, re.S):
        try:
            bloco = zlib.decompress(base64.a85decode(bloco.strip().removesuffix(b"~>")))
        except (ValueError, zlib.error):
            pass
        partes += re.findall(rb"\(((?:[^()\\]|\\.)*)\)", bloco)
    return " ".join(x.decode("latin-1") for x in partes)


def test_dados_para_o_ecra_numeros_graficos_e_anonimo(api, u, cenario):
    api.force_authenticate(u)
    url = reverse("angariacao-relatorio-proprietario-dados", args=[cenario.pk])
    d = api.get(url).json()
    ind = d["indicadores"]
    assert ind["contactos"] == 3 and ind["partilha"] == 1 and ind["mantem_interesse"] == 1
    assert ind["visitas_realizadas"] == 2 and ind["propostas"] == 1
    assert ind["melhor_proposta"] == "242000.00" and ind["melhor_proposta_pct"] == "96.8"
    assert ind["dias_no_mercado"] == 60 and ind["marketing_realizadas"] == 1
    assert sum(m["visitas"] for m in d["mensal"]) == 2 and d["mensal"][-1]["mes"] == f"{HOJE:%Y-%m}"
    assert [f["total"] for f in d["funil"]] == [3, 2, 1, 1]
    opiniao = {o["criterio"]: o for o in d["opiniao_media"]}
    escala = d["opiniao_escala"]
    assert opiniao["Localização"]["media"] == escala.index("Bom") + 1 and opiniao["Localização"]["respostas"] == 1
    assert d["compraria"] == {"sim": 1, "nao": 0, "sem_resposta": 1}
    assert d["titulo"]["proprietarios"] == ["Ana Proprietária"]
    # Anónimo: nomes trocados de forma coerente em todas as listas; nunca contactos.
    a = api.get(url, {"nomes": "anonimo"}).json()
    nomes = (
        {k["nome"] for k in a["contactos"]} | {v["nome"] for v in a["visitas"]} | {p["nome"] for p in a["propostas"]}
    )
    assert nomes == {"Interessado 1", "Interessado 2", "Interessado 3"}
    texto = str(d)
    assert "bruno@exemplo.pt" not in texto and "912345678" not in texto
    assert api.get(url, {"nomes": "outro"}).status_code == 400


def test_impressao_fica_na_auditoria_e_exige_permissao(api, u, cenario, criar_utilizador, equipa_norte):
    url = reverse("angariacao-relatorio-proprietario-impresso", args=[cenario.pk])
    dados_url = reverse("angariacao-relatorio-proprietario-dados", args=[cenario.pk])
    api.force_authenticate(criar_utilizador(Perfil.CONSULTOR, equipa_norte))
    assert api.get(dados_url).status_code in (403, 404)
    api.force_authenticate(u)
    r = api.post(url, {"seccoes": ["resumo", "graficos"], "nomes": "anonimo"}, format="json")
    assert r.status_code == 204
    reg = RegistoAuditoria.objects.filter(acao="angariacao.relatorio_proprietario").latest("id")
    assert reg.dados["forma"] == "ecra" and reg.dados["seccoes"] == ["resumo", "graficos"]
