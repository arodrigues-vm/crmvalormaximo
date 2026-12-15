"""Importa a CAOP a partir de um CSV com as colunas:

    dicofre;freguesia;concelho;distrito

(separador `;` ou `,`, UTF-8). Os códigos DI e DICO derivam do DICOFRE
(DI = 2 primeiros dígitos, DICO = 4 primeiros). Distritos 31/32 (Madeira) e
41–49 (Açores) são marcados como Região Autónoma. Sem ficheiro, usa a lista
oficial incluída no CRM (`apps/localizacao/dados/caop2025.csv`).

É idempotente: atualiza nomes e cria em falta; nunca apaga. Freguesias que
deixem de constar do ficheiro são marcadas como inativas (preservação histórica)
apenas com --marcar-inativas.
"""

from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.localizacao.caop import FICHEIRO_OFICIAL, ErroCaop, carregar, ler
from apps.localizacao.models import Concelho, Distrito, Freguesia


class Command(BaseCommand):
    help = "Importa distritos, concelhos e freguesias a partir de um CSV da CAOP."

    def add_arguments(self, parser):
        parser.add_argument("ficheiro", type=Path, nargs="?", default=FICHEIRO_OFICIAL)
        parser.add_argument("--marcar-inativas", action="store_true")

    @transaction.atomic
    def handle(self, ficheiro: Path, marcar_inativas: bool, **opts):
        if not ficheiro.exists():
            raise CommandError(f"Ficheiro não encontrado: {ficheiro}")
        try:
            linhas = ler(ficheiro.read_text(encoding="utf-8-sig"))
        except ErroCaop as e:
            raise CommandError(str(e)) from None
        contagem = carregar(linhas, Distrito, Concelho, Freguesia)
        vistos = {linha["dicofre"] for linha in linhas}
        inativadas = 0
        if marcar_inativas:
            inativadas = Freguesia.objects.exclude(codigo__in=vistos).update(ativa=False)
        self.stdout.write(
            self.style.SUCCESS(
                f"Importação concluída: {len(vistos)} freguesias no ficheiro; novos: "
                f"{contagem['distritos']} distritos, {contagem['concelhos']} concelhos, "
                f"{contagem['freguesias']} freguesias; atualizados: {contagem['atualizados']}; "
                f"inativadas: {inativadas}."
            )
        )
