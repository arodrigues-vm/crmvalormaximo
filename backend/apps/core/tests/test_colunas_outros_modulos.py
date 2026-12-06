"""Colunas e filtros dos campos acrescentados na Agenda, no Apoio à Angariação e em Agentes/Agências (D-69)."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.agenda.models import Compromisso
from apps.agentes.models import Agencia, Agente
from apps.apoio_angariacao.models import Guiao, Objecao
from apps.configuracao.models import ValorLista
from apps.contas.models import Perfil
from apps.entidades.models import Entidade
from apps.visitas.models import Visita

pytestmark = pytest.mark.django_db
CAMPOS = reverse("campos-personalizados")
HOJE = timezone.localdate()


def campo(api, ecra, completo=False, **dados):
    r = api.post(CAMPOS, {"ecra": ecra, "na_lista": True, "nos_filtros": True, **dados}, format="json")
    assert r.status_code == 201, r.content
    return r.json() if completo else r.json()["chave"]


@pytest.fixture
def admin(api, criar_utilizador):
    u = criar_utilizador(Perfil.ADMINISTRADOR)
    api.force_authenticate(u)
    return u


def linhas(resposta):
    assert resposta.status_code == 200, resposta.content
    d = resposta.json()
    return d["results"] if isinstance(d, dict) else d


@pytest.mark.parametrize(
    ("ecra", "modelo", "rota"),
    [("agentes", Agente, "agente-list"), ("agencias", Agencia, "agencia-list")],
)
def test_agentes_e_agencias(api, admin, ecra, modelo, rota):
    zona = campo(api, ecra, nome="Zona de atuação", tipo="texto")
    a = modelo.objects.create(nome="Alfa Ensaio", responsavel=admin, campos_personalizados={zona: "Cascais"})
    b = modelo.objects.create(nome="Beta Ensaio", responsavel=admin, campos_personalizados={zona: "Porto"})
    por_id = {x["id"]: x for x in linhas(api.get(reverse(rota)))}
    assert por_id[a.pk]["campos_lista"][zona] == "Cascais"
    assert {x["id"] for x in linhas(api.get(reverse(rota), {zona: "casc"}))} == {a.pk}
    assert b.pk not in {x["id"] for x in linhas(api.get(reverse(rota), {zona: "casc"}))}


def test_guioes_e_objecoes(api, admin):
    nivel = campo(api, "guioes", nome="Nível", tipo="inteiro")
    g1, g2 = Guiao.objects.filter(ativo=True).order_by("id")[:2]
    g1.campos_personalizados = {nivel: 3}
    g1.save()
    por_id = {x["id"]: x for x in linhas(api.get(reverse("guiao-list")))}
    assert por_id[g1.pk]["campos_lista"][nivel] == "3" and por_id[g2.pk]["campos_lista"][nivel] is None
    assert [x["id"] for x in linhas(api.get(reverse("guiao-list"), {f"{nivel}__de": "2"}))] == [g1.pk]

    testada = campo(api, "objecoes", nome="Testada", tipo="sim_nao")
    o = Objecao.objects.filter(ativo=True).first()
    o.campos_personalizados = {testada: True}
    o.save()
    assert [x["id"] for x in linhas(api.get(reverse("objecao-list"), {testada: "sim"}))] == [o.pk]


def test_agenda_colunas_e_filtros_so_nos_compromissos(api, admin):
    def_sala = campo(api, "agenda", completo=True, nome="Sala", tipo="lista_multipla")
    sala = def_sala["chave"]
    r = api.post(reverse("listas-adicionar", args=[def_sala["lista"]]), {"nome": "Sala 1"}, format="json")
    s1 = next(x["id"] for x in r.json()["valores"] if x["nome"] == "Sala 1")
    inicio = timezone.now().replace(hour=12) + timedelta(days=1)
    agendado = ValorLista.objects.get(lista__chave="estados_compromisso", nome="Agendado")
    c1 = Compromisso.objects.create(titulo="Na sala 1", inicio=inicio, responsavel=admin, estado=agendado,
                                    campos_personalizados={sala: [s1]})  # fmt: skip
    c2 = Compromisso.objects.create(titulo="Sem sala", inicio=inicio, responsavel=admin, estado=agendado)
    ent = Entidade.objects.create(nome="Comprador Ensaio", responsavel=admin)
    Visita.objects.create(entidade=ent, data=HOJE + timedelta(days=1), responsavel=admin)
    url = reverse("compromisso-eventos")
    base = {"inicio": str(HOJE), "fim": str(HOJE + timedelta(days=2))}
    todos = linhas(api.get(url, base))
    origens = {x["origem"] for x in todos}
    assert {"compromisso", "visita"} <= origens
    por_chave = {x["chave"]: x for x in todos}
    assert por_chave[f"compromisso-{c1.pk}"]["campos_lista"][sala] == "Sala 1"
    assert por_chave[f"compromisso-{c2.pk}"]["campos_lista"][sala] is None
    # Com o filtro, só os compromissos que lhe obedecem (os outros acontecimentos não têm estes campos).
    filtrados = linhas(api.get(url, {**base, sala: str(s1)}))
    assert [x["chave"] for x in filtrados] == [f"compromisso-{c1.pk}"]
    # Filtro vazio não esconde nada.
    assert len(linhas(api.get(url, {**base, sala: ""}))) == len(todos)
