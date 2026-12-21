"""Dashboard e Estatísticas configuráveis (F4-06, Cap. 21, AT-06, D-56)."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.contenttypes.models import ContentType
from django.urls import reverse
from django.utils import timezone

from apps.comissoes.models import Comissao
from apps.comissoes.tests.test_api import apurar, pessoas, transacao, v  # noqa: F401 — fixture e auxiliares
from apps.contas.models import Ambito, Operacao, PermissaoUtilizador
from apps.core.models import Interacao
from apps.entidades.models import Entidade
from apps.faturacao.tests.test_api import comissao, documento  # noqa: F401
from apps.oportunidades.models import Oportunidade
from apps.painel.servicos import WIDGETS

pytestmark = pytest.mark.django_db
HOJE = timezone.localdate()
INICIO = HOJE - timedelta(days=60)


def concluir(t, dias_atras=10):
    t.estado = v("estados_transacao", "Concluída")
    t.data_escritura = HOJE - timedelta(days=dias_atras)
    t.save()
    return t


def estatisticas(api, **p):
    return api.get(reverse("estatisticas"), {"inicio": str(INICIO), "fim": str(HOJE), **p})


def test_at06_vendas_por_escritura_e_comissao_media(api, pessoas):  # noqa: F811
    """AT-06: vendas pela escritura no período; Comissão Média inclui 0 confirmado e exclui por apurar."""
    p = pessoas
    a = concluir(transacao(p, consultor_imovel=p.ana, consultor_comprador=None, valor="200000"))
    b = concluir(transacao(p, consultor_imovel=p.ana, consultor_comprador=None, valor="100000",
                           modalidade="percentagem_base"))  # fmt: skip
    c = concluir(transacao(p, consultor_imovel=p.ana, consultor_comprador=None, valor="300000",
                           modalidade="percentagem_base"))  # fmt: skip
    concluir(transacao(p, consultor_imovel=p.ana, consultor_comprador=None, valor="999999"), dias_atras=400)
    transacao(p, consultor_imovel=p.ana, consultor_comprador=None, valor="888888")  # em preparação
    concluir(transacao(p, consultor_imovel=p.ana, consultor_comprador=None, valor="750", operacao="Arrendamento"))
    api.force_authenticate(p.admin)
    assert apurar(api, a).json()["valor_final"] == "10000.00"
    cb = apurar(api, b).json()
    r = api.patch(
        reverse("comissao-detail", args=[cb["id"]]), {"versao": cb["versao"], "valor_final": "0"}, format="json"
    )  # fmt: skip — zero confirmado
    assert r.json()["valor_final"] == "0.00"
    assert apurar(api, c).json()["valor_final"] is None  # por apurar (desconhecido ≠ zero)

    m = estatisticas(api).json()["metricas"]
    assert m["volume_total"] == "600000.00" and m["n_transacoes"] == 3 and m["ticket_medio"] == "200000.00"
    # Partilha (só a angariação é nossa): 1 transação por negócio; a comissão é a da componente (50 % de 10.000 €).
    assert m["comissoes"] == {
        "acesso": True, "apuradas": "5000.00", "media": "2500.00", "n_apuradas": 2, "n_zero": 1,
        "n_por_apurar": 1, "n_sem_acesso": 0,
    }  # fmt: skip
    # Sem dados no período: zeros e médias vazias (sem dividir por zero).
    vazio = api.get(reverse("estatisticas"), {"inicio": str(HOJE + timedelta(days=1)),
                                              "fim": str(HOJE + timedelta(days=2))}).json()["metricas"]  # fmt: skip
    assert vazio["n_transacoes"] == 0 and vazio["ticket_medio"] is None and vazio["comissoes"]["media"] is None


def test_comissao_sem_iva_mesmo_com_iva_incluido_no_cmi(api, pessoas):  # noqa: F811
    p = pessoas
    t = concluir(transacao(p, consultor_imovel=p.ana, consultor_comprador=None, inclui_iva=True))
    api.force_authenticate(p.admin)
    c = apurar(api, t).json()
    sem_iva = c["valor_final"]
    assert Decimal(sem_iva) < Decimal("10000")  # 10.000 € com IVA incluído → valor sem IVA
    # Só a componente angariação é nossa: conta o seu valor, sem IVA.
    assert estatisticas(api).json()["metricas"]["comissoes"]["apuradas"] == c["resumo"]["angariacao"]["valor"]


def test_pagas_aos_consultores_pela_data_efetiva_e_sem_iva(api, pessoas, comissao):  # noqa: F811
    """Base 1.000 € + IVA 230 € − retenção 250 € = 980 € a pagar. Cada pagamento conta na sua data; 490 € pagos
    no período correspondem a 500 € sem IVA."""
    d = documento(api, comissao, pessoas.ana, base="1000.00", retencao="250.00",
                  data_emissao=str(HOJE - timedelta(days=200))).json()  # fmt: skip
    url = reverse("documento-consultor-pagamento", args=[d["id"]])
    for dias in (100, 5):
        r = api.post(url, {"data_efetiva": str(HOJE - timedelta(days=dias)), "valor": "490"}, format="json")
        assert r.status_code == 201, r.content
    assert estatisticas(api).json()["metricas"]["pagas_consultores"] == "500.00"
    tudo = api.get(reverse("estatisticas"), {"inicio": str(HOJE - timedelta(days=300)), "fim": str(HOJE)}).json()
    assert tudo["metricas"]["pagas_consultores"] == "1000.00"
    # A Ana vê o que lhe foi pago; o Rui não vê pagamentos de outros.
    api.force_authenticate(pessoas.ana)
    assert estatisticas(api).json()["metricas"]["pagas_consultores"] == "500.00"
    api.force_authenticate(pessoas.rui)
    assert estatisticas(api).json()["metricas"]["pagas_consultores"] == "0.00"


def test_sem_fuga_de_contagens(api, pessoas):  # noqa: F811
    p = pessoas
    concluir(transacao(p, consultor_imovel=p.ana, consultor_comprador=None, valor="200000"))
    t_rui = concluir(transacao(p, consultor_imovel=p.rui, consultor_comprador=None, valor="50000"))
    t_rui.responsavel = p.rui
    t_rui.save()
    api.force_authenticate(p.rui)
    r = estatisticas(api).json()
    assert r["metricas"]["n_transacoes"] == 1 and r["metricas"]["volume_total"] == "50000.00"
    assert [x["id"] for x in r["filtros"]["pessoas"]] == [p.rui.pk] and r["filtros"]["equipas"] == []
    assert estatisticas(api, responsavel=p.ana.pk).status_code == 400  # fora do que pode consultar
    transacoes = next(x for x in r["contagens"] if x["chave"] == "transacoes")
    assert transacoes["total"] == 1
    assert api.get(reverse("painel-widget", args=["resumo_financeiro"])).json()["n_transacoes"] == 1
    # O Responsável da equipa vê as duas e pode filtrar por pessoa.
    api.force_authenticate(p.resp)
    assert estatisticas(api).json()["metricas"]["n_transacoes"] == 2
    assert estatisticas(api, responsavel=p.rui.pk).json()["metricas"]["n_transacoes"] == 1
    # Sem acesso à Faturação, as comissões não aparecem (nem por zero).
    PermissaoUtilizador.objects.create(utilizador=p.rui, modulo="faturacao", operacao=Operacao.CONSULTAR,
                                       ambito=Ambito.NENHUM)  # fmt: skip
    api.force_authenticate(p.rui)
    c = estatisticas(api).json()["metricas"]
    assert c["comissoes"]["acesso"] is False and c["comissoes"]["apuradas"] is None
    assert c["pagas_consultores"] is None


def test_cada_utilizador_escolhe_os_seus_quadros(api, pessoas):  # noqa: F811
    api.force_authenticate(pessoas.ana)
    inicial = api.get(reverse("painel")).json()
    assert inicial["personalizado"] is False
    assert [w["chave"] for w in inicial["widgets"]] == list(WIDGETS) and all(w["ativo"] for w in inicial["widgets"])
    escolha = [{"chave": "alertas", "ativo": True, "titulo": "O que me falta"},
               {"chave": "o_meu_dia", "ativo": False}]  # fmt: skip
    r = api.put(reverse("painel"), {"widgets": escolha, "contadores": ["tarefas", "imoveis"]}, format="json")
    assert r.status_code == 200, r.content
    w = r.json()["widgets"]
    assert [x["chave"] for x in w[:2]] == ["alertas", "o_meu_dia"] and w[0]["titulo"] == "O que me falta"
    assert w[1]["ativo"] is False and len(w) == len(WIDGETS)  # os não indicados entram no fim
    assert r.json()["contadores"] == ["tarefas", "imoveis"]
    contadores = api.get(reverse("painel-widget", args=["contadores"])).json()["contadores"]
    assert [c["chave"] for c in contadores] == ["tarefas", "imoveis"]
    # Validação no servidor.
    mau = {"widgets": [{"chave": "nao_existe", "ativo": True}], "contadores": []}
    assert api.put(reverse("painel"), mau, format="json").status_code == 400
    rep = {"widgets": escolha + escolha, "contadores": []}
    assert api.put(reverse("painel"), rep, format="json").status_code == 400
    # Outro utilizador não é afetado; repor volta ao inicial.
    api.force_authenticate(pessoas.rui)
    assert api.get(reverse("painel")).json()["personalizado"] is False
    api.force_authenticate(pessoas.ana)
    assert api.post(reverse("painel-repor")).json()["personalizado"] is False


def test_quadros_sem_acesso_nao_aparecem(api, pessoas):  # noqa: F811
    for op in Operacao.values:
        PermissaoUtilizador.objects.create(utilizador=pessoas.ana, modulo="oportunidades", operacao=op,
                                           ambito=Ambito.NENHUM)  # fmt: skip
    api.force_authenticate(pessoas.ana)
    chaves = [w["chave"] for w in api.get(reverse("painel")).json()["widgets"]]
    assert "leads" not in chaves
    assert api.get(reverse("painel-widget", args=["leads"])).status_code == 403
    PermissaoUtilizador.objects.create(utilizador=pessoas.ana, modulo="dashboard", operacao=Operacao.CONSULTAR,
                                       ambito=Ambito.NENHUM)  # fmt: skip
    assert api.get(reverse("painel")).status_code == 403


def test_todos_os_quadros_respondem(api, pessoas):  # noqa: F811
    concluir(transacao(pessoas, consultor_imovel=pessoas.ana, consultor_comprador=None))
    api.force_authenticate(pessoas.admin)
    for chave in WIDGETS:
        r = api.get(reverse("painel-widget", args=[chave]))
        assert r.status_code == 200, (chave, r.content)
    r = api.get(reverse("painel-widget", args=["resumo_financeiro"]), {"inicio": str(INICIO), "fim": str(HOJE)})
    assert r.json()["n_transacoes"] == 1 and r.json()["volume_este_mes"] is not None
    assert api.get(reverse("painel-widget", args=["resumo_financeiro"]), {"inicio": "x"}).status_code == 400


def test_leads_por_contactar(api, pessoas):  # noqa: F811
    ana = pessoas.ana
    dono = Entidade.objects.create(nome="Carla Proprietária", responsavel=ana)
    o = Oportunidade.objects.create(entidade=dono, estado=v("estados_oportunidade", "Contacto"), responsavel=ana)
    Oportunidade.objects.create(entidade=dono, estado=v("estados_oportunidade", "Angariado"), responsavel=ana)
    api.force_authenticate(ana)

    def leads():
        return api.get(reverse("painel-widget", args=["leads"])).json()["contadores"][0]["n"]

    assert leads() == 1  # aberta e sem contacto
    i = Interacao.objects.create(
        tipo_conteudo=ContentType.objects.get_for_model(Oportunidade), objeto_id=o.pk,
        tipo=v("tipos_interacao", "Chamada telefónica"), momento=timezone.now() - timedelta(days=30),
        resumo="Primeiro contacto", criado_por=ana,
    )  # fmt: skip
    assert leads() == 1  # o último contacto é antigo
    Interacao.objects.filter(pk=i.pk).update(momento=timezone.now() - timedelta(days=1))
    assert leads() == 0
    Interacao.objects.filter(pk=i.pk).update(anulada_em=timezone.now())
    assert leads() == 1  # contacto anulado não conta
    r = api.get(reverse("oportunidade-list"), {"sem_contacto": "1"}).json()
    assert [x["id"] for x in r["results"]] == [o.pk]


def test_pleno_conta_duas_transacoes_e_cada_uma_e_do_seu_consultor(api, pessoas):  # noqa: F811
    """D-93: pleno (também partilha interna) = 2 transações, cada uma com o valor do imóvel; partilha = 1."""
    p = pessoas
    pleno = concluir(transacao(p, consultor_imovel=p.ana, consultor_comprador=p.rui, valor="200000"))
    concluir(transacao(p, consultor_imovel=None, consultor_comprador=p.rui, valor="100000"))  # partilha
    api.force_authenticate(p.admin)
    apurar(api, pleno)  # 10.000 €: 5.000 € angariação (Ana) + 5.000 € venda (Rui)
    m = estatisticas(api).json()["metricas"]
    assert (m["n_transacoes"], m["volume_total"], m["ticket_medio"]) == (3, "500000.00", "166666.67")
    assert m["comissoes"]["apuradas"] == "10000.00" and m["comissoes"]["n_apuradas"] == 2
    assert m["comissoes"]["n_por_apurar"] == 1
    # Cada transação pertence ao consultor da sua componente.
    ana = estatisticas(api, responsavel=p.ana.pk).json()["metricas"]
    assert (ana["n_transacoes"], ana["volume_total"], ana["comissoes"]["apuradas"]) == (1, "200000.00", "5000.00")
    rui = estatisticas(api, responsavel=p.rui.pk).json()["metricas"]
    assert (rui["n_transacoes"], rui["volume_total"]) == (2, "300000.00")
    assert sum(x["n_transacoes"] for x in estatisticas(api).json()["evolucao"]) == 3
    # O Rui não é responsável pela ficha do negócio pleno (é a Ana), mas conta a sua transação de venda.
    api.force_authenticate(p.rui)
    m = estatisticas(api).json()["metricas"]
    assert (m["n_transacoes"], m["volume_total"]) == (2, "300000.00")


def test_evolucao_mensal_e_contagens(api, pessoas):  # noqa: F811
    concluir(transacao(pessoas, consultor_imovel=pessoas.ana, consultor_comprador=None))
    api.force_authenticate(pessoas.admin)
    r = estatisticas(api).json()
    assert sum(m["n_transacoes"] for m in r["evolucao"]) == 1
    assert all(len(m["mes"]) == 7 for m in r["evolucao"])
    assert {x["chave"] for x in r["contagens"]} >= {"angariacoes", "transacoes", "imoveis"}
    assert Comissao.objects.count() == 0  # as estatísticas nunca criam registos
