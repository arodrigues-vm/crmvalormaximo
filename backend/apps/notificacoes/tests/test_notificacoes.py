"""Notificações (F4-09, Cap. 24, D-59): sem repetições, preferências, canais, registo de entregas, âmbito."""

from datetime import timedelta
from unittest import mock

import pytest
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from apps.comunicacao.fornecedor import Simulador
from apps.comunicacao.models import Remetente
from apps.configuracao.models import PARAMETROS, Parametro
from apps.contas.models import Perfil
from apps.entidades.models import Entidade
from apps.notificacoes.models import ConfiguracaoNotificacao, Entrega, Notificacao, SubscricaoPush
from apps.notificacoes.servicos import ciclo, despachar, gerar
from apps.oportunidades.models import Oportunidade
from apps.tarefas.models import Tarefa
from apps.tarefas.servicos import valor_categoria

pytestmark = pytest.mark.django_db
HOJE = timezone.localdate()


def definir(chave, valor):
    nome, modulo, descricao, _ = PARAMETROS[chave]
    Parametro.objects.update_or_create(chave=chave, defaults={"nome": nome, "modulo": modulo, "descricao": descricao,
                                                              "valor": valor})  # fmt: skip


@pytest.fixture
def u(criar_utilizador, equipa_norte):
    return criar_utilizador(Perfil.CONSULTOR, equipa_norte, nome="Ana Consultora", email="ana@exemplo.pt")


@pytest.fixture
def outro(criar_utilizador, equipa_sul):
    return criar_utilizador(Perfil.CONSULTOR, equipa_sul)


@pytest.fixture
def admin(criar_utilizador):
    return criar_utilizador(Perfil.ADMINISTRADOR)


@pytest.fixture(autouse=True)
def _limpar():
    Simulador.enviados = []


def tarefa(u, prazo):
    return Tarefa.objects.create(titulo="Ligar ao Bruno", prazo=prazo, responsavel=u,
                                 categoria=valor_categoria("categorias_tarefa", "geral"),
                                 estado=valor_categoria("estados_tarefa", "aberta"))  # fmt: skip


def test_sem_repeticoes_e_so_do_proprio(u, outro):
    tarefa(u, HOJE - timedelta(days=2))
    gerar(u)
    gerar(u)
    gerar(outro)
    n = Notificacao.objects.get(utilizador=u)
    assert n.tipo == "tarefa_atrasada" and n.titulo == "Tarefa atrasada: Ligar ao Bruno"
    assert not Notificacao.objects.filter(utilizador=outro).exists()
    # Valores iniciais: tarefa atrasada vai pelo sino e por email (pendente até ao envio: preparar ≠ emitir).
    assert [(e.canal, e.estado) for e in n.entregas.all()] == [("email", "pendente")]


def test_preferencias_e_obrigatorias(api, u, admin):
    api.force_authenticate(u)
    url = reverse("notificacoes-preferencias")
    r = api.put(url, {"preferencias": {"tarefa_atrasada": {"email": False}}}, format="json")
    assert r.status_code == 200
    tipos = {t["tipo"]: t for t in r.json()["tipos"]}
    assert tipos["tarefa_atrasada"]["canais"] == {"sino": True, "email": False, "push": False}
    tarefa(u, HOJE - timedelta(days=1))
    gerar(u)
    assert not Entrega.objects.exists()
    # O Administrador torna o tipo obrigatório: a escolha da pessoa deixa de contar.
    api.force_authenticate(u)
    assert api.get(reverse("notificacoes-configuracao")).status_code == 403
    api.force_authenticate(admin)
    corpo = [{"tipo": "tarefa_hoje", "ativo": True, "sino": True, "email": True, "push": False, "obrigatorio": True}]
    assert api.put(reverse("notificacoes-configuracao"), corpo, format="json").status_code == 200
    api.force_authenticate(u)
    api.put(url, {"preferencias": {"tarefa_hoje": {"email": False, "sino": False}}}, format="json")
    tarefa(u, HOJE)
    gerar(u)
    n = Notificacao.objects.get(tipo="tarefa_hoje")
    assert n.no_sino and n.entregas.get().canal == "email"


def test_sino_ler(api, u):
    tarefa(u, HOJE)
    api.force_authenticate(u)
    r = api.get(reverse("notificacoes"))
    assert r.json()["por_ler"] == 1
    nid = r.json()["itens"][0]["id"]
    assert api.post(reverse("notificacao-lida", args=[nid])).json()["lida"]
    assert api.get(reverse("notificacoes")).json()["por_ler"] == 0


