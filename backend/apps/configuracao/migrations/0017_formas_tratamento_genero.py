"""D-79: a lista «Formas de tratamento» passa a ter categorias Masculino/Feminino, para os guiões dizerem «o senhor»
ou «a senhora». Os valores existentes sem categoria recebem-na pelo nome (Senhora…, Doutora… → feminino); os que
já tiverem categoria não mudam."""

from django.db import migrations

from apps.configuracao.listas_sistema import CAT_TRATAMENTO, DESCRICAO_TRATAMENTO


def genero(nome: str) -> str:
    n = nome.strip().lower()
    if n.startswith(("senhora", "sra", "dona", "d.")) or n.endswith("a") or n.endswith("a."):
        return "feminino"
    return "masculino"


def categorizar(apps, schema_editor):
    Lista = apps.get_model("configuracao", "Lista")
    ValorLista = apps.get_model("configuracao", "ValorLista")
    lista = Lista.objects.filter(chave="formas_tratamento").first()
    if not lista:
        return
    lista.categorias = CAT_TRATAMENTO
    lista.descricao = DESCRICAO_TRATAMENTO
    lista.save(update_fields=["categorias", "descricao"])
    for v in ValorLista.objects.filter(lista=lista, categoria=""):
        v.categoria = genero(v.nome)
        v.save(update_fields=["categoria"])


class Migration(migrations.Migration):
    dependencies = [("configuracao", "0016_paises_fiscais_todos")]
    operations = [migrations.RunPython(categorizar, migrations.RunPython.noop)]
