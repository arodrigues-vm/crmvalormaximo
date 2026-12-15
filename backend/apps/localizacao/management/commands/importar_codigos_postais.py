"""Importa os códigos postais dos CTT: `python manage.py importar_codigos_postais todos_cp.zip` (D-82).

Alternativa ao envio do ficheiro em Configurações → Códigos postais.
"""

from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.core.auditoria import registar
from apps.localizacao.ctt import ErroCtt, importar, texto_do_ficheiro


class Command(BaseCommand):
    help = "Importa (substitui) os códigos postais a partir do ficheiro dos CTT (todos_cp.zip ou todos_cp.txt)."

    def add_arguments(self, parser):
        parser.add_argument("ficheiro", type=Path)

    def handle(self, ficheiro: Path, **opts):
        if not ficheiro.exists():
            raise CommandError(f"Ficheiro não encontrado: {ficheiro}")
        try:
            r = importar(texto_do_ficheiro(ficheiro.name, ficheiro.read_bytes()))
        except ErroCtt as e:
            raise CommandError(str(e)) from None
        registar("localizacao.codigos_postais_importados", modulo="configuracoes", dados={**r, "origem": "comando"})
        self.stdout.write(
            self.style.SUCCESS(f"Códigos postais importados: {r['codigos']} (ignorados: {r['ignorados']}).")
        )
