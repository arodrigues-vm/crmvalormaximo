"""F5-04: registo das cópias automáticas, aviso aos Administradores e alerta no Dashboard."""

import io
from datetime import timedelta

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.contas.models import Perfil
from apps.core.copias import dias_sem_copia
from apps.core.models import RegistoAuditoria
from apps.notificacoes.models import Notificacao

pytestmark = pytest.mark.django_db


def test_falha_avisa_os_administradores_e_fica_na_auditoria(criar_utilizador, equipa_norte):
    admin = criar_utilizador(Perfil.ADMINISTRADOR)
    criar_utilizador(Perfil.CONSULTOR, equipa_norte)
    call_command("aviso_copia", falhou=True, texto="pg_dump falhou", stdout=io.StringIO())
    n = Notificacao.objects.get()
    assert n.utilizador == admin and n.tipo == "copia_seguranca" and "pg_dump" in n.texto
    assert RegistoAuditoria.objects.filter(acao="copia.falhou").exists()


def test_alerta_no_dashboard_so_depois_da_primeira_copia(api, criar_utilizador):
    admin = criar_utilizador(Perfil.ADMINISTRADOR)
    api.force_authenticate(admin)
    url = "/api/painel/widgets/alertas/"
    assert dias_sem_copia() is None
    assert not any("cópia" in i["nome"] for i in api.get(url).json()["itens"])
    call_command("aviso_copia", concluida=True, texto="ok", stdout=io.StringIO())
    assert dias_sem_copia() == 0
    RegistoAuditoria.objects.filter(acao="copia.concluida").update(momento=timezone.now() - timedelta(days=3))
    assert any(i["nome"] == "Sem cópia de segurança há 3 dias" for i in api.get(url).json()["itens"])
