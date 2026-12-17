"""Relatório da angariação para os proprietários (D-70)."""

import json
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
    assert p["valor"].startswith("242") and p["rondas"] == 2 and p["ultima"].startswith("Contraproposta (proprietário)")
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


# D-72: histórico, ligação de consulta, envio por email e comparação ------------------------------------------


def _url(nome, cmi, *extra):
    return reverse(f"angariacao-{nome}", args=[cmi.pk, *extra])


def test_historico_regista_pdf_e_impressao(api, u, cenario):
    api.force_authenticate(u)
    assert api.post(_url("relatorio-proprietario", cenario), {"seccoes": TODAS}, format="json").status_code == 200
    r = api.post(_url("relatorio-proprietario-impresso", cenario), {"seccoes": ["resumo"], "nomes": "anonimo"},
                 format="json")  # fmt: skip
    assert r.status_code == 204
    h = api.get(_url("relatorio-proprietario-historico", cenario)).json()["historico"]
    assert [x["forma"] for x in h] == ["impresso", "pdf"]
    assert h[0]["nomes"] == "anonimo" and h[0]["seccoes"] == ["resumo"]


def test_ligacao_publica_so_de_leitura_e_ate_ao_fim_do_contrato(api, u, cenario):
    from rest_framework.test import APIClient

    api.force_authenticate(u)
    r = api.post(_url("relatorio-proprietario-ligacoes", cenario),
                 {"seccoes": ["contactos", "comparacao"], "mensagem": "Bom dia", "nomes": "anonimo"},
                 format="json")  # fmt: skip
    assert r.status_code == 201, r.content
    lig = r.json()
    codigo = lig["url"].rsplit("/", 1)[-1]
    assert len(codigo) >= 40 and lig["disponivel"]
    anonimo = APIClient()
    pub = anonimo.get(reverse("relatorio-publico", args=[codigo]))
    assert pub.status_code == 200 and pub["Cache-Control"] == "no-store"
    texto = pub.content.decode()
    assert "Bom dia" in texto and "Interessado 1" in texto
    assert "Bruno" not in texto and "bruno@exemplo.pt" not in texto and "912345678" not in texto
    assert anonimo.get(reverse("relatorio-publico", args=["x" * 43])).status_code == 404
    hist = api.get(_url("relatorio-proprietario-historico", cenario)).json()
    assert hist["ligacoes"][0]["acessos"] == 1 and hist["historico"][0]["forma"] == "ligacao"

    # Desligar e voltar a ligar (D-42), com auditoria.
    url = _url("relatorio-proprietario-ligacao", cenario, lig["id"])
    assert api.patch(url, {"ativa": False}, format="json").json()["disponivel"] is False
    assert anonimo.get(reverse("relatorio-publico", args=[codigo])).status_code == 404
    assert api.patch(url, {"ativa": True, "nomes": "completo"}, format="json").status_code == 200
    assert "Bruno Comprador" in anonimo.get(reverse("relatorio-publico", args=[codigo])).content.decode()
    assert RegistoAuditoria.objects.filter(acao="angariacao.relatorio_ligacao_alterada").count() == 2

    # Contrato terminado: a ligação deixa de abrir e não se criam novas.
    Angariacao.objects.filter(pk=cenario.pk).update(data_fim_vigente=HOJE - timedelta(days=1))
    assert anonimo.get(reverse("relatorio-publico", args=[codigo])).status_code == 404
    r = api.post(_url("relatorio-proprietario-ligacoes", cenario), {"seccoes": ["resumo"]}, format="json")
    assert r.status_code == 400


def test_ligacao_exige_permissao_de_exportar(api, cenario, criar_utilizador, equipa_norte):
    api.force_authenticate(criar_utilizador(Perfil.CONSULTOR, equipa_norte))
    r = api.post(_url("relatorio-proprietario-ligacoes", cenario), {"seccoes": ["resumo"]}, format="json")
    assert r.status_code in (403, 404)


