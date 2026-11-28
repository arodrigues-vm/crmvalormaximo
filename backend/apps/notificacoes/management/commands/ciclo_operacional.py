"""Serviço operacional (F4-09): gera as notificações com data, corre as automações e envia emails/push.

Uso: python manage.py ciclo_operacional            (uma volta)
     python manage.py ciclo_operacional --repetir 300   (de 5 em 5 minutos, para o serviço «operacional»)
"""

import time

from django.core.management.base import BaseCommand
from django.db import close_old_connections


class Command(BaseCommand):
    help = "Notificações, automações e envios (uma volta, ou de N em N segundos com --repetir)."

    def add_arguments(self, parser):
        parser.add_argument("--repetir", type=int, default=0, help="Segundos entre voltas (0 = uma só).")

    def handle(self, *args, repetir=0, **kwargs):
        from apps.notificacoes.servicos import ciclo

        while True:
            close_old_connections()
            try:
                r = ciclo()
                self.stdout.write(f"Ciclo feito: {r}")
            except Exception as e:  # noqa: BLE001 — o serviço continua na volta seguinte
                self.stderr.write(f"Erro no ciclo: {e}")
            if not repetir:
                break
            time.sleep(max(repetir, 30))
