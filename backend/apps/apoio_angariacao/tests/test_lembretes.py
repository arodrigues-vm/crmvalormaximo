"""Apoio à Angariação — Fase F (D-60): tarefa «Confirmar reunião» no turno anterior. Dados fictícios."""

from datetime import datetime, time, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.apoio_angariacao.lembretes import turno_anterior
from apps.apoio_angariacao.models import RegistoContacto, ReuniaoAngariacao
from apps.configuracao.models import Parametro, ValorLista
from apps.contas.models import Perfil
from apps.entidades.models import Entidade
from apps.oportunidades.models import Oportunidade
from apps.tarefas.models import Tarefa

pytestmark = pytest.mark.django_db
DIA = timezone.localdate() + timedelta(days=5)


def v(lista, nome=None, categoria=None):
    qs = ValorLista.objects.filter(lista__chave=lista)
    return qs.get(nome=nome) if nome else qs.filter(categoria=categoria).first()


def em(hora: int):
    return timezone.make_aware(datetime.combine(DIA, time(hora, 0)))


@pytest.fixture
def u(criar_utilizador, equipa_norte):
    return criar_utilizador(Perfil.CONSULTOR, equipa_norte)


@pytest.fixture
def op(u):
    e = Entidade.objects.create(nome="Rita", apelido="Ficticia", responsavel=u)
    return Oportunidade.objects.create(entidade=e, responsavel=u, estado=v("estados_oportunidade", "Contacto"))


def marcar(api, op, hora):
    corpo = {"oportunidade": op.pk, "canal": v("tipos_interacao", "Chamada telefónica").pk,
             "resultado": v("resultados_contacto", categoria="reuniao_marcada").pk,
             "reuniao_em": em(hora).isoformat()}  # fmt: skip
    r = api.post(reverse("contacto-angariacao-list"), corpo, format="json")
    assert r.status_code == 201, r.content
    return RegistoContacto.objects.get(pk=r.json()["id"])


def test_turno_anterior():
    assert turno_anterior(em(10)) == (DIA - timedelta(days=1), "tarde")
    assert turno_anterior(em(15)) == (DIA, "manhã")
    amanha_cedo = timezone.make_aware(datetime.combine(timezone.localdate() + timedelta(days=1), time(9, 0)))
    assert turno_anterior(amanha_cedo)[0] == timezone.localdate()  # a tarde de hoje


def test_contacto_cria_e_reuniao_reaproveita_e_atualiza(api, u, op):
    api.force_authenticate(u)
    c = marcar(api, op, 10)
    t = c.tarefa_confirmacao
    assert t is not None and t.prazo == DIA - timedelta(days=1) and "Confirmar reunião com Rita Ficticia" in t.titulo
    assert "tarde" in t.descricao and t.origem_modulo == "oportunidades" and t.origem_id == op.pk
    # A tarefa ligada a uma oportunidade abre (antes dava erro ao descrever a origem).
    ficha = api.get(f"/api/tarefas/{t.pk}/")
    assert ficha.status_code == 200 and op.referencia in str(ficha.json()["origem"])
    r = api.post(reverse("reuniao-angariacao-list"), {"oportunidade": op.pk, "data": em(10).isoformat()}, format="json")
    assert r.status_code == 201, r.content
    assert r.json()["tarefa_confirmacao"] == t.pk  # a mesma tarefa, sem duplicar
    url = reverse("reuniao-angariacao-detail", args=[r.json()["id"]])
    x = api.patch(url, {"data": em(16).isoformat(), "versao": r.json()["versao"]}, format="json")
    assert x.status_code == 200, x.content
    assert x.json()["tarefa_confirmacao_prazo"] == DIA.isoformat()
    t.refresh_from_db()
    assert "manhã" in t.descricao and t.historico.count() == 2
    assert Tarefa.objects.filter(titulo__startswith="Confirmar reunião").count() == 1


def test_reuniao_direta_e_parametro_desligado(api, u, op):
    api.force_authenticate(u)
    r = api.post(reverse("reuniao-angariacao-list"), {"oportunidade": op.pk, "data": em(11).isoformat()}, format="json")
    assert ReuniaoAngariacao.objects.get(pk=r.json()["id"]).tarefa_confirmacao is not None
    Parametro.objects.update_or_create(chave="angariacao_confirmar_reuniao", defaults={"valor": False})
    c = marcar(api, op, 10)
    assert c.tarefa_confirmacao is None
    # Reunião no passado: nada a confirmar.
    p = api.post(reverse("reuniao-angariacao-list"), {"oportunidade": op.pk,
                 "data": (timezone.now() - timedelta(days=1)).isoformat()}, format="json")  # fmt: skip
    assert p.json()["tarefa_confirmacao"] is None