def test_enviar_por_email_com_ligacao_e_pdf_anexo(api, u, cenario):
    from apps.angariacoes.relatorio_envio import TEXTO_EMAIL
    from apps.comunicacao.fornecedor import Simulador
    from apps.comunicacao.models import Remetente

    dona = cenario.intervenientes.get().entidade
    Entidade.objects.filter(pk=dona.pk).update(email="ana@exemplo.pt")
    rem = Remetente.objects.create(tipo="central", nome="Valor Máximo", email="geral@exemplo.pt", todos=True)
    api.force_authenticate(u)
    opcoes = api.get(_url("relatorio-proprietario-envio", cenario)).json()
    assert [d["email"] for d in opcoes["destinatarios"]] == ["ana@exemplo.pt"]
    assert opcoes["pode_enviar"] and "{ligacao}" in opcoes["texto"]
    base = {"seccoes": ["resumo", "contactos"], "mensagem": "Recebemos uma proposta.", "remetente": rem.pk,
            "assunto": opcoes["assunto"], "texto": TEXTO_EMAIL}  # fmt: skip
    bruno = Entidade.objects.get(nome="Bruno Comprador")
    url = _url("relatorio-proprietario-enviar", cenario)
    assert api.post(url, {**base, "destinatarios": [bruno.pk]}, format="json").status_code == 400
    sem = {**base, "destinatarios": [dona.pk], "texto": "Olá"}
    assert "texto" in api.post(url, sem, format="json").json()
    Simulador.enviados.clear()
    r = api.post(url, {**base, "destinatarios": [dona.pk]}, format="json")
    assert r.status_code == 201, r.content
    corpo = r.json()
    assert corpo["erros"] == [] and corpo["historico"]["forma"] == "email"
    assert corpo["historico"]["envios"][0]["estado_chave"] == "aceite"
    enviado = Simulador.enviados[-1]
    assert enviado["para"] == "ana@exemplo.pt" and enviado["anexos"][0].endswith(".pdf")
    assert "Recebemos uma proposta." in enviado["texto"] and corpo["ligacao"]["url"] in enviado["texto"]
    assert "{" not in enviado["texto"]


def test_comparacao_com_semelhantes(u, cenario):
    from apps.localizacao.models import Concelho, Distrito, Freguesia
    from apps.transacoes.models import Transacao

    d = Distrito.objects.create(codigo="98", nome="Distrito Ensaio")
    conc = Concelho.objects.create(codigo="9801", nome="Concelho Ensaio", distrito=d)
    freg = Freguesia.objects.create(codigo="980101", nome="Freguesia Ensaio", concelho=conc)
    outro = Concelho.objects.create(codigo="9802", nome="Longe", distrito=d)
    freg_longe = Freguesia.objects.create(codigo="980201", nome="Longe", concelho=outro)
    tipo = ValorLista.objects.filter(lista__chave="tipos_imovel").first()
    venda = v("operacoes", categoria="venda")
    im = cenario.imovel
    Imovel.objects.filter(pk=im.pk).update(tipo=tipo, operacao=venda, freguesia=freg, area_bruta_privativa=100)
    im.refresh_from_db()

    sem = dados(cenario, cenario.data_inicio, HOJE, ["comparacao"]).comparacao
    assert sem["disponivel"] and sem["vendidos"]["n"] == 0 and sem["vendidos"]["preco_m2"] is None

    def semelhante(area, preco, freguesia=freg, vendido_ha=None, inicio_ha=200):
        x = Imovel.objects.create(responsavel=u, tipo=tipo, operacao=venda, freguesia=freguesia,
                                  area_bruta_privativa=area, preco=Decimal(preco))  # fmt: skip
        a = Angariacao.objects.create(imovel=x, responsavel=u, data_inicio=HOJE - timedelta(days=inicio_ha),
                                      prazo_meses=12)  # fmt: skip
        a.recalcular_datas()
        a.save()
        if vendido_ha is not None:
            comprador = Entidade.objects.create(nome="Comprador Ensaio", responsavel=u)
            prop = Proposta.objects.create(imovel=x, entidade=comprador, responsavel=u)
            Transacao.objects.create(proposta=prop, imovel=x, entidade=comprador, angariacao=a, operacao=venda,
                                     responsavel=u,
                                     estado=v("estados_transacao", categoria="cpcv"), valor=Decimal(preco),
                                     data_cpcv=HOJE - timedelta(days=vendido_ha))  # fmt: skip
        return x

    semelhante(110, "220000", vendido_ha=100)  # 2000 €/m², 100 dias
    semelhante(90, "198000", vendido_ha=60)  # 2200 €/m², 140 dias
    # 2 vendidos: abaixo do mínimo (3) → sem média.
    c = dados(cenario, cenario.data_inicio, HOJE, ["comparacao"]).comparacao
    assert c["vendidos"]["n"] == 2 and c["vendidos"]["preco_m2"] is None
    semelhante(100, "240000", vendido_ha=30)  # 2400 €/m², 170 dias
    semelhante(300, "900000", vendido_ha=30)  # área fora da margem: não conta
    semelhante(100, "500000", freguesia=freg_longe, vendido_ha=30)  # outro concelho: não conta
    c = dados(cenario, cenario.data_inicio, HOJE, ["comparacao"]).comparacao
    assert c["vendidos"]["n"] == 3 and c["vendidos"]["preco_m2"] == "2200" and c["vendidos"]["dias"] == 140
    assert c["este"]["preco_m2"] == "2500" and c["este"]["dias"] == 60
    assert "concelho de Concelho Ensaio" in c["criterios"] and "entre 75 e 125 m²" in c["criterios"]
    # À venda: contrato em vigor e sem venda (as vendidas não contam).
    assert c["a_venda"]["n"] == 0
    semelhante(100, "260000")
    c = dados(cenario, cenario.data_inicio, HOJE, ["comparacao"]).comparacao
    assert c["a_venda"]["n"] == 1 and c["a_venda"]["preco_m2"] is None  # 1 < mínimo: nunca o preço de um imóvel


