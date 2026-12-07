"""Brevo, remetentes e limites (F4-07, Cap. 22, V03, D-08, D-57, AT-14). Só com o simulador: nada é enviado."""

import io
import json
from unittest import mock

import pytest
from django.test import override_settings
from django.urls import reverse

from apps.comunicacao.fornecedor import Simulador
from apps.comunicacao.models import Destinatario, Envio, EventoFornecedor, Remetente, Tentativa
from apps.configuracao.models import PARAMETROS, Parametro
from apps.contas.models import Perfil, PermissaoPerfil
from apps.entidades.models import Entidade
from apps.marketing_entidades.models import PlanoEntidades
from apps.marketing_entidades.servicos import inscrever

pytestmark = pytest.mark.django_db
C = Entidade.Consentimento
D = Destinatario.Estado


def definir(chave, valor):
    nome, modulo, descricao, _ = PARAMETROS[chave]
    Parametro.objects.update_or_create(
        chave=chave, defaults={"nome": nome, "modulo": modulo, "descricao": descricao, "valor": valor}
    )


@pytest.fixture(autouse=True)
def _simulador():
    Simulador.enviados = []


@pytest.fixture
def u(criar_utilizador, equipa_norte):
    return criar_utilizador(Perfil.CONSULTOR, equipa_norte, nome="Ana Consultora")


@pytest.fixture
def outro(criar_utilizador, equipa_norte):
    return criar_utilizador(Perfil.CONSULTOR, equipa_norte)


@pytest.fixture
def responsavel(criar_utilizador, equipa_norte):
    return criar_utilizador(Perfil.RESPONSAVEL, equipa_norte)


@pytest.fixture
def admin(criar_utilizador):
    return criar_utilizador(Perfil.ADMINISTRADOR)


@pytest.fixture
def central(admin, api):
    api.force_authenticate(admin)
    r = api.post(reverse("remetente-list"), {"tipo": "central", "nome": "Valor Máximo", "email": "geral@exemplo.pt",
                                              "todos": True}, format="json")  # fmt: skip
    assert r.status_code == 201, r.content
    return Remetente.objects.get(pk=r.json()["id"])


@pytest.fixture
def individual(admin, api, u):
    api.force_authenticate(admin)
    corpo = {"tipo": "individual", "nome": "Ana — Valor Máximo", "email": "Ana@Exemplo.pt", "utilizador": u.pk}
    r = api.post(reverse("remetente-list"), corpo, format="json")
    assert r.status_code == 201, r.content
    return Remetente.objects.get(pk=r.json()["id"])


def preparar(api, quem, **corpo):
    api.force_authenticate(quem)
    r = api.post(reverse("envio-email-list"), {"assunto": "Novidades", "corpo": "Olá {nome},\nTemos novidades.",
                                                **corpo}, format="json")  # fmt: skip
    assert r.status_code == 201, r.content
    return r.json()


def enviar(api, envio, n, **extra):
    return api.post(reverse("envio-email-enviar", args=[envio["id"]]), {"confirmar_n": n, **extra}, format="json")


def test_remetentes_so_o_administrador(api, u, outro, central, individual):
    api.force_authenticate(u)
    r = api.post(reverse("remetente-list"), {"tipo": "central", "nome": "X", "email": "x@exemplo.pt"}, format="json")
    assert r.status_code == 403
    assert individual.email == "ana@exemplo.pt"
    # Cada um vê só os remetentes que pode usar.
    assert {x["email"] for x in api.get(reverse("remetente-list")).json()} == {"geral@exemplo.pt", "ana@exemplo.pt"}
    api.force_authenticate(outro)
    assert [x["email"] for x in api.get(reverse("remetente-list")).json()] == ["geral@exemplo.pt"]
    assert api.patch(reverse("remetente-detail", args=[central.pk]), {"ativo": False}, format="json").status_code == 403


