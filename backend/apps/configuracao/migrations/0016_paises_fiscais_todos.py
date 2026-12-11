"""D-78: a lista «Países fiscais» passa a ter todos os países (Portugal em primeiro, os restantes por ordem
alfabética) e uma descrição mais simples. Só acrescenta os países em falta; os nomes e o estado (ativo/inativo)
dos que já existem mantêm-se."""

from django.db import migrations

from apps.core.paises import PAISES, ordem_paises
from apps.configuracao.listas_sistema import CAT_PAIS, DESCRICAO_PAISES


def acrescentar(apps, schema_editor):
    Lista = apps.get_model("configuracao", "Lista")
    ValorLista = apps.get_model("configuracao", "ValorLista")
    lista = Lista.objects.filter(chave="paises_fiscais").first()
    if not lista:
        return  # é criada já completa quando faltar (semear_listas)
    lista.descricao = DESCRICAO_PAISES
    lista.categorias = CAT_PAIS
    lista.save(update_fields=["descricao", "categorias"])
    existentes = {v.categoria: v for v in ValorLista.objects.filter(lista=lista)}
    nomes = set(ValorLista.objects.filter(lista=lista).values_list("nome", flat=True))
    for ordem, codigo in enumerate(ordem_paises()):
        v = existentes.get(codigo)
        if v:
            if v.ordem != ordem:
                v.ordem = ordem
                v.save(update_fields=["ordem"])
            continue
        nome = PAISES[codigo] if PAISES[codigo] not in nomes else f"{PAISES[codigo]} ({codigo})"
        ValorLista.objects.create(lista=lista, nome=nome, categoria=codigo, ordem=ordem)


class Migration(migrations.Migration):
    dependencies = [("configuracao", "0015_tipos_agente_categorias")]
    operations = [migrations.RunPython(acrescentar, migrations.RunPython.noop)]
