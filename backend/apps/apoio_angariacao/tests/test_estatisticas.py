"""Apoio à Angariação — Fase E (D-60): estatísticas. Dados fictícios."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.angariacoes.models import Angariacao
from apps.apoio_angariacao.estatisticas import racio
from apps.apoio_angariacao.models import Guiao, Objecao, ReuniaoAngariacao
from apps.configuracao.models import ValorLista
from apps.contas.models import Perfil
from apps.entidades.models import Entidade
from apps.imoveis.models import Imovel
from apps.oportunidades.models import Oportunidade
from apps.propostas.models import Proposta, Ronda

pytestmark = pytest.mark.django_db
HOJE = timezone.localdate()
URL = "/api/angariacao/estatisticas/"


def v(lista, nome=None, categoria=None):
    qs = ValorLista.objects.filter(lista__chave=lista)
    return qs.get(nome=nome) if nome else qs.filter(categoria=categoria).first()


@pytest.fixture
def u(criar_utilizador, equipa_norte):
    return criar_utilizador(Perfil.CONSULTOR, equipa_norte, nome="Ana Consultora")


def op_de(u, nome="Maria", **kw):
    e = Entidade.objects.create(nome=nome, apelido="Ficticia", responsavel=u)
    return Oportunidade.objects.create(entidade=e, responsavel=u, estado=v("estados_oportunidade", "Contacto"), **kw)


def contactar(api, op, guiao, resultado, objecoes=()):
    corpo = {"oportunidade": op.pk, "canal": v("tipos_interacao", "Chamada telefónica").pk, "guiao": guiao.pk,
             "resultado": v("resultados_contacto", categoria=resultado).pk,
             "objecoes": [o.pk for o in objecoes]}  # fmt: skip
    if resultado == "reuniao_marcada":
        corpo["reuniao_em"] = (timezone.now() + timedelta(days=2)).isoformat()
    r = api.post(reverse("contacto-angariacao-list"), corpo, format="json")
    assert r.status_code == 201, r.content


def reuniao(op, u, categoria, objecoes=()):
    r = ReuniaoAngariacao.objects.create(oportunidade=op, data=timezone.now(), checklist=[], responsavel=u,
                                         resultado=v("resultados_reuniao", categoria=categoria))  # fmt: skip
    r.objecoes.set(objecoes)


def test_funil_racios_objecoes_e_guioes(api, u, criar_utilizador, equipa_sul):
    api.force_authenticate(u)
    g1, g2 = Guiao.objects.get(chave="frio"), Guiao.objects.get(chave="segunda")
    o1 = Objecao.objects.ativos().order_by("pk").first()
    a, b = op_de(u, "A"), op_de(u, "B")
    for _ in range(3):
        contactar(api, a, g1, "sem_resposta")
    contactar(api, a, g1, "reuniao_marcada", [o1])
    contactar(api, b, g2, "reuniao_marcada")
    reuniao(a, u, "acordo_exclusivo", [o1])
    reuniao(b, u, "recusou", [o1])
    # Outra equipa: não conta para quem não a pode ver.
    outro = criar_utilizador(Perfil.CONSULTOR, equipa_sul)
    reuniao(op_de(outro, "C"), outro, "acordo_exclusivo")

    d = api.get(URL).json()
    t = d["total"]
    assert (t["contactos"], t["reunioes_marcadas"], t["reunioes_realizadas"], t["acordos_exclusivo"]) == (5, 2, 2, 1)
    assert t["racio_reuniao"] == "40.0" and t["racio_acordo"] == "50.0"
    assert not t["aviso_reuniao"] and not t["aviso_acordo"]
    assert [c["nome"] for c in d["consultores"]] == ["Ana Consultora"]
    obj = d["objecoes"][0]
    assert obj["id"] == o1.pk and obj["ouvida"] == 3 and obj["reunioes"] == 2 and obj["pct_acordo"] == "50.0"
    frio = next(g for g in d["guioes"] if g["id"] == g1.pk)
    assert frio["usos"] == 4 and frio["taxa"] == "25.0" and frio["versoes"][0]["versao"] == g1.versao
    # Filtro por um responsável que não pode ver → recusado.
    assert api.get(URL + f"?responsavel={outro.pk}").status_code == 400
    # Período sem nada.
    assert api.get(URL + "?inicio=2020-01-01&fim=2020-12-31").json()["total"]["racio_reuniao"] is None


def test_dias_ate_venda_e_carteira(api, u):
    api.force_authenticate(u)
    im = Imovel.objects.create(responsavel=u, tipo=v("tipos_imovel", "Apartamento"))
    Angariacao.objects.create(imovel=im, responsavel=u, data_inicio=HOJE - timedelta(days=40),
                              regime=v("regimes_cmi", categoria="exclusivo"))  # fmt: skip
    loja = Imovel.objects.create(responsavel=u, tipo=v("tipos_imovel", "Loja"))
    Angariacao.objects.create(
        imovel=loja, responsavel=u, data_inicio=HOJE, regime=v("regimes_cmi", categoria="exclusivo")
    )
    comprador = Entidade.objects.create(nome="Comprador", responsavel=u)
    p = Proposta.objects.create(imovel=im, entidade=comprador, responsavel=u, estado=v("estados_proposta", "Aceite"))
    Ronda.objects.create(proposta=p, numero=1, autor="comprador", data=HOJE - timedelta(days=10), valor=Decimal("1"))
    Ronda.objects.create(proposta=p, numero=2, autor="proprietario", data=HOJE - timedelta(days=5), valor=Decimal("2"))
    t = api.get(URL).json()["total"]
    assert t["dias_ate_venda"] == "35.0" and t["vendas_com_dias"] == 1
    # D-88: com data de aceitação, conta essa (aceite 2 dias depois da última contraproposta).
    Proposta.objects.filter(pk=p.pk).update(data_aceitacao=HOJE - timedelta(days=3))
    assert api.get(URL).json()["total"]["dias_ate_venda"] == "37.0"
    assert t["carteira_exclusivos"] == 1  # a loja não é residencial


def test_racio():
    assert racio(0, 0) is None and racio(1, 3) == "33.3"
