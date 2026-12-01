"""F5-02 (Cap. 29): ensaio de carga com dados FICTÍCIOS e medição do desempenho.

    python manage.py ensaio_carga --gerar 20000      # cria entidades, imóveis, oportunidades, procuras, tarefas
    python manage.py ensaio_carga --medir            # mede os pedidos mais usados (tempo, consultas, memória)
    python manage.py ensaio_carga --limpar --sim     # apaga só os dados do ensaio

Nunca corre em produção (CRM_AMBIENTE=producao). Os dados do ensaio ficam marcados com «[ensaio de carga]».
"""

import random
import resource
import statistics
import time
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

MARCA = "[ensaio de carga]"
EMAIL_ENSAIO = "ensaio.carga@exemplo.invalid"
NOMES = ["Ana", "Bruno", "Carla", "Duarte", "Eva", "Filipe", "Gabriela", "Hugo", "Inês", "João", "Lara", "Miguel"]
APELIDOS = ["Ficticio", "Ensaio", "Exemplo", "Teste", "Modelo", "Simulado"]
LOCAIS = ["Vila Ensaio", "Aldeia Modelo", "Cidade Exemplo", "Lugar Teste"]


class Command(BaseCommand):
    help = "Ensaio de carga com dados fictícios e medição do desempenho (nunca em produção)."

    def add_arguments(self, parser):
        parser.add_argument("--gerar", type=int, default=0, help="N.º de entidades fictícias a criar.")
        parser.add_argument("--medir", action="store_true")
        parser.add_argument("--limpar", action="store_true")
        parser.add_argument("--sim", action="store_true", help="Confirma a limpeza.")
        parser.add_argument("--repeticoes", type=int, default=5)
        parser.add_argument("--saida", help="Grava o relatório (Markdown) neste ficheiro.")

    def handle(self, *args, **o):
        if settings.CRM_AMBIENTE == "producao":
            raise CommandError("O ensaio de carga nunca corre em produção.")
        admin = self._utilizador()
        if o["limpar"]:
            if not o["sim"]:
                raise CommandError("Confirme com --sim.")
            self._limpar()
        if o["gerar"]:
            self._gerar(admin, o["gerar"])
        if o["medir"]:
            texto = self._medir(admin, o["repeticoes"])
            self.stdout.write(texto)
            if o["saida"]:
                with open(o["saida"], "w", encoding="utf-8") as f:
                    f.write(texto)

    def _utilizador(self):
        """Utilizador próprio do ensaio (Responsável, sem palavra-passe utilizável: não serve para entrar). É dono dos
        dados do ensaio, por isso vê-os todos; não é Administrador (a verificação em dois passos fica intacta)."""
        from apps.contas.models import Perfil, Utilizador

        u = Utilizador.objects.filter(email=EMAIL_ENSAIO).first()
        if u is None:
            u = Utilizador.objects.create_user(email=EMAIL_ENSAIO, password=None, nome="Ensaio de carga",
                                               perfil=Perfil.RESPONSAVEL)  # fmt: skip
        return u

    def _limpar(self):
        from apps.entidades.models import Entidade
        from apps.imoveis.models import Imovel, Proprietario
        from apps.oportunidades.models import Oportunidade
        from apps.procuras.models import Procura
        from apps.tarefas.models import Tarefa

        with transaction.atomic():
            Tarefa.objects.filter(descricao=MARCA).delete()
            Oportunidade.objects.filter(observacoes=MARCA).delete()
            Procura.objects.filter(observacoes=MARCA).delete()
            Proprietario.objects.filter(imovel__observacoes=MARCA).delete()
            Imovel.objects.filter(observacoes=MARCA).delete()
            Entidade.objects.filter(observacoes=MARCA).delete()
        self.stdout.write("Dados do ensaio apagados.")

    def _gerar(self, u, n):
        from apps.configuracao.models import ValorLista
        from apps.entidades.models import Entidade, TelefoneEntidade
        from apps.imoveis.models import Imovel, Proprietario
        from apps.oportunidades.models import Oportunidade
        from apps.procuras.models import Procura
        from apps.tarefas.models import Tarefa

        rnd = random.Random(2026)
        lista = lambda chave: list(ValorLista.objects.filter(lista__chave=chave, ativo=True))  # noqa: E731
        tipologias, operacoes = lista("tipologias"), lista("operacoes")
        estados_op, estados_tarefa = lista("estados_oportunidade"), lista("estados_tarefa")
        inicio = time.monotonic()
        lote = 2000
        for base in range(0, n, lote):
            with transaction.atomic():
                pessoas = [(rnd.choice(NOMES), f"{rnd.choice(APELIDOS)} {i}", i)
                           for i in range(base, min(base + lote, n))]  # fmt: skip
                ents = Entidade.objects.bulk_create([
                    Entidade(nome=nome, apelido=apelido, nome_completo=f"{nome} {apelido}",
                             email=f"ensaio{i}@exemplo.pt", localidade=rnd.choice(LOCAIS), observacoes=MARCA,
                             responsavel=u, criado_por=u, atualizado_por=u)
                    for nome, apelido, i in pessoas
                ])  # fmt: skip
                for e in ents:
                    e.referencia = f"{Entidade.PREFIXO_REFERENCIA}-{e.pk:06d}"
                Entidade.objects.bulk_update(ents, ["referencia"])
                TelefoneEntidade.objects.bulk_create([
                    TelefoneEntidade(entidade=e, regiao="PT", numero=f"91{e.pk:07d}"[-9:],
                                     numero_e164=f"+3519{e.pk:08d}"[-13:], tipo="movel", principal=True)
                    for e in ents
                ])  # fmt: skip
                ims = Imovel.objects.bulk_create([
                    Imovel(tipologia=rnd.choice(tipologias) if tipologias else None, operacao=rnd.choice(operacoes),
                           preco=Decimal(rnd.randrange(80, 900)) * 1000, localidade=rnd.choice(LOCAIS),
                           observacoes=MARCA, responsavel=u, criado_por=u, atualizado_por=u)
                    for _ in ents[::2]
                ])  # fmt: skip
                for i in ims:
                    i.referencia = f"{Imovel.PREFIXO_REFERENCIA}-{i.pk:06d}"
                Imovel.objects.bulk_update(ims, ["referencia"])
                Proprietario.objects.bulk_create(
                    [Proprietario(imovel=i, entidade=e) for i, e in zip(ims, ents[::2], strict=False)]
                )
                ops = Oportunidade.objects.bulk_create([
                    Oportunidade(entidade=e, imovel=i, responsavel=u, observacoes=MARCA, criado_por=u,
                                 atualizado_por=u, estado=rnd.choice(estados_op) if estados_op else None)
                    for e, i in zip(ents[::4], ims[::2], strict=False)
                ])  # fmt: skip
                for x in ops:
                    x.referencia = f"{Oportunidade.PREFIXO_REFERENCIA}-{x.pk:06d}"
                Oportunidade.objects.bulk_update(ops, ["referencia"])
                prs = Procura.objects.bulk_create([
                    Procura(entidade=e, responsavel=u, orcamento_max=Decimal(rnd.randrange(100, 800)) * 1000,
                            observacoes=MARCA, criado_por=u, atualizado_por=u)
                    for e in ents[1::4]
                ])  # fmt: skip
                for x in prs:
                    x.referencia = f"{Procura.PREFIXO_REFERENCIA}-{x.pk:06d}"
                Procura.objects.bulk_update(prs, ["referencia"])
                tfs = Tarefa.objects.bulk_create([
                    Tarefa(titulo=f"Ligar a {e.nome}", descricao=MARCA, responsavel=u, criado_por=u, atualizado_por=u,
                           prazo=timezone.localdate() + timedelta(days=rnd.randrange(-30, 30)),
                           estado=rnd.choice(estados_tarefa) if estados_tarefa else None)
                    for e in ents[::5]
                ])  # fmt: skip
                for x in tfs:
                    x.referencia = f"{Tarefa.PREFIXO_REFERENCIA}-{x.pk:06d}"
                Tarefa.objects.bulk_update(tfs, ["referencia"])
            self.stdout.write(f"  {min(base + lote, n)} de {n} entidades…")
        self.stdout.write(f"Gerado em {time.monotonic() - inicio:.0f} s.")

    def _medir(self, u, repeticoes):
        from apps.entidades.models import Entidade
        from apps.imoveis.models import Imovel
        from apps.procuras.models import Procura

        c = Client(HTTP_HOST=(settings.ALLOWED_HOSTS or ["localhost"])[0].lstrip(".") or "localhost")
        c.force_login(u)
        procura = Procura.objects.ativos().order_by("pk").first()
        pedidos = [
            ("Entidades: lista (1.ª página)", "/api/entidades/"),
            ("Entidades: pesquisa por nome", "/api/entidades/?pesquisa=Ensaio 1234"),
            ("Entidades: pesquisa por telefone", "/api/entidades/?pesquisa=9100012"),
            ("Imóveis: lista", "/api/imoveis/"),
            ("Oportunidades: lista", "/api/oportunidades/"),
            ("Procuras: lista", "/api/procuras/"),
            ("Tarefas: lista", "/api/tarefas/"),
            ("Dashboard: o meu dia", "/api/painel/widgets/o_meu_dia/"),
            ("Dashboard: contadores", "/api/painel/widgets/contadores/"),
            ("Estatísticas", "/api/estatisticas/"),
            ("Estatísticas da angariação", "/api/angariacao/estatisticas/"),
        ]
        if procura:
            pedidos.append(("Procura: imóveis compatíveis", f"/api/procuras/{procura.pk}/correspondencias/"))
        e = Entidade.objects.ativos().order_by("-pk").first()
        if e:
            pedidos.append(("Entidade: ficha", f"/api/entidades/{e.pk}/"))
        linhas = ["| Pedido | Mediana (ms) | Pior (ms) | Consultas à BD | Resposta (KB) | Estado |",
                  "|---|---:|---:|---:|---:|---|"]  # fmt: skip
        for nome, url in pedidos:
            tempos, consultas, tam, estado = [], 0, 0, 0
            for _ in range(repeticoes):
                with CaptureQueriesContext(connection) as q:
                    t0 = time.perf_counter()
                    r = c.get(url)
                    tempos.append((time.perf_counter() - t0) * 1000)
                consultas, tam, estado = len(q), len(r.content) / 1024, r.status_code
            linhas.append(f"| {nome} | {statistics.median(tempos):.0f} | {max(tempos):.0f} | {consultas} | "
                          f"{tam:.0f} | {estado} |")  # fmt: skip
        with connection.cursor() as cur:
            cur.execute("SELECT pg_size_pretty(pg_database_size(current_database()))")
            tamanho_bd = cur.fetchone()[0]
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
        cabecalho = [
            f"# Ensaio de desempenho — {timezone.localtime():%d/%m/%Y %H:%M}",
            "",
            f"- Entidades: {Entidade.objects.ativos().count()} · Imóveis: {Imovel.objects.ativos().count()} · "
            f"Procuras: {Procura.objects.ativos().count()}",
            f"- Base de dados: {tamanho_bd} · memória máxima deste processo: {rss:.0f} MB",
            f"- {repeticoes} repetições por pedido (a primeira inclui o aquecimento).",
            "",
        ]
        return "\n".join(cabecalho + linhas) + "\n"