def test_individual_preparado_nao_e_enviado(api, u, individual):
    e = Entidade.objects.create(nome="Bruno", apelido="Teste", email="bruno@exemplo.pt", responsavel=u)
    env = preparar(api, u, tipo="individual", entidade=e.pk, remetente=individual.pk)
    assert env["referencia"].startswith("EML-") and env["estado"] == "preparado"
    assert env["resumo"]["por_enviar"] == 1 and Simulador.enviados == []
    # Preparado conta zero nos limites.
    assert api.get(reverse("email-limites")).json()["meu"]["utilizador"]["dia"]["usado"] == 0
    # Edição enquanto preparado (D-42), com versão.
    r = api.patch(reverse("envio-email-detail", args=[env["id"]]), {"assunto": "Visita", "versao": env["versao"]},
                  format="json")  # fmt: skip
    assert r.status_code == 200, r.content
    r = enviar(api, env, 1)
    assert r.status_code == 200, r.content
    assert r.json()["estado"] == "submetido" and r.json()["modo"] == "simulacao"
    d = Destinatario.objects.get(envio_id=env["id"])
    assert d.estado == D.ACEITE and d.id_mensagem.startswith("<sim-") and d.contabilizado
    assert [{k: x[k] for k in ("de", "para", "assunto")} for x in Simulador.enviados] == [
        {"de": "ana@exemplo.pt", "para": "bruno@exemplo.pt", "assunto": "Visita"}
    ]
    assert Simulador.enviados[0]["anexos"] == []
    assert Tentativa.objects.filter(destinatario=d, sucesso=True).count() == 1
    # Repetir o envio não volta a enviar (proteção contra envios repetidos).
    r = enviar(api, env, 1)
    assert r.status_code == 409 and r.json()["codigo"] == "estado"
    assert len(Simulador.enviados) == 1
    assert api.get(reverse("email-limites")).json()["meu"]["utilizador"]["dia"]["usado"] == 1
    # Depois de submetido já não se altera.
    r = api.patch(reverse("envio-email-detail", args=[env["id"]]), {"assunto": "Outro", "versao": 99}, format="json")
    assert r.status_code in (400, 409)


def test_remetente_nao_autorizado(api, u, outro, individual):
    e = Entidade.objects.create(nome="Bruno", email="bruno@exemplo.pt", responsavel=outro)
    api.force_authenticate(outro)
    r = api.post(reverse("envio-email-list"), {"tipo": "individual", "entidade": e.pk, "remetente": individual.pk,
                                                "assunto": "a", "corpo": "b"}, format="json")  # fmt: skip
    assert r.status_code == 400 and "remetente" in r.json()


def test_campanha_rgpd_e_confirmacao(api, u, admin, central):
    plano = PlanoEntidades.objects.create(nome="Novidades", fundamento="consentimento")
    ok = Entidade.objects.create(nome="Com", email="com@exemplo.pt", responsavel=u, consentimento_marketing=C.CONCEDIDO)
    sem_email = Entidade.objects.create(nome="SemEmail", responsavel=u, consentimento_marketing=C.CONCEDIDO)
    repetido = Entidade.objects.create(nome="Zé Repetido", email="com@exemplo.pt", responsavel=u,
                                       consentimento_marketing=C.CONCEDIDO)  # fmt: skip
    opoe = Entidade.objects.create(nome="Opõe", email="opoe@exemplo.pt", responsavel=u,
                                   consentimento_marketing=C.CONCEDIDO)  # fmt: skip
    for e in (ok, sem_email, repetido, opoe):
        assert inscrever(e, plano, "manual", admin)
    env = preparar(api, u, tipo="campanha", plano=plano.pk, remetente=central.pk)
    assert env["fundamento"] == "consentimento"
    res = env["resumo"]
    assert res["por_enviar"] == 2 and res["excluidos"] == 2
    motivos = {m["motivo"] for m in res["motivos_exclusao"]}
    assert motivos == {"Sem email.", "Email repetido (já recebe por outra entidade)."}
    # A entidade opõe-se entretanto: no envio é excluída e o número a confirmar muda.
    Entidade.objects.filter(pk=opoe.pk).update(oposicao_marketing=True)
    r = enviar(api, env, 2)
    assert r.status_code == 409 and r.json()["codigo"] == "confirmar" and r.json()["n"] == 1
    assert Simulador.enviados == []
    r = enviar(api, env, 1)
    assert r.status_code == 200, r.content
    assert [x["para"] for x in Simulador.enviados] == ["com@exemplo.pt"]
    excl = Destinatario.objects.get(envio_id=env["id"], entidade=opoe)
    assert excl.estado == D.EXCLUIDO and "opôs" in excl.motivo_exclusao


