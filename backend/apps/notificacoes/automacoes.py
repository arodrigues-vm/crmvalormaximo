"""Motor de automações (F4-09, D-59): «quando <gatilho> (e <condições>), <ação>».

- Ações: **criar tarefa** (ligada ao registo) e **notificar**. Não altera campos dos registos (escolha do proprietário).
- Cada execução tem uma chave única: o mesmo acontecimento nunca dispara duas vezes, mesmo que o ciclo corra muitas
  vezes ou em simultâneo.
- Só reage ao que acontece depois de a automação ser ligada (registos criados) ou às datas que entram na janela.
- Nenhuma automação contorna permissões: o destinatário tem de poder ver o registo; senão a execução fica
  «ignorada» com o motivo.
"""

import logging
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import serializers

from apps.configuracao.personalizados import modelo_do_ecra, registos_visiveis, titulo_registo
from apps.contas.models import Operacao, Utilizador
from apps.core.auditoria import registar

from .models import Automacao, ExecucaoAutomacao

logger = logging.getLogger(__name__)
ORIGENS_TAREFA = {"entidades", "imoveis", "angariacoes", "oportunidades", "procuras", "visitas", "propostas",
                  "transacoes"}  # fmt: skip

# chave: (nome, ecrã, tipo, campo de data, explicação dos dias)
GATILHOS = {
    "oportunidade_criada": ("Oportunidade de angariação criada", "oportunidades", "criado", None, None),
    "procura_criada": ("Procura criada", "procuras", "criado", None, None),
    "entidade_criada": ("Entidade criada", "entidades", "criado", None, None),
    "visita_criada": ("Visita marcada", "visitas", "criado", None, None),
    "proposta_criada": ("Proposta criada", "propostas", "criado", None, None),
    "cmi_a_expirar": ("CMI perto do fim", "angariacoes", "antes", "data_fim_vigente", "dias antes do fim"),
    "escritura_proxima": ("Escritura prevista a aproximar-se", "transacoes", "antes", "data_escritura_prevista",
                          "dias antes da escritura"),
    "aniversario_entidade": ("Aniversário de uma entidade", "entidades", "aniversario", "data_nascimento",
                             "dias antes do aniversário (0 = no próprio dia)"),
    "tarefa_atrasada": ("Tarefa atrasada", "tarefas", "depois", "prazo", "dias de atraso"),
}  # fmt: skip
ACOES = {"criar_tarefa": "Criar tarefa", "notificar": "Avisar (notificação)"}
JANELA_CRIADOS = timedelta(days=7)


# Validação ---------------------------------------------------------------------------------------------------------