# D-73: título, quadros do Resumo configuráveis, agrupamentos e síntese / anexos --------------------------------


def _cor(categoria):
    return ValorLista.objects.get(lista__chave="cores_relatorio", categoria=categoria).pk


def test_resumo_quadros_ordem_cor_e_visiveis(api, u, cenario):
    api.force_authenticate(u)
    url = reverse("angariacao-relatorio-proprietario-dados", args=[cenario.pk])
    d = api.get(url).json()
    assert d["nome_relatorio"] == "Relatório de atividade"
    assert "dias_para_fim" not in d["indicadores"]
    assert [q["chave"] for q in d["quadros"]][:2] == ["dias_no_mercado", "contactos"]
    assert d["quadros"][0]["fundo"] == "#0b1f3a" and d["quadros"][0]["texto"] == "#ffffff"
    melhor = next(q for q in d["quadros"] if q["chave"] == "melhor_proposta")
    assert melhor["valor"] == "242 000 €" and melhor["detalhe"] == "96,8% do preço pedido"

    escolha = {"quadros": [{"chave": "preco", "cor": _cor("rosa_claro")}, {"chave": "visitas", "cor": None}],
               "extensao": "sintese"}  # fmt: skip
    d = api.get(url, {"apresentacao": json.dumps(escolha)}).json()
    assert [(q["chave"], q["fundo"]) for q in d["quadros"]] == [("preco", "#fbe7ea"), ("visitas", "#ffffff")]
    assert d["apresentacao"]["extensao"] == "sintese"
    # Só valores da lista configurável, sem quadros repetidos nem desconhecidos.
    for errada in ({"quadros": [{"chave": "preco", "cor": 999999}]},
                   {"quadros": [{"chave": "preco"}, {"chave": "preco"}]},
                   {"quadros": [{"chave": "dias_para_fim"}]}, {"extensao": "tudo"}):  # fmt: skip
        assert api.get(url, {"apresentacao": json.dumps(errada)}).status_code == 400
    outra = ValorLista.objects.filter(lista__chave="estados_tarefa").first().pk
    r = api.get(url, {"apresentacao": json.dumps({"quadros": [{"chave": "preco", "cor": outra}]})})
    assert r.status_code == 400


def test_titulo_configuravel_e_agrupamentos(api, u, cenario):
    from apps.configuracao.models import Parametro

    Parametro.objects.update_or_create(chave="relatorio_titulo", defaults={"valor": "Ponto de situação"})
    Parametro.objects.update_or_create(chave="relatorio_recentes", defaults={"valor": 2})
    plano = PlanoMarketing.objects.get(angariacao=cenario)
    for _ in range(3):
        t = Tarefa.objects.create(titulo="Partilha  com outras agências", plano=plano, responsavel=u,
                                  estado=v("estados_tarefa", categoria="concluida"))  # fmt: skip
        Tarefa.objects.filter(pk=t.pk).update(concluida_em=timezone.now() - timedelta(days=2))
    api.force_authenticate(u)
    d = api.get(reverse("angariacao-relatorio-proprietario-dados", args=[cenario.pk])).json()
    assert d["nome_relatorio"] == "Ponto de situação" and d["recentes"] == 2
    assert d["grupos"]["marketing"][0] == {"nome": "Partilha com outras agências", "total": 3}
    assert sum(g["total"] for g in d["grupos"]["visitas"]) == len(d["visitas"])
    envio = api.get(reverse("angariacao-relatorio-proprietario-envio", args=[cenario.pk])).json()
    assert envio["assunto"].startswith("Ponto de situação do seu imóvel")