def test_limite_interno_pede_autorizacao(api, u, outro, responsavel, admin, central):
    definir("email_limite_utilizador_dia", 1)
    plano = PlanoEntidades.objects.create(nome="Novidades", fundamento="interesse_legitimo")
    for i in range(2):
        e = Entidade.objects.create(nome=f"E{i}", email=f"e{i}@exemplo.pt", responsavel=u)
        inscrever(e, plano, "manual", admin)
    env = preparar(api, u, tipo="campanha", plano=plano.pk, remetente=central.pk)
    r = enviar(api, env, 2)
    assert r.status_code == 409 and r.json()["codigo"] == "limite_interno" and r.json()["pode_exceder"] is False
    assert r.json()["excessos"][0]["limite"] == "Limite diário do utilizador"
    # O consultor não pode exceder por conta própria.
    assert enviar(api, env, 2, exceder=True, motivo="urgente").status_code == 409
    url = reverse("envio-email-pedir-autorizacao", args=[env["id"]])
    assert api.post(url, {"motivo": "Campanha de lançamento"}, format="json").json()["estado"] == "aguarda_autorizacao"
    # Por omissão, o Responsável não autoriza (D-57: só o Administrador).
    p = PermissaoPerfil.objects.get(perfil="responsavel", modulo="comunicacao", operacao="aprovar")
    assert p.ambito == "nenhum"
    api.force_authenticate(responsavel)
    assert api.post(reverse("envio-email-autorizar", args=[env["id"]])).status_code in (403, 404)
    api.force_authenticate(admin)
    alertas = api.get(reverse("painel-widget", args=["alertas"])).json()["itens"]
    assert {"nome": "Envios de email à espera de autorização", "n": 1,
            "caminho": "/comunicacao?estado=aguarda_autorizacao"} in alertas  # fmt: skip
    r = api.post(reverse("envio-email-autorizar", args=[env["id"]]))
    assert r.status_code == 200 and r.json()["estado"] == "autorizado" and r.json()["autorizado_n"] == 2
    api.force_authenticate(u)
    assert enviar(api, env, 2).status_code == 200
    assert len(Simulador.enviados) == 2


def test_limite_do_fornecedor_nunca_e_ultrapassado(api, u, admin, central):
    definir("email_limite_fornecedor_dia", 1)
    e1 = Entidade.objects.create(nome="Um", email="um@exemplo.pt", responsavel=admin)
    e2 = Entidade.objects.create(nome="Dois", email="dois@exemplo.pt", responsavel=admin)
    a = preparar(api, admin, tipo="individual", entidade=e1.pk, remetente=central.pk)
    assert enviar(api, a, 1).status_code == 200
    b = preparar(api, admin, tipo="individual", entidade=e2.pk, remetente=central.pk)
    r = enviar(api, b, 1, exceder=True, motivo="O Administrador autoriza")
    assert r.status_code == 409 and r.json()["codigo"] == "limite_fornecedor"
    assert len(Simulador.enviados) == 1
    # O Administrador pode exceder um limite interno (com motivo), nunca o do fornecedor.
    definir("email_limite_fornecedor_dia", "")
    definir("email_limite_empresa_dia", 1)
    r = enviar(api, b, 1, exceder=True)
    assert r.status_code == 400 and "motivo" in r.json()
    r = enviar(api, b, 1, exceder=True, motivo="Resposta urgente a cliente")
    assert r.status_code == 200 and r.json()["autorizado_por_nome"] == admin.nome


def test_falha_registada_e_nao_conta(api, u, central):
    e = Entidade.objects.create(nome="Erro", email="erro@dominio.invalid", responsavel=u)
    env = preparar(api, u, tipo="individual", entidade=e.pk, remetente=central.pk)
    assert enviar(api, env, 1).status_code == 200
    d = Destinatario.objects.get(envio_id=env["id"])
    assert d.estado == D.FALHOU and not d.contabilizado and d.ultimo_erro
    assert Tentativa.objects.get(destinatario=d).sucesso is False
    assert api.get(reverse("email-limites")).json()["meu"]["utilizador"]["dia"]["usado"] == 0
    # Erro definitivo: não se repete.
    r = api.post(reverse("envio-email-repetir", args=[env["id"]]))
    assert r.status_code == 409 and r.json()["codigo"] == "sem_destinatarios"


def test_cancelar_e_permissoes(api, u, outro, central):
    e = Entidade.objects.create(nome="Bruno", email="bruno@exemplo.pt", responsavel=u)
    env = preparar(api, u, tipo="individual", entidade=e.pk, remetente=central.pk)
    api.force_authenticate(outro)
    assert api.get(reverse("envio-email-detail", args=[env["id"]])).status_code == 404
    assert enviar(api, env, 1).status_code == 404
    api.force_authenticate(u)
    url = reverse("envio-email-cancelar", args=[env["id"]])
    assert api.post(url, {"motivo": ""}, format="json").status_code == 400
    assert api.post(url, {"motivo": "Enganei-me"}, format="json").json()["estado"] == "cancelado"
    assert enviar(api, env, 1).status_code == 409
    assert api.delete(reverse("envio-email-detail", args=[env["id"]])).status_code == 405


