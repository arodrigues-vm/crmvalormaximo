"""D-90: o parâmetro da repartição da comissão passa a falar de «componente» em vez de «lado».

Só muda o nome e a descrição quando ainda são os de origem (nunca o valor)."""

from django.db import migrations

CHAVE = "comissao_reparticao_angariacao"
ANTES = "Repartição da comissão: % do lado da angariação"
NOME = "Repartição da comissão: % da componente angariação"
DESCRICAO = (
    "Percentagem da comissão total que o CRM propõe para a componente angariação (o resto é da venda). "
    "Pode ser mudada em cada comissão."
)


def renomear(apps, schema_editor):
    Parametro = apps.get_model("configuracao", "Parametro")
    Parametro.objects.filter(chave=CHAVE, nome=ANTES).update(nome=NOME, descricao=DESCRICAO)


class Migration(migrations.Migration):
    dependencies = [("configuracao", "0017_formas_tratamento_genero")]
    operations = [migrations.RunPython(renomear, migrations.RunPython.noop)]
