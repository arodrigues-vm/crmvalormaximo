"""Apoio à Angariação — Fase B (D-60): Contactar, guião preenchido, sugestões e registo estruturado do contacto."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.agenda.models import Compromisso
from apps.agentes.models import Agencia
from apps.apoio_angariacao.models import Guiao, Objecao, RegistoContacto
from apps.configuracao.models import ValorLista
from apps.contas.models import Perfil
from apps.core.models import Interacao, RegistoAuditoria
from apps.entidades.models import Entidade
from apps.oportunidades.models import Oportunidade
from apps.tarefas.models import Tarefa

pytestmark = pytest.mark.django_db


def v(lista, nome=None, categoria=None):
    qs = ValorLista.objects.filter(lista__chave=lista)
    return qs.get(nome=nome) if nome else qs.filter(categoria=categoria).first()


@pytest.fixture
def u(criar_utilizador, equipa_norte):
    return criar_utilizador(Perfil.CONSULTOR, equipa_norte, nome="Ana Consultora", telefone="912345678")


@pytest.fixture
def op(u):
    e = Entidade.objects.create(nome="António", apelido="Silva", responsavel=u,
                                forma_tratamento=v("formas_tratamento", "Senhor"))  # fmt: skip
    return Oportunidade.objects.create(entidade=e, responsavel=u, estado=v("estados_oportunidade", "Contacto"),
                                       localidade="Maia", preco_pretendido="250000.00",
                                       tipologia=v("tipologias", "T3"))  # fmt: skip


def corpo(op, **extra):
    return {"oportunidade": op.pk, "canal": v("tipos_interacao", "Chamada telefónica").pk,
            "resultado": v("resultados_contacto", categoria="sem_resposta").pk, **extra}  # fmt: skip


def test_contexto_preenche_e_sugere(api, u, op, criar_utilizador, equipa_sul):
    Agencia.objects.create(nome="Valor Máximo", tipo=v("tipos_agencia", categoria="propria"), licenca_ami="12345",
                           responsavel=u)  # fmt: skip
    api.force_authenticate(u)
    r = api.get(reverse("angariacao-contactar") + f"?oportunidade={op.pk}")
    assert r.status_code == 200, r.content
    d = r.json()
    assert d["valores"] == {"proprietario": "António", "tratamento": "Senhor", "genero": "masculino",
                            "tipologia": "T3", "zona": "Maia",
                            "preco": "250 000 €", "meuNome": "Ana Consultora", "telefone": "912345678",
                            "agencia": "Valor Máximo", "ami": "12345"}  # fmt: skip
    assert d["sugeridos"][0] == Guiao.objects.get(chave="frio").pk
    assert d["dias_recontacto"] == 30
    outro = criar_utilizador(Perfil.CONSULTOR, equipa_sul)
    api.force_authenticate(outro)
    assert api.get(reverse("angariacao-contactar") + f"?oportunidade={op.pk}").status_code == 404


def test_reuniao_marcada_cria_compromisso_e_sugere_estado(api, u, op):
    api.force_authenticate(u)
    g = Guiao.objects.get(chave="frio")
    url = reverse("contacto-angariacao-list")
    reuniao = v("resultados_contacto", categoria="reuniao_marcada").pk
    passado = (timezone.now() - timedelta(hours=1)).isoformat()
    assert api.post(url, corpo(op, resultado=reuniao, reuniao_em=passado), format="json").status_code == 400
    futuro = timezone.now() + timedelta(days=2)
    obj = Objecao.objects.first()
    r = api.post(url, corpo(op, guiao=g.pk, resultado=reuniao, reuniao_em=futuro.isoformat(), objecoes=[obj.pk],
                            nota="Quer vender até ao verão."), format="json")  # fmt: skip
    assert r.status_code == 201, r.content
    d = r.json()
    assert d["guiao_versao"] == g.versao and d["referencia"].startswith("CNT-")
    assert d["sugestao_estado"]["nome"] == "Pré-angariação"
    op.refresh_from_db()
    assert op.estado.nome == "Contacto"  # não muda sozinho (D-60 g)
    i = Interacao.objects.get(objeto_id=op.pk)
    assert "Reunião marcada" in i.resumo and "Quer vender até ao verão." in i.resumo
    c = Compromisso.objects.get()
    assert c.entidade_id == op.entidade_id and c.responsavel == u and abs(c.inicio - futuro) < timedelta(seconds=1)


def test_recusa_cria_tarefa_e_muda_a_sugestao(api, u, op):
    api.force_authenticate(u)
    prox = timezone.localdate() + timedelta(days=30)
    recusou = v("resultados_contacto", categoria="recusou").pk
    r = api.post(reverse("contacto-angariacao-list"), corpo(op, resultado=recusou, proximo_contacto=str(prox)),
                 format="json")  # fmt: skip
    assert r.status_code == 201
    t = Tarefa.objects.get(pk=r.json()["tarefa"])
    assert (t.prazo, t.origem_modulo, t.origem_id, t.responsavel) == (prox, "oportunidades", op.pk, u)
    d = api.get(reverse("angariacao-contactar") + f"?oportunidade={op.pk}").json()
    assert d["sugeridos"][0] == Guiao.objects.get(chave="segunda").pk
    assert d["ultimo"]["resultado_nome"] == "Recusou"


def test_nao_recomendado_so_com_confirmacao(api, u, op):
    api.force_authenticate(u)
    g = Guiao.objects.get(chave="r-investidor")
    url = reverse("contacto-angariacao-list")
    r = api.post(url, corpo(op, guiao=g.pk), format="json")
    assert r.status_code == 400 and "confirmar_nao_recomendado" in str(r.json()["codigo"])
    r = api.post(url, corpo(op, guiao=g.pk, confirmar_nao_recomendado=True), format="json")
    assert r.status_code == 201 and r.json()["nao_recomendado_confirmado"]
    a = RegistoAuditoria.objects.get(acao="angariacao.contacto_registado")
    assert a.dados["nao_recomendado"] is True
    assert g.pk not in api.get(reverse("angariacao-contactar") + f"?oportunidade={op.pk}").json()["sugeridos"]


def test_oposicao_impede_proximo_contacto_proativo(api, u, op):
    Entidade.objects.filter(pk=op.entidade_id).update(oposicao_marketing=True)
    api.force_authenticate(u)
    url = reverse("contacto-angariacao-list")
    prox = str(timezone.localdate() + timedelta(days=5))
    assert api.post(url, corpo(op, proximo_contacto=prox), format="json").status_code == 400
    assert api.post(url, corpo(op, proximo_contacto=prox, pedido_pelo_cliente=True), format="json").status_code == 201


def test_corrigir_e_ambito(api, u, op, criar_utilizador, equipa_sul):
    api.force_authenticate(u)
    r = api.post(reverse("contacto-angariacao-list"), corpo(op), format="json").json()
    url = reverse("contacto-angariacao-detail", args=[r["id"]])
    novo = v("resultados_contacto", categoria="ligar_mais_tarde").pk
    assert api.patch(url, {"resultado": novo, "versao": 99}, format="json").status_code == 409
    x = api.patch(url, {"resultado": novo, "nota": "Ligar depois das 18h", "versao": r["versao"]}, format="json")
    assert x.status_code == 200 and x.json()["resultado_nome"] == "Ligar mais tarde"
    assert RegistoContacto.historico.filter(id=r["id"]).count() == 2
    assert len(api.get(reverse("contacto-angariacao-list") + f"?oportunidade={op.pk}").json()) == 1
    api.force_authenticate(criar_utilizador(Perfil.CONSULTOR, equipa_sul))
    assert api.get(reverse("contacto-angariacao-list")).json() == []
    assert api.post(reverse("contacto-angariacao-list"), corpo(op), format="json").status_code == 400


def test_sugestoes_configuraveis(api, u, criar_utilizador, equipa_norte):
    api.force_authenticate(u)
    url = reverse("sugestao-guiao-list")
    assert len(api.get(url).json()) == 5  # inclui a linha «com comprador» (Fase D)
    g = Guiao.objects.get(chave="placa")
    assert api.post(url, {"guiao": g.pk}, format="json").status_code == 403
    api.force_authenticate(criar_utilizador(Perfil.RESPONSAVEL, equipa_norte))
    assert api.post(url, {"guiao": g.pk, "estado": v("estados_oportunidade", "Pendente").pk},
                    format="json").status_code == 201  # fmt: skip
    nr = Guiao.objects.get(chave="r-investidor")
    assert api.post(url, {"guiao": nr.pk}, format="json").status_code == 400


def test_forma_de_tratamento_na_entidade(api, u, op):
    api.force_authenticate(u)
    r = api.get(reverse("entidade-detail", args=[op.entidade_id]))
    assert r.json()["nomes"]["forma_tratamento"] == "Senhor"
    assert any(x["nome"] == "Senhora Dona" for x in api.get(reverse("entidade-opcoes")).json()["formas_tratamento"])


def test_tratamento_feminino_e_escolha_no_contactar(api, u, op):
    """D-79: a forma de tratamento tem género (categoria); o Contactar diz se pode gravá-la na ficha."""
    api.force_authenticate(u)
    e = op.entidade
    e.forma_tratamento = v("formas_tratamento", "Senhora Dona")
    e.save()
    d = api.get(reverse("angariacao-contactar") + f"?oportunidade={op.pk}").json()
    assert d["valores"]["tratamento"] == "Senhora Dona" and d["valores"]["genero"] == "feminino"
    assert d["entidade"]["singular"] is True and d["entidade"]["pode_editar"] is True
    assert {x["categoria"] for x in d["formas_tratamento"]} == {"masculino", "feminino"}
    e.forma_tratamento = None
    e.save()
    d = api.get(reverse("angariacao-contactar") + f"?oportunidade={op.pk}").json()
    assert "tratamento" not in d["valores"] and "genero" not in d["valores"]
