import pytest
from django.core.management import call_command
from django.urls import reverse

from apps.contas.models import Perfil
from apps.localizacao.models import Concelho, Distrito, Freguesia

# Dados FICTÍCIOS apenas para testar o importador (códigos e nomes inventados, fora da CAOP oficial).
CSV = """dicofre;freguesia;concelho;distrito
990101;Freguesia Ensaio A;Concelho Ensaio;Distrito Ensaio
990102;Freguesia Ensaio B;Concelho Ensaio;Distrito Ensaio
499901;Freguesia Ilha;Concelho Ilha;Região Ensaio
"""


@pytest.fixture
def ficheiro(tmp_path):
    f = tmp_path / "caop.csv"
    f.write_text(CSV, encoding="utf-8")
    return f


@pytest.mark.django_db
def test_importar_caop_idempotente(ficheiro):
    antes = (Distrito.objects.count(), Concelho.objects.count(), Freguesia.objects.count())
    call_command("importar_caop", ficheiro)
    call_command("importar_caop", ficheiro)
    assert Distrito.objects.count() == antes[0] + 1  # o 49 (Açores) já existe na lista oficial
    assert Concelho.objects.count() == antes[1] + 2
    assert Freguesia.objects.count() == antes[2] + 3
    assert Distrito.objects.get(codigo="49").regiao_autonoma
    assert not Distrito.objects.get(codigo="99").regiao_autonoma


@pytest.mark.django_db
def test_marcar_inativas_preserva_registos(ficheiro, tmp_path):
    call_command("importar_caop", ficheiro)
    menor = tmp_path / "menor.csv"
    menor.write_text("\n".join(CSV.splitlines()[:2]) + "\n", encoding="utf-8")
    call_command("importar_caop", menor, "--marcar-inativas")
    ensaio = Freguesia.objects.filter(codigo__in=["990101", "990102", "499901"])
    assert ensaio.count() == 3
    assert list(ensaio.filter(ativa=True).values_list("codigo", flat=True)) == ["990101"]


@pytest.mark.django_db
def test_api_hierarquia_e_pesquisa(ficheiro, api, criar_utilizador):
    call_command("importar_caop", ficheiro)
    api.force_authenticate(criar_utilizador(Perfil.CONSULTOR))
    d = api.get(reverse("distritos")).json()
    ensaio = next(x for x in d if x["codigo"] == "99")
    c = api.get(reverse("concelhos"), {"distrito": ensaio["id"]}).json()
    assert [x["nome"] for x in c] == ["Concelho Ensaio"]
    f = api.get(reverse("freguesias"), {"concelho": c[0]["id"]}).json()
    assert len(f) == 2
    assert api.get(reverse("concelhos"), {"pesquisa": "ensaio"}).json()[0]["distrito"] == "Distrito Ensaio"
    pesquisa = api.get(reverse("freguesias"), {"pesquisa": "freguesia ilha"}).json()
    assert pesquisa[0]["distrito"] == "Região Ensaio"


@pytest.mark.django_db
def test_lista_oficial_caop2025_instalada(api, criar_utilizador):
    """A migração instala a CAOP 2025 da DGT: 29 distritos/ilhas, 308 concelhos e 3259 freguesias."""
    assert Distrito.objects.filter(codigo__lt="90").count() == 29
    assert Concelho.objects.filter(codigo__lt="9000").count() == 308
    assert Freguesia.objects.filter(codigo__lt="900000").count() == 3259
    assert Concelho.objects.get(codigo="1312").nome == "Porto"
    assert Distrito.objects.get(codigo="31").regiao_autonoma and not Distrito.objects.get(codigo="13").regiao_autonoma
    # A pesquisa de concelhos (critérios da Procura) encontra-os sem acentos.
    api.force_authenticate(criar_utilizador(Perfil.CONSULTOR))
    nomes = [c["nome"] for c in api.get(reverse("concelhos"), {"pesquisa": "agueda"}).json()]
    assert nomes == ["Águeda"]
