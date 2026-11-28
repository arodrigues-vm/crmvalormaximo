"""D-57: só o Administrador autoriza exceder os limites internos de emails (Comunicação → aprovar).

O módulo Comunicação ainda não era usado: só altera as linhas do Responsável que estão no valor por omissão anterior
(«equipa»), sem sobrepor outras alterações feitas pelo Administrador."""

from django.db import migrations


def aplicar(apps, schema_editor):
    PermissaoPerfil = apps.get_model("contas", "PermissaoPerfil")
    PermissaoPerfil.objects.filter(
        perfil="responsavel", modulo="comunicacao", operacao="aprovar", ambito="equipa"
    ).update(ambito="nenhum")


class Migration(migrations.Migration):
    dependencies = [("contas", "0005_utilizador_comissao_deducao_utilizador_comissao_modo_and_more")]

    operations = [migrations.RunPython(aplicar, migrations.RunPython.noop)]
