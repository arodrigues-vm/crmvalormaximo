"""D-77: os Tipos de agente ganham categoria (Rede ou Externo); «Consultor» deixa de se escolher."""

from django.db import migrations

CATEGORIAS = [
    {"valor": "rede", "nome": "Agente da Rede"},
    {"valor": "externa", "nome": "Agente externo"},
]
POR_NOME = {"Agente da rede": "rede", "Agente externo": "externa"}


def aplicar(apps, schema_editor):
    Lista = apps.get_model("configuracao", "Lista")
    ValorLista = apps.get_model("configuracao", "ValorLista")
    lista = Lista.objects.filter(chave="tipos_agente").first()
    if lista is None:
        return  # instalação nova: criada já com categorias
    lista.categorias = CATEGORIAS
    lista.descricao = "D-77: a categoria (Rede ou Externo) decide onde o agente se pode escolher como responsável."
    lista.save(update_fields=["categorias", "descricao"])
    for nome, cat in POR_NOME.items():
        ValorLista.objects.filter(lista=lista, nome=nome, categoria="").update(categoria=cat)
    # Os agentes que já têm «Consultor» mantêm-no; só deixa de se poder escolher.
    ValorLista.objects.filter(lista=lista, nome="Consultor", categoria="").update(ativo=False)


class Migration(migrations.Migration):
    dependencies = [("configuracao", "0014_campos_lista_filtros_calculados")]
    operations = [migrations.RunPython(aplicar, migrations.RunPython.noop)]