@override_settings(BREVO_WEBHOOK_TOKEN="segredo-de-teste")
def test_avisos_do_brevo(api, u, central):
    e = Entidade.objects.create(nome="Bruno", email="bruno@exemplo.pt", responsavel=u)
    env = preparar(api, u, tipo="individual", entidade=e.pk, remetente=central.pk)
    enviar(api, env, 1)
    d = Destinatario.objects.get(envio_id=env["id"])
    api.force_authenticate(None)
    url = reverse("brevo-avisos")
    assert api.post(url + "?token=errado", {"event": "delivered"}, format="json").status_code == 403
    aberto = {"event": "opened", "message-id": d.id_mensagem}
    assert api.post(url + "?token=segredo-de-teste", aberto, format="json").status_code == 200
    d.refresh_from_db()
    assert d.estado == D.ACEITE and d.aberto_em  # abrir não é entregar
    api.post(url + "?token=segredo-de-teste", {"event": "delivered", "message-id": d.id_mensagem}, format="json")
    d.refresh_from_db()
    assert d.estado == D.ENTREGUE and EventoFornecedor.objects.count() == 2


def test_avisos_desligados_sem_codigo(api):
    assert api.post(reverse("brevo-avisos"), {"event": "delivered"}, format="json").status_code == 404


class _Resposta(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@override_settings(BREVO_API_KEY="chave-ficticia", BREVO_MODO="real")
def test_modo_real_exige_remetente_confirmado(api, u, admin, central):
    """Sem rede: o pedido ao Brevo é simulado. Confirma o cabeçalho da chave e o conteúdo enviado."""
    e = Entidade.objects.create(nome="Bruno", email="bruno@exemplo.pt", responsavel=u)
    env = preparar(api, u, tipo="individual", entidade=e.pk, remetente=central.pk)
    pedidos = []

    def falso(req, timeout=None):
        pedidos.append(req)
        if req.full_url.endswith("/senders"):
            return _Resposta(json.dumps({"senders": [{"email": "geral@exemplo.pt", "active": True}]}).encode())
        if req.full_url.endswith("/account"):
            return _Resposta(json.dumps({"plan": [{"creditsType": "sendLimit", "credits": 100}]}).encode())
        return _Resposta(json.dumps({"messageId": "<real-1@brevo>"}).encode())

    with mock.patch("urllib.request.urlopen", falso):
        r = enviar(api, env, 1)
        assert r.status_code == 400 and "confirmado" in str(r.json()["remetente"])
        api.force_authenticate(admin)
        r = api.post(reverse("remetente-verificar"))
        assert r.status_code == 200 and r.json()[0]["verificacao"] == "verificado"
        api.force_authenticate(u)
        r = enviar(api, env, 1)
        assert r.status_code == 200, r.content
    envio_pedido = [p for p in pedidos if p.full_url.endswith("/smtp/email")][0]
    assert envio_pedido.get_header("Api-key") == "chave-ficticia"
    corpo = json.loads(envio_pedido.data)
    assert corpo["to"] == [{"email": "bruno@exemplo.pt", "name": "Bruno"}] and "Olá Bruno," in corpo["textContent"]
    assert Destinatario.objects.get(envio_id=env["id"]).id_mensagem == "<real-1@brevo>"
    assert Envio.objects.get(pk=env["id"]).modo == "brevo"


def test_alerta_de_consumo(api, u, central):
    definir("email_limite_utilizador_dia", 1)
    e = Entidade.objects.create(nome="Bruno", email="bruno@exemplo.pt", responsavel=u)
    env = preparar(api, u, tipo="individual", entidade=e.pk, remetente=central.pk)
    enviar(api, env, 1)
    alertas = api.get(reverse("painel-widget", args=["alertas"])).json()["itens"]
    assert {"nome": "Os seus emails hoje (limite 1)", "n": 1, "caminho": "/comunicacao"} in alertas


def test_limites_por_utilizador(api, u, admin):
    api.force_authenticate(u)
    assert api.put(reverse("email-limite-utilizador", args=[u.pk]), {"dia": 5}, format="json").status_code == 403
    api.force_authenticate(admin)
    r = api.put(reverse("email-limite-utilizador", args=[u.pk]), {"dia": 5, "mes": None}, format="json")
    assert r.status_code == 200
    api.force_authenticate(u)
    meu = api.get(reverse("email-limites")).json()["meu"]["utilizador"]
    assert meu["dia"]["limite"] == 5 and meu["mes"]["limite"] == 1000 and meu["excecao"]
    api.force_authenticate(admin)
    r = api.patch(reverse("parametro", args=["email_limite_fornecedor_mes"]), {"valor": ""}, format="json")
    assert r.status_code == 200 and r.json()["valor"] == ""
    r = api.patch(reverse("parametro", args=["email_limite_empresa_dia"]), {"valor": -1}, format="json")
    assert r.status_code == 400
