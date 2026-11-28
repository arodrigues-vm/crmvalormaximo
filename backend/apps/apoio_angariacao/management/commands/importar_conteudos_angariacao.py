from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.apoio_angariacao.importacao import PASTA, importar


class Command(BaseCommand):
    help = "Importa os textos do Apoio à Angariação (só cria os que faltam; --repor volta a pôr os originais)."

    def add_arguments(self, parser):
        parser.add_argument("pasta", nargs="?", default=str(PASTA))
        parser.add_argument("--repor", action="store_true", help="Substitui os textos editados pelos originais.")
        parser.add_argument("--sim", action="store_true", help="Confirma o --repor sem perguntar.")

    def handle(self, *args, pasta, repor, sim, **kwargs):
        if not Path(pasta).is_dir():
            raise CommandError(f"Pasta inexistente: {pasta}")
        if repor and not sim:
            r = input("Isto substitui os textos editados no CRM pelos originais. Escreva SIM para continuar: ")
            if r.strip() != "SIM":
                raise CommandError("Cancelado.")
        self.stdout.write(str(importar(pasta, repor=repor)))
