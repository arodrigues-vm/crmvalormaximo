"""F5-02: o comando de ensaio de carga gera, mede e limpa só dados fictícios, e nunca corre em produção."""

import io

import pytest
from django.core.management import CommandError, call_command

from apps.entidades.models import Entidade
from apps.imoveis.models import Imovel

pytestmark = pytest.mark.django_db


def test_gera_mede_e_limpa():
    call_command("ensaio_carga", gerar=40, stdout=io.StringIO())
    assert Entidade.objects.filter(observacoes="[ensaio de carga]").count() == 40
    assert Imovel.objects.filter(observacoes="[ensaio de carga]").count() == 20
    assert all(e.referencia for e in Entidade.objects.all())
    saida = io.StringIO()
    call_command("ensaio_carga", medir=True, repeticoes=1, stdout=saida)
    assert "| Entidades: lista (1.ª página) |" in saida.getvalue() and "| 403 |" not in saida.getvalue()
    with pytest.raises(CommandError):
        call_command("ensaio_carga", limpar=True, stdout=io.StringIO())  # exige --sim
    call_command("ensaio_carga", limpar=True, sim=True, stdout=io.StringIO())
    assert Entidade.objects.count() == 0


def test_nunca_em_producao(settings):
    settings.CRM_AMBIENTE = "producao"
    with pytest.raises(CommandError):
        call_command("ensaio_carga", gerar=1, stdout=io.StringIO())
