"""Vistas Cartões e Quadro (F2-04, AT-03, D-66): os mesmos registos autorizados e as mesmas validações."""

from datetime import time, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.configuracao.models import ValorLista
from apps.contas.models import Perfil
from apps.entidades.models import Entidade
from apps.oportunidades.models import Oportunidade
from apps.visitas.models import Visita

pytestmark = pytest.mark.django_db


def v(lista, nome):
    return ValorLista.objects.get(lista__chave=lista, nome=nome)


def test_quadro_mesmos_registos_e_filtros(api, criar_utilizador):
    ana, rui = criar_utilizador(Perfil.CONSULTOR), criar_utilizador(Perfil.CONSULTOR)
    dona = Entidade.objects.create(nome="Proprietária Ensaio", responsavel=ana)
    o1 = Oportunidade.objects.create(entidade=dona, responsavel=ana, estado=v("estados_oportunidade", "Contacto"),
                                     localidade="Lisboa")  # fmt: skip
    Oportunidade.objects.create(entidade=dona, responsavel=ana, estado=v("estados_oportunidade", "Cancelado"))
    Oportunidade.objects.create(entidade=dona, responsavel=rui, estado=v("estados_oportunidade", "Contacto"))
    api.force_authenticate(ana)
    r = api.get(reverse("oportunidade-quadro"))
    assert r.status_code == 200, r.content
    d = r.json()
    # Só os dela (como na lista), com as colunas da lista configurável e a versão para mover.
    assert d["total"] == 2 and api.get(reverse("oportunidade-list")).json()["count"] == 2
    assert [c["nome"] for c in d["colunas"]][:2] == ["Contacto", "Pré-angariação"] and d["editavel"]
    reg = next(x for x in d["registos"] if x["id"] == o1.pk)
    assert reg["quadro_coluna"] == o1.estado_id and reg["versao"] == o1.versao and reg["quadro_editavel"]
    # Os filtros da lista aplicam-se ao quadro.
    assert api.get(reverse("oportunidade-quadro"), {"categoria": "perdida"}).json()["total"] == 1
    # Mover = gravar o estado com a versão (mesmas validações e auditoria da edição).
    nova = v("estados_oportunidade", "Pré-angariação")
    r = api.patch(reverse("oportunidade-detail", args=[o1.pk]), {"estado": nova.pk, "versao": o1.versao},
                  format="json")  # fmt: skip
    assert r.status_code == 200, r.content
    r = api.patch(reverse("oportunidade-detail", args=[o1.pk]), {"estado": nova.pk, "versao": o1.versao},
                  format="json")  # fmt: skip
    assert r.status_code == 409  # versão antiga: alterado entretanto


def test_quadro_nao_contorna_validacoes(api, criar_utilizador):
    u = criar_utilizador(Perfil.CONSULTOR)
    e = Entidade.objects.create(nome="Comprador Ensaio", responsavel=u)
    amanha = timezone.localdate() + timedelta(days=3)
    x = Visita.objects.create(entidade=e, imovel_descricao="T2", data=amanha, hora_entrada=time(10, 0), responsavel=u,
                              estado=v("estados_visita", "Agendada"))  # fmt: skip
    api.force_authenticate(u)
    assert api.get(reverse("visita-quadro")).json()["registos"][0]["quadro_editavel"]
    r = api.patch(reverse("visita-detail", args=[x.pk]),
                  {"estado": v("estados_visita", "Realizada").pk, "versao": x.versao}, format="json")  # fmt: skip
    assert r.status_code == 400 and "estado" in r.json()


def test_transacoes_quadro_move_pela_acao_mudar_estado(api, criar_utilizador):
    api.force_authenticate(criar_utilizador(Perfil.ADMINISTRADOR))
    d = api.get(reverse("transacao-quadro")).json()
    # D-68: no quadro das transações, mover abre «Mudar estado» (datas e efeitos), nunca grava diretamente.
    assert d["acao"] == "mudar_estado" and d["registos"] == []
    # Módulos sem estado de etapas não têm quadro.
    assert api.get("/api/agencias/quadro/").status_code == 404


def test_entidades_quadro_agrupado_a_escolha(api, criar_utilizador):
    ana, rui = criar_utilizador(Perfil.CONSULTOR), criar_utilizador(Perfil.CONSULTOR)
    novo, ouro = v("situacoes_entidade", "Novo"), v("classificacoes_entidade", "Ouro")
    e = Entidade.objects.create(nome="Cliente Ensaio", responsavel=ana, situacao=novo, classificacao=ouro)
    Entidade.objects.create(nome="Outro Ensaio", responsavel=rui, situacao=novo)
    api.force_authenticate(ana)
    url = reverse("entidade-quadro")
    d = api.get(url).json()
    assert d["campo"] == "status" and [a["valor"] for a in d["agrupamentos"]] == ["status", "situacao",
                                                                                     "classificacao"]  # fmt: skip
    d = api.get(url, {"agrupar": "situacao"}).json()
    assert [c["nome"] for c in d["colunas"]] == ["Novo", "Seguimento", "Não contactar"]
    assert [(r["id"], r["quadro_coluna"]) for r in d["registos"]] == [(e.pk, novo.pk)]  # só as dela
    assert api.get(url, {"agrupar": "classificacao"}).json()["registos"][0]["quadro_coluna"] == ouro.pk
    assert api.get(url, {"agrupar": "nif"}).status_code == 400
    # Mover = gravar o campo com a versão (mesmas validações da edição).
    seg = v("situacoes_entidade", "Seguimento")
    r = api.patch(reverse("entidade-detail", args=[e.pk]), {"situacao": seg.pk, "versao": e.versao}, format="json")
    assert r.status_code == 200, r.content
    e.refresh_from_db()
    assert e.situacao == seg
    assert api.get(reverse("entidade-list"), {"situacao": seg.pk}).json()["count"] == 1


def test_angariacoes_quadro_pelo_status_manual(api, criar_utilizador):
    from apps.angariacoes.models import Angariacao
    from apps.imoveis.models import Imovel

    u = criar_utilizador(Perfil.ADMINISTRADOR)
    i = Imovel.objects.create(responsavel=u)
    a = Angariacao.objects.create(imovel=i, responsavel=u)
    api.force_authenticate(u)
    d = api.get(reverse("angariacao-quadro")).json()
    assert d["campo"] == "status" and d["colunas"][0]["nome"] == "Em preparação"
    assert d["registos"][0]["quadro_coluna"] is None  # sem status: coluna à parte
    st = v("status_angariacao", "Em divulgação")
    r = api.patch(reverse("angariacao-detail", args=[a.pk]), {"status": st.pk, "versao": a.versao}, format="json")
    assert r.status_code == 200, r.content
    assert r.json()["status_nome"] == "Em divulgação"
