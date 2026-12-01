"""F5-04: o guião de cópias chama este comando no fim, para registar o resultado e avisar se falhou.

python manage.py aviso_copia --concluida --texto "crm-2026-12-01: 12 MB"
python manage.py aviso_copia --falhou --texto "pg_dump falhou"
"""

from django.core.management.base import BaseCommand, CommandError

from apps.core.copias import registar_copia


class Command(BaseCommand):
    help = "Regista o resultado da cópia de segurança automática (e avisa os Administradores se falhou)."

    def add_arguments(self, parser):
        g = parser.add_mutually_exclusive_group(required=True)
        g.add_argument("--concluida", action="store_true")
        g.add_argument("--falhou", action="store_true")
        parser.add_argument("--texto", default="")

    def handle(self, *args, **o):
        if not (o["concluida"] or o["falhou"]):
            raise CommandError("Indique --concluida ou --falhou.")
        n = registar_copia(o["concluida"], o["texto"])
        self.stdout.write("Registado." + (f" Avisos enviados: {n}." if o["falhou"] else ""))
