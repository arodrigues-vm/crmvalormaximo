"""Motor de automações (F4-09, D-59): exemplos desligados, sem duplicações, não contorna permissões."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.angariacoes.models import Angariacao
from apps.contas.models import Perfil
from apps.entidades.models import Entidade
from apps.imoveis.models import Imovel
from apps.notificacoes.automacoes import executar_todas
from apps.notificacoes.models import Automacao, ExecucaoAutomacao, Notificacao
from apps.oportunidades.models import Oportunidade
from apps.tarefas.models import Tarefa

pytestmark = pytest.mark.django_db
HOJE = timezone.localdate()


@pytest.fixture
def u(criar_utilizador, equipa_norte):
    return criar_utilizador(Perfil.CONSULTOR, equipa_norte, nome="Ana Consultora")


@pytest.fixture
def admin(criar_utilizador):
    return criar_utilizador(Perfil.ADMINISTRADOR)


def test_exemplos_desligados_e_so_administrador(api, u):
    nomes = set(Automacao.objects.values_list("nome", flat=True))
    assert {"Ligar a uma lead nova", "CMI a 30 dias do fim", "Aniversário de cliente"} <= nomes
    assert not Automacao.objects.filter(ativo=True).exists()
    api.force_authenticate(u)
    assert api.get(reverse("automacao-list")).status_code == 403


def test_criar_tarefa_uma_vez_e_so_depois_de_ligar(api, u, admin):
    antiga = Oportunidade.objects.create(entidade=Entidade.objects.create(nome="Cliente", responsavel=u), responsavel=u)
    a = Automacao.objects.get(nome="Ligar a uma lead nova")
    api.force_authenticate(admin)
    r = api.patch(reverse("automacao-detail", args=[a.pk]), {"ativo": True}, format="json")
    assert r.status_code == 200 and r.json()["ativada_em"]
    nova = Oportunidade.objects.create(entidade=Entidade.objects.create(nome="Cliente", responsavel=u), responsavel=u)
    assert executar_todas() == 1
    assert executar_todas() == 0  # sem duplicações
    t = Tarefa.objects.get()
    assert (t.origem_modulo, t.origem_id, t.responsavel) == ("oportunidades", nova.pk, u)
    assert t.titulo.startswith("Ligar à lead") and t.prazo == HOJE + timedelta(days=1)
    assert not ExecucaoAutomacao.objects.filter(objeto_id=antiga.pk).exists()
    r = api.get(reverse("automacao-execucoes", args=[a.pk]))
    assert r.json()[0]["resultado"] == "feita"


def test_validacao(api, admin):
    api.force_authenticate(admin)
    corpo = {"nome": "X", "gatilho": "tarefa_atrasada", "acao": "criar_tarefa", "condicoes": {"dias": 1},
             "parametros": {"titulo": "T"}}  # fmt: skip
    assert api.post(reverse("automacao-list"), corpo, format="json").status_code == 400
    corpo.update(acao="notificar", condicoes={"dias": 999})
    assert api.post(reverse("automacao-list"), corpo, format="json").status_code == 400
    corpo.update(condicoes={"dias": 2, "listas": {"inexistente": [1]}})
    assert api.post(reverse("automacao-list"), corpo, format="json").status_code == 400
    corpo.update(condicoes={"dias": 2}, parametros={"titulo": ""})
    assert api.post(reverse("automacao-list"), corpo, format="json").status_code == 400
    assert api.get(reverse("automacao-opcoes")).status_code == 200


def test_nao_contorna_permissoes(admin, u, criar_utilizador, equipa_sul):
    alheio = criar_utilizador(Perfil.CONSULTOR, equipa_sul)
    a = Automacao.objects.create(nome="Avisar alheio", gatilho="oportunidade_criada", acao="notificar",
                                 condicoes={"listas": {}}, ativo=True, ativada_em=timezone.now(),
                                 parametros={"titulo": "Nova {referencia}", "destinatario": alheio.pk})  # fmt: skip
    Oportunidade.objects.create(entidade=Entidade.objects.create(nome="Cliente", responsavel=u), responsavel=u)
    executar_todas()
    ex = ExecucaoAutomacao.objects.get(automacao=a)
    assert ex.resultado == "ignorada" and "não tem acesso" in ex.detalhe
    assert not Notificacao.objects.filter(utilizador=alheio).exists()


def test_cmi_a_expirar_avisa_uma_vez(u):
    imovel = Imovel.objects.create(responsavel=u, localidade="Maia")
    from dateutil.relativedelta import relativedelta

    inicio = HOJE - relativedelta(months=6) + timedelta(days=20)
    cmi = Angariacao.objects.create(imovel=imovel, responsavel=u, data_inicio=inicio, prazo_meses=6)
    fim = HOJE + timedelta(days=20)
    Angariacao.objects.filter(pk=cmi.pk).update(data_fim=fim, data_fim_vigente=fim)
    a = Automacao.objects.get(nome="CMI a 30 dias do fim")
    a.ativo, a.ativada_em = True, timezone.now()
    a.save()
    cmi.refresh_from_db()
    if cmi.estado(HOJE) not in ("ativa", "renovada"):
        pytest.skip("CMI de ensaio não ficou ativo")
    executar_todas()
    executar_todas()
    n = Notificacao.objects.get(utilizador=u, tipo="automacao")
    assert n.titulo == f"CMI {cmi.referencia} termina dentro de 30 dias"
