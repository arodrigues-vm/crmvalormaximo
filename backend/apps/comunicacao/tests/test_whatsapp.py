"""WhatsApp por ligação direta (D-08, F4-08, D-58): abrir a conversa não regista envio."""

from urllib.parse import parse_qs, urlparse

import pytest
from django.urls import reverse

from apps.contas.models import Perfil
from apps.core.models import Interacao, RegistoAuditoria
from apps.entidades.models import Entidade, TelefoneEntidade

pytestmark = pytest.mark.django_db


@pytest.fixture
def u(criar_utilizador, equipa_norte):
    return criar_utilizador(Perfil.CONSULTOR, equipa_norte, nome="Ana Consultora")


@pytest.fixture
def admin(criar_utilizador):
    return criar_utilizador(Perfil.ADMINISTRADOR)


def test_mensagens_modelo_e_abrir(api, u, admin, criar_utilizador):
    e = Entidade.objects.create(nome="Bruno", apelido="Alves", responsavel=u)
    tel = TelefoneEntidade.objects.create(entidade=e, numero="912 345 678", numero_e164="+351912345678")
    api.force_authenticate(u)
    corpo = {"nome": "Primeiro contacto", "texto": "Olá {nome}, sou {consultor}."}
    assert api.post(reverse("modelo-mensagem-list"), corpo, format="json").status_code == 403
    api.force_authenticate(admin)
    m = api.post(reverse("modelo-mensagem-list"), corpo, format="json").json()
    api.force_authenticate(u)
    previa = api.get(reverse("whatsapp-modelos") + f"?entidade={e.pk}").json()
    assert previa == [{"id": m["id"], "nome": "Primeiro contacto", "texto": "Olá Bruno, sou Ana Consultora."}]
    r = api.post(reverse("whatsapp-abrir"), {"entidade": e.pk, "telefone": tel.pk, "modelo": m["id"]}, format="json")
    assert r.status_code == 200
    url = urlparse(r.json()["url"])
    assert url.netloc == "wa.me" and url.path == "/351912345678"
    assert parse_qs(url.query)["text"] == ["Olá Bruno, sou Ana Consultora."]
    # Abrir não é enviar: fica só a abertura na auditoria, nenhum contacto registado.
    assert RegistoAuditoria.objects.filter(acao="whatsapp.aberto").count() == 1
    assert Interacao.objects.count() == 0
    # Texto alterado à mão e sem texto.
    r = api.post(reverse("whatsapp-abrir"), {"entidade": e.pk, "telefone": tel.pk, "texto": "Bom dia"}, format="json")
    assert r.json()["url"].endswith("?text=Bom%20dia")
    r = api.post(reverse("whatsapp-abrir"), {"entidade": e.pk, "telefone": tel.pk}, format="json")
    assert r.json()["url"] == "https://wa.me/351912345678"


def test_whatsapp_respeita_acessos(api, u, criar_utilizador, equipa_sul):
    outro = criar_utilizador(Perfil.CONSULTOR, equipa_sul)
    alheia = Entidade.objects.create(nome="Alheia", responsavel=outro)
    t_alheio = TelefoneEntidade.objects.create(entidade=alheia, numero="9", numero_e164="+351911111111")
    minha = Entidade.objects.create(nome="Minha", responsavel=u)
    api.force_authenticate(u)
    url = reverse("whatsapp-abrir")
    assert api.post(url, {"entidade": alheia.pk, "telefone": t_alheio.pk}, format="json").status_code == 404
    assert api.post(url, {"entidade": minha.pk, "telefone": t_alheio.pk}, format="json").status_code == 400


def test_registar_contacto_whatsapp_na_entidade(api, u):
    """Só quando a pessoa confirma que enviou: fica um contacto no diário da entidade (que se corrige ou anula)."""
    from apps.configuracao.models import ValorLista

    e = Entidade.objects.create(nome="Bruno", responsavel=u)
    tipo = ValorLista.objects.get(lista__chave="tipos_interacao", nome="WhatsApp")
    api.force_authenticate(u)
    assert any(t["nome"] == "WhatsApp" for t in api.get(reverse("entidade-opcoes")).json()["tipos_interacao"])
    url = reverse("entidade-interacoes", args=[e.pk])
    r = api.post(url, {"tipo": tipo.pk, "momento": "2026-11-28T10:00:00Z", "resumo": "WhatsApp: Olá"}, format="json")
    assert r.status_code == 201, r.content
    assert [x["tipo_nome"] for x in api.get(url).json()] == ["WhatsApp"]
    i = Interacao.objects.get()
    r = api.post(reverse("entidade-anular-interacao", args=[e.pk, i.pk]))
    assert r.status_code == 200 and r.json()[0]["anulada"]
