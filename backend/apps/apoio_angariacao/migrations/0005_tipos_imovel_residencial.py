"""Fase E: a lista «Tipos de imóvel» passa a ter categoria (residencial / outro), para a meta de exclusivos
residenciais. Em instalações existentes, Apartamento e Moradia ficam «residencial» e os restantes valores sem categoria
ficam «outro»; o Administrador pode mudar em Configurações → Listas de valores. Não apaga nem renomeia nada."""

from django.db import migrations

CATEGORIAS = [
    {"valor": "residencial", "nome": "Residencial (conta para a meta de exclusivos residenciais)"},
    {"valor": "outro", "nome": "Outro"},
]
RESIDENCIAIS = {"Apartamento", "Moradia"}


def categorias(apps, schema_editor):
    Lista = apps.get_model("configuracao", "Lista")
    ValorLista = apps.get_model("configuracao", "ValorLista")
    lista = Lista.objects.filter(chave="tipos_imovel").first()
    if lista is None:
        return  # instalação nova: a lista é criada já com as categorias
    if not lista.categorias:
        lista.categorias = CATEGORIAS
        lista.save(update_fields=["categorias"])
    for v in ValorLista.objects.filter(lista=lista, categoria=""):
        v.categoria = "residencial" if v.nome in RESIDENCIAIS else "outro"
        v.save(update_fields=["categoria"])


class Migration(migrations.Migration):
    dependencies = [
        ("apoio_angariacao", "0004_reativa_preco"),
        ("configuracao", "0012_categoria_tarefa_marketing_entidades"),
    ]

    operations = [migrations.RunPython(categorias, migrations.RunPython.noop)]
