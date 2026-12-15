"""Instala a lista oficial CAOP 2025 (DGT): 29 distritos/ilhas, 308 concelhos e 3259 freguesias.

Cria o que falta e atualiza nomes; nunca apaga nem desativa (os registos já ligados mantêm-se).
"""

from django.db import migrations


def instalar(apps, schema_editor):
    from apps.localizacao.caop import FICHEIRO_OFICIAL, carregar, ler

    m = {n: apps.get_model("localizacao", n) for n in ("Distrito", "Concelho", "Freguesia")}
    carregar(ler(FICHEIRO_OFICIAL.read_text(encoding="utf-8")), m["Distrito"], m["Concelho"], m["Freguesia"])


class Migration(migrations.Migration):
    dependencies = [("localizacao", "0001_initial")]

    operations = [migrations.RunPython(instalar, migrations.RunPython.noop)]