@override_settings(BREVO_WEBHOOK_TOKEN="segredo")
def test_email_emitido_entregue_e_limites(api, u):
    tarefa(u, HOJE - timedelta(days=1))
    gerar(u)
    despachar()
    e = Entrega.objects.get()
    assert e.estado == "sem_meio" and "remetente" in e.ultimo_erro  # sem remetente central: não inventa envio
    Remetente.objects.create(tipo="central", nome="Valor Máximo", email="geral@exemplo.pt", todos=True)
    Entrega.objects.update(estado="pendente")
    despachar()
    e.refresh_from_db()
    assert e.estado == "emitida" and e.id_mensagem.startswith("<sim-") and Simulador.enviados[0]["para"] == u.email
    url = reverse("brevo-avisos") + "?token=segredo"
    api.post(url, {"event": "delivered", "message-id": e.id_mensagem}, format="json")
    e.refresh_from_db()
    assert e.estado == "entregue" and e.entregue_em
    # Conta para o limite real do Brevo.
    api.force_authenticate(u)
    assert api.get(reverse("email-limites")).json()["meu"]["fornecedor"]["dia"]["usado"] == 1
    # Máximo por pessoa e por dia.
    definir("notificacoes_max_dia", 1)
    tarefa(u, HOJE - timedelta(days=3))
    gerar(u)
    despachar()
    assert Entrega.objects.filter(estado="limite").count() == 1


def test_push_aparelho(api, u):
    api.force_authenticate(u)
    assert api.get(reverse("push-chave")).json()["publica"]
    corpo = {"endpoint": "https://push.exemplo.pt/abc", "p256dh": "chave", "auth": "segredo", "aparelho": "Telemóvel"}
    assert api.post(reverse("push-subscrever"), corpo, format="json").status_code == 201
    ConfiguracaoNotificacao.objects.create(tipo="tarefa_hoje", sino=True, email=False, push=True)
    tarefa(u, HOJE)
    gerar(u)
    with mock.patch("pywebpush.webpush") as w:
        despachar()
    assert w.call_count == 1 and '"titulo": "Tarefa para hoje: Ligar ao Bruno"' in w.call_args.kwargs["data"]
    assert Entrega.objects.get(canal="push").estado == "emitida"
    sub = SubscricaoPush.objects.get()
    assert api.delete(reverse("push-remover", args=[sub.pk])).status_code == 204


def test_push_aparelho_que_ja_nao_existe(u):
    from pywebpush import WebPushException

    SubscricaoPush.objects.create(utilizador=u, endpoint="https://push.exemplo.pt/x", p256dh="a", auth="b")
    ConfiguracaoNotificacao.objects.create(tipo="tarefa_hoje", sino=True, email=False, push=True)
    tarefa(u, HOJE)
    gerar(u)
    resposta = mock.Mock(status_code=410)
    with mock.patch("pywebpush.webpush", side_effect=WebPushException("Gone", response=resposta)):
        for _ in range(3):
            despachar()
    assert not SubscricaoPush.objects.get().ativa
    e = Entrega.objects.get(canal="push")
    assert e.estado in ("falhou", "sem_meio") and e.tentativas >= 1


def test_lead_nova_e_aprovacoes(u, admin):
    o = Oportunidade.objects.create(
        entidade=Entidade.objects.create(nome="Cliente", responsavel=u), responsavel=u, criado_por=admin
    )
    Oportunidade.objects.create(
        entidade=Entidade.objects.create(nome="Cliente", responsavel=u), responsavel=u, criado_por=u
    )  # criada pela própria: não avisa
    gerar(u)
    assert list(Notificacao.objects.filter(utilizador=u).values_list("chave", flat=True)) == [f"lead-{o.pk}-{u.pk}"]
    from apps.comunicacao.models import Envio

    rem = Remetente.objects.create(tipo="central", nome="VM", email="g@exemplo.pt", todos=True)
    Envio.objects.create(tipo="individual", remetente=rem, assunto="Campanha", corpo="x", responsavel=u,
                         estado=Envio.Estado.AGUARDA, pedido_por=u, pedido_em=timezone.now())  # fmt: skip
    gerar(admin)
    gerar(u)
    assert Notificacao.objects.filter(utilizador=admin, tipo="aprovacao_pendente").count() == 1
    assert not Notificacao.objects.filter(utilizador=u, tipo="aprovacao_pendente").exists()


def test_ciclo_completo(u):
    tarefa(u, HOJE - timedelta(days=1))
    r = ciclo()
    assert r["ocupado"] is False and Notificacao.objects.filter(utilizador=u).exists()
