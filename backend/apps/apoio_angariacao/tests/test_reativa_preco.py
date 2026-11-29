"""Apoio à Angariação — Fase D (D-60): angariação reativa e ferramentas de preço. Dados fictícios."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.angariacoes.models import Angariacao
from apps.apoio_angariacao.models import Guiao, ReuniaoAngariacao
from apps.apoio_angariacao.preco import tempo_ate_pedido
from apps.configuracao.models import ValorLista
from apps.contas.models import Perfil
from apps.entidades.models import Entidade
from apps.imoveis.models import Imovel
from apps.localizacao.models import Concelho, Distrito
from apps.oportunidades.models import Oportunidade
from apps.procuras.models import Procura
from apps.propostas.models import Proposta
from apps.visitas.models import Visita

pytestmark = pytest.mark.django_db
HOJE = timezone.localdate()


def v(lista, nome=None, categoria=None):
    qs = ValorLista.objects.filter(lista__chave=lista)
    return qs.get(nome=nome) if nome else qs.filter(categoria=categoria).first()


@pytest.fixture
def u(criar_utilizador, equipa_norte):
    return criar_utilizador(Perfil.CONSULTOR, equipa_norte)


@pytest.fixture
def procura(u):
    d = Distrito.objects.create(codigo="99", nome="Distrito Ensaio")
    c = Concelho.objects.create(codigo="9901", nome="Vila Ensaio", distrito=d)
    comprador = Entidade.objects.create(nome="Comprador", apelido="Ficticio", responsavel=u)
    p = Procura.objects.create(
        entidade=comprador, responsavel=u, orcamento_max=Decimal("300000"), imp_tipologias="obrigatorio"
    )
    p.tipologias.set([v("tipologias", "T3")])
    p.concelhos.set([c])
    return p


def oportunidade(u, nome, **kw):
    e = Entidade.objects.create(nome=nome, apelido="Ficticio", responsavel=u)
    base = {
        "entidade": e,
        "responsavel": u,
        "estado": v("estados_oportunidade", categoria="perdida"),
        "tipologia": v("tipologias", "T3"),
        "localidade": "Vila Ensaio",
        "preco_pretendido": Decimal("290000"),
    }
    return Oportunidade.objects.create(**{**base, **kw})  # fmt: skip


def test_proprietarios_que_recusaram(api, u, procura, criar_utilizador, equipa_sul):
    certa = oportunidade(u, "Ana")
    oportunidade(u, "Bruno", tipologia=v("tipologias", "T2"))  # tipologia diferente
    oportunidade(u, "Carla", preco_pretendido=Decimal("400000"))  # acima do orçamento + tolerância
    oportunidade(u, "Dora", estado=v("estados_oportunidade", categoria="aberta"))  # em curso, sem recusa
    reuniao = oportunidade(u, "Eva", estado=v("estados_oportunidade", categoria="aberta"), localidade="Outra Terra")
    ReuniaoAngariacao.objects.create(oportunidade=reuniao, data=timezone.now(), checklist=[], responsavel=u,
                                     resultado=v("resultados_reuniao", categoria="recusou"))  # fmt: skip
    api.force_authenticate(u)
    r = api.get(reverse("angariacao-reativa") + f"?procura={procura.pk}")
    assert r.status_code == 200, r.content
    d = r.json()
    assert d["procura"]["historia"] == {"tipologia": "T3", "zona": "Vila Ensaio", "preco": "300 000 €"}
    refs = [x["oportunidade"]["referencia"] for x in d["resultados"]]
    assert refs[0] == certa.referencia and len(refs) == 2
    eva = d["resultados"][1]
    assert eva["motivo"] == "recusou na última reunião"
    local = next(c for c in eva["criterios"] if c["criterio"] == "localizacao")
    assert local["estado"] == "desconhecido" and "confirme" in local["detalhe"]
    # Outra equipa não vê a procura.
    api.force_authenticate(criar_utilizador(Perfil.CONSULTOR, equipa_sul))
    assert api.get(reverse("angariacao-reativa") + f"?procura={procura.pk}").status_code == 404


def test_contactar_com_a_historia_do_comprador(api, u, procura):
    op = oportunidade(u, "Ana", tipologia=v("tipologias", "T2"))
    api.force_authenticate(u)
    d = api.get(reverse("angariacao-contactar") + f"?oportunidade={op.pk}&procura={procura.pk}").json()
    assert d["valores"]["tipologia"] == "T3" and d["valores"]["preco"] == "300 000 €"
    assert "Comprador" not in str(d["valores"])  # nunca identifica o comprador
    assert d["sugeridos"][0] == Guiao.objects.get(chave="segunda").pk
    sem = api.get(reverse("angariacao-contactar") + f"?oportunidade={op.pk}").json()
    assert sem["valores"]["tipologia"] == "T2" and sem["procura"] is None


def test_alvo_de_ajuste_e_tempo_ate_ao_valor_pedido(api, u, criar_utilizador):
    im = Imovel.objects.create(responsavel=u, preco=Decimal("300000"))
    cmi = Angariacao.objects.create(imovel=im, responsavel=u, data_inicio=HOJE - timedelta(days=60),
                                    valor_acm=Decimal("270000"))  # fmt: skip
    api.force_authenticate(u)
    url = reverse("angariacao-preco", args=[cmi.pk])
    d = api.get(url).json()
    assert d["alvo"]["faixa"] == "nenhuma" and d["alvo"]["pct_min"] == "10" and d["alvo"]["pct_max"] == "12"
    assert d["alvo"]["preco_alvo"] == ["264000", "270000"]
    assert d["tempo"]["meses"] is None  # sem taxa: nunca se inventa
    assert api.get(url + "?taxa=5").json()["tempo"]["meses"] == "25.9"
    comprador = Entidade.objects.create(nome="Comprador", responsavel=u)
    for _ in range(3):
        Visita.objects.create(entidade=comprador, imovel=im, data=HOJE, responsavel=u,
                              estado=v("estados_visita", categoria="realizada"))  # fmt: skip
    assert api.get(url).json()["alvo"]["faixa"] == "poucas"
    Proposta.objects.create(imovel=im, entidade=comprador, responsavel=u,
                            estado=v("estados_proposta", "Aceite"))  # fmt: skip
    assert api.get(url).json()["alvo"]["faixa"] == "com_propostas"
    # Parâmetros validados no servidor.
    admin = criar_utilizador(Perfil.ADMINISTRADOR)
    api.force_authenticate(admin)
    p = "/api/parametros/preco_alvo_pct_poucas/"
    assert api.patch(p, {"valor": "abc"}, format="json").status_code == 400
    assert api.patch(p, {"valor": "6-9"}, format="json").json()["valor"] == "6 a 9"
    t = "/api/parametros/preco_valorizacao_anual/"
    assert api.patch(t, {"valor": "2 a 3"}, format="json").status_code == 400
    assert api.patch(t, {"valor": "2,5"}, format="json").json()["valor"] == "2.5"


def test_tempo_casos_limite():
    assert tempo_ate_pedido(Decimal("300000"), Decimal("300000"), Decimal("5"))["meses"] == "0"
    assert tempo_ate_pedido(None, Decimal("1"), Decimal("5"))["meses"] is None
    assert tempo_ate_pedido(Decimal("100"), Decimal("110"), Decimal("0"))["meses"] is None