def validar(gatilho, condicoes, acao, parametros) -> tuple[dict, dict]:
    from apps.relatorios.catalogo import colunas

    if gatilho not in GATILHOS:
        raise serializers.ValidationError({"gatilho": "Gatilho inválido."})
    _, ecra, tipo, _, dias_txt = GATILHOS[gatilho]
    if acao not in ACOES:
        raise serializers.ValidationError({"acao": "Ação inválida."})
    if acao == "criar_tarefa" and ecra not in ORIGENS_TAREFA:
        raise serializers.ValidationError({"acao": "Este gatilho só pode avisar (não cria tarefas)."})
    cond = condicoes or {}
    if not isinstance(cond, dict):
        raise serializers.ValidationError({"condicoes": "Condições inválidas."})
    limpo = {}
    if dias_txt:
        try:
            dias = int(cond.get("dias", 0))
        except (TypeError, ValueError) as e:
            raise serializers.ValidationError({"condicoes": "Indique o número de dias."}) from e
        if not 0 <= dias <= 365:
            raise serializers.ValidationError({"condicoes": "Os dias têm de estar entre 0 e 365."})
        limpo["dias"] = dias
    cols = colunas(ecra)
    listas = cond.get("listas") or {}
    if not isinstance(listas, dict):
        raise serializers.ValidationError({"condicoes": "Condições inválidas."})
    limpo["listas"] = {}
    for chave, ids in listas.items():
        c = cols.get(chave)
        if not c or not c.lista or not isinstance(ids, list) or any(not isinstance(i, int) for i in ids):
            raise serializers.ValidationError({"condicoes": f"Condição inválida: {chave}."})
        if ids:
            limpo["listas"][chave] = ids
    p = parametros or {}
    if not isinstance(p, dict):
        raise serializers.ValidationError({"parametros": "Parâmetros inválidos."})
    titulo = str(p.get("titulo", "")).strip()
    if not titulo or len(titulo) > 150:
        raise serializers.ValidationError({"parametros": "Indique o título (até 150 caracteres)."})
    destino = p.get("destinatario", "responsavel")
    if destino != "responsavel":
        if not isinstance(destino, int) or not Utilizador.objects.filter(pk=destino, is_active=True).exists():
            raise serializers.ValidationError({"parametros": "Destinatário inválido."})
    limpo_p = {"titulo": titulo, "texto": str(p.get("texto", ""))[:2000], "destinatario": destino}
    if acao == "criar_tarefa":
        try:
            prazo = int(p.get("prazo_dias", 0))
        except (TypeError, ValueError) as e:
            raise serializers.ValidationError({"parametros": "Prazo inválido."}) from e
        if not 0 <= prazo <= 365:
            raise serializers.ValidationError({"parametros": "O prazo tem de estar entre 0 e 365 dias."})
        limpo_p["prazo_dias"] = prazo
    return limpo, limpo_p


# Candidatos ------------------------------------------------------------------------------------------------------


def _candidatos(a: Automacao, agora):
    """[(objeto, chave)] que cumprem o gatilho e as condições."""
    from apps.agenda.servicos import aniversario_em

    _, ecra, tipo, campo, _ = GATILHOS[a.gatilho]
    hoje = timezone.localtime(agora).date()
    qs = modelo_do_ecra(ecra).objects.ativos()
    for chave, ids in (a.condicoes.get("listas") or {}).items():
        qs = qs.filter(**{f"{chave}_id__in": ids})
    dias = int(a.condicoes.get("dias", 0))
    if tipo == "criado":
        desde = max(a.ativada_em or agora, agora - JANELA_CRIADOS)
        return [(o, f"{ecra}-{o.pk}") for o in qs.filter(criado_em__gte=desde)]
    if tipo == "antes":
        qs = qs.filter(**{f"{campo}__gte": hoje, f"{campo}__lte": hoje + timedelta(days=dias)})
        saida = []
        for o in qs:
            if ecra == "angariacoes" and o.estado(hoje) not in ("ativa", "renovada"):
                continue
            if ecra == "transacoes" and o.estado and o.estado.categoria in ("concluida", "cancelada"):
                continue
            saida.append((o, f"{ecra}-{o.pk}-{getattr(o, campo)}"))
        return saida
    if tipo == "depois":
        qs = qs.exclude(incluida=False).filter(**{f"{campo}__lte": hoje - timedelta(days=dias)})
        qs = qs.filter(Q(estado__categoria__in=("aberta", "em_curso")) | Q(estado__isnull=True))
        return [(o, f"{ecra}-{o.pk}-{getattr(o, campo)}") for o in qs]
    # aniversário (dentro dos próximos N dias, incluindo hoje)
    saida = []
    for o in qs.filter(data_nascimento__isnull=False):
        for ano in (hoje.year, hoje.year + 1):
            dia = aniversario_em(o.data_nascimento, ano)
            if hoje <= dia <= hoje + timedelta(days=dias):
                saida.append((o, f"{ecra}-{o.pk}-{ano}"))
                break
    return saida


def _nome(obj) -> str:
    for attr in ("nome_completo", "titulo"):
        if getattr(obj, attr, None):
            return getattr(obj, attr)
    if getattr(obj, "entidade_id", None):
        return obj.entidade.nome_completo
    if getattr(obj, "cliente_nome", ""):
        return obj.cliente_nome  # D-77: cliente da Rede ou externo
    try:
        return titulo_registo(obj)
    except Exception:  # noqa: BLE001
        return str(obj)