def test_pdf_sintese_sem_anexos_e_completo_com_anexos(api, u, cenario):
    api.force_authenticate(u)
    url = reverse("angariacao-relatorio-proprietario", args=[cenario.pk])
    completo = api.post(url, {"seccoes": TODAS}, format="json")
    sintese = api.post(url, {"seccoes": TODAS, "apresentacao": {"extensao": "sintese"}}, format="json")
    assert completo.status_code == sintese.status_code == 200
    t_completo, t_sintese = _texto_pdf(completo.content), _texto_pdf(sintese.content)
    assert "Relat" in t_completo and "Anexos" in t_completo and "Anexos" not in t_sintese
    assert "Resumo" in t_sintese and "Dias no mercado" in t_sintese
    assert "bruno@exemplo.pt" not in t_completo
    h = api.get(_url("relatorio-proprietario-historico", cenario)).json()["historico"]
    assert h[0]["apresentacao"]["extensao"] == "sintese"


def test_ligacao_guarda_a_apresentacao(api, u, cenario):
    api.force_authenticate(u)
    escolha = {"quadros": [{"chave": "visitas", "cor": _cor("verde")}], "extensao": "completo"}
    r = api.post(_url("relatorio-proprietario-ligacoes", cenario), {"seccoes": TODAS, "apresentacao": escolha},
                 format="json")  # fmt: skip
    assert r.status_code == 201
    codigo = r.json()["url"].rsplit("/", 1)[1]
    api.force_authenticate(None)
    d = api.get(reverse("relatorio-publico", args=[codigo])).json()
    assert [(q["chave"], q["fundo"]) for q in d["quadros"]] == [("visitas", "#0f7a60")]


# D-74: cartões da «Atividade em destaque» configuráveis --------------------------------------------------------


def test_destaques_quais_ordem_e_cor(api, u, cenario):
    api.force_authenticate(u)
    url = reverse("angariacao-relatorio-proprietario-dados", args=[cenario.pk])
    d = api.get(url).json()
    assert [x["chave"] for x in d["destaques"]] == ["marketing", "proximas", "visitas", "propostas", "tarefas"]
    escolha = {"destaques": [{"chave": "propostas", "cor": _cor("bordeaux")}, {"chave": "visitas", "cor": None}]}
    d = api.get(url, {"apresentacao": json.dumps(escolha)}).json()
    assert [(x["chave"], x["fundo"], x["texto"]) for x in d["destaques"]] == [
        ("propostas", "#9b2c3a", "#ffffff"), ("visitas", "#ffffff", "#0b1f3a")]  # fmt: skip
    assert d["apresentacao"]["quadros"]  # os quadros ficam com a escolha inicial
    for errada in ({"destaques": [{"chave": "contactos"}]}, {"destaques": [{"chave": "visitas"}] * 2},
                   {"destaques": [{"chave": "visitas", "cor": 999999}]}):  # fmt: skip
        assert api.get(url, {"apresentacao": json.dumps(errada)}).status_code == 400
    # Sem destaques: o PDF continua a sair, sem a «Atividade em destaque».
    r = api.post(reverse("angariacao-relatorio-proprietario", args=[cenario.pk]),
                 {"seccoes": TODAS, "apresentacao": {"destaques": []}}, format="json")  # fmt: skip
    assert r.status_code == 200 and "Atividade em destaque" not in _texto_pdf(r.content)
    r = api.post(reverse("angariacao-relatorio-proprietario", args=[cenario.pk]),
                 {"seccoes": TODAS, "apresentacao": escolha}, format="json")  # fmt: skip
    assert "Atividade em destaque" in _texto_pdf(r.content)