def _texto(modelo, obj):
    nome = _nome(obj)
    ref = getattr(obj, "referencia", "") or ""
    return (modelo or "").replace("{referencia}", ref).replace("{nome}", nome)


def _caminho(ecra, obj):
    if ecra == "tarefas":
        from apps.agenda.servicos import caminho_tarefa

        return caminho_tarefa(obj)
    return f"/{ecra}/{obj.pk}"


def _pode_ver(u, ecra, obj) -> bool:
    if ecra == "tarefas":
        from apps.tarefas.servicos import visiveis

        return visiveis(u, Operacao.CONSULTAR, type(obj).objects.filter(pk=obj.pk)).exists()
    return obj.pk in registos_visiveis(u, ecra, [obj.pk])


def _executar_um(a: Automacao, obj, chave, agora) -> ExecucaoAutomacao | None:
    from apps.tarefas.models import Tarefa
    from apps.tarefas.servicos import valor_categoria

    from .servicos import notificar

    _, ecra, *_ = GATILHOS[a.gatilho]
    try:
        with transaction.atomic():
            ex = ExecucaoAutomacao.objects.create(automacao=a, chave=chave, modulo=ecra, objeto_id=obj.pk,
                                                  resultado=ExecucaoAutomacao.Resultado.FEITA)  # fmt: skip
    except IntegrityError:
        return None  # já executada: sem duplicações
    p = a.parametros
    destino = getattr(obj, "responsavel", None) if p.get("destinatario") == "responsavel" else (
        Utilizador.objects.filter(pk=p.get("destinatario"), is_active=True).first())  # fmt: skip
    try:
        if destino is None or not destino.is_active:
            raise _Ignorar("Sem destinatário ativo.")
        if not _pode_ver(destino, ecra, obj):
            raise _Ignorar(f"{destino} não tem acesso a este registo (as automações não contornam permissões).")
        titulo, texto = _texto(p["titulo"], obj), _texto(p.get("texto", ""), obj)
        if a.acao == "criar_tarefa":
            t = Tarefa.objects.create(
                titulo=titulo[:150], descricao=texto, categoria=valor_categoria("categorias_tarefa", "geral"),
                estado=valor_categoria("estados_tarefa", "aberta"),
                prazo=timezone.localtime(agora).date() + timedelta(days=int(p.get("prazo_dias", 0))),
                origem_modulo=ecra, origem_id=obj.pk, responsavel=destino,
            )  # fmt: skip
            ex.tarefa, ex.detalhe = t, f"Tarefa {t.referencia} para {destino}."
            registar("automacao.tarefa_criada", modulo="tarefas", objeto=t,
                     dados={"automacao": a.nome, "registo": chave})  # fmt: skip
        else:
            n = notificar(destino, "automacao", f"auto-{a.pk}-{chave}", titulo, texto, _caminho(ecra, obj))
            ex.detalhe = f"Aviso para {destino}." if n else f"{destino} não recebe avisos de automações."
    except _Ignorar as e:
        ex.resultado, ex.detalhe = ExecucaoAutomacao.Resultado.IGNORADA, str(e)
    except Exception as e:  # noqa: BLE001 — a falha fica registada e não pára as outras
        logger.exception("Automação %s falhou em %s", a.pk, chave)
        ex.resultado, ex.detalhe = ExecucaoAutomacao.Resultado.FALHOU, str(e)[:500]
    ex.save()
    return ex


class _Ignorar(Exception):
    pass


def executar(a: Automacao, agora=None) -> int:
    agora = agora or timezone.now()
    n = 0
    for obj, chave in _candidatos(a, agora):
        if _executar_um(a, obj, chave, agora):
            n += 1
    return n


def executar_todas(agora=None) -> int:
    total = 0
    for a in Automacao.objects.filter(ativo=True):
        try:
            total += executar(a, agora)
        except Exception:  # noqa: BLE001
            logger.exception("Automação %s não correu", a.pk)
    return total
