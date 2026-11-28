"""Gerar notificações (sem repetições), escolher os canais pelas preferências e enviá-las, registando cada passo."""

import logging
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, connection, transaction
from django.db.models import Q
from django.utils import timezone

from apps.configuracao.models import parametro
from apps.contas.models import Operacao
from apps.contas.permissoes import filtrar, pode

from .catalogo import CANAIS_EXTERNOS, TIPOS
from .models import ConfiguracaoNotificacao, Entrega, Notificacao, PreferenciaNotificacao, SubscricaoPush

logger = logging.getLogger(__name__)
BLOQUEIO = 590_001
E = Entrega.Estado


# Configuração e preferências -----------------------------------------------------------------------------------


def configuracao(tipo) -> dict:
    nome, descricao, sino, email, push = TIPOS[tipo]
    c = ConfiguracaoNotificacao.objects.filter(tipo=tipo).first()
    base = {"tipo": tipo, "nome": nome, "descricao": descricao, "ativo": True, "sino": sino, "email": email,
            "push": push, "obrigatorio": False}  # fmt: skip
    if c:
        base.update(ativo=c.ativo, sino=c.sino, email=c.email, push=c.push, obrigatorio=c.obrigatorio)
    return base


def canais(u, tipo) -> dict[str, bool]:
    """Canais ativos desta pessoa para este tipo: os do Administrador, salvo preferência pessoal (se não for
    obrigatório)."""
    c = configuracao(tipo)
    if not c["ativo"]:
        return {"sino": False, "email": False, "push": False}
    saida = {k: c[k] for k in ("sino", "email", "push")}
    if not c["obrigatorio"]:
        for p in PreferenciaNotificacao.objects.filter(utilizador=u, tipo=tipo):
            saida[p.canal] = p.ativo
    return saida


# Criar -----------------------------------------------------------------------------------------------------------


def notificar(u, tipo, chave, titulo, texto="", caminho="") -> Notificacao | None:
    """Cria a notificação uma só vez por (pessoa, chave) e as entregas pendentes dos canais externos ativos.
    Devolve None se já existia ou se a pessoa não quer receber este tipo por nenhum canal."""
    if not u.is_active:
        return None
    ativos = canais(u, tipo)
    if not any(ativos.values()):
        return None
    try:
        with transaction.atomic():
            n = Notificacao.objects.create(utilizador=u, tipo=tipo, chave=chave[:120], titulo=titulo[:200],
                                           texto=texto, caminho=caminho[:300], no_sino=ativos["sino"])  # fmt: skip
            for canal in CANAIS_EXTERNOS:
                if ativos[canal]:
                    Entrega.objects.create(notificacao=n, canal=canal)
            return n
    except IntegrityError:
        return None  # já existia: o mesmo acontecimento não se repete


# Acontecimentos com data (calculados a cada ciclo; a chave impede repetições) -----------------------------------


def _tarefas(u, hoje):
    from apps.agenda.servicos import caminho_tarefa
    from apps.painel.servicos import _minhas_tarefas

    for t in _minhas_tarefas(u).filter(prazo__lte=hoje):
        if t.prazo == hoje:
            notificar(u, "tarefa_hoje", f"tarefa-{t.pk}-hoje-{t.prazo}", f"Tarefa para hoje: {t.titulo}",
                      caminho=caminho_tarefa(t))  # fmt: skip
        else:
            notificar(u, "tarefa_atrasada", f"tarefa-{t.pk}-atrasada-{t.prazo}", f"Tarefa atrasada: {t.titulo}",
                      f"O prazo era {t.prazo:%d/%m/%Y}.", caminho_tarefa(t))  # fmt: skip


def _agenda(u, agora):
    from apps.agenda.servicos import avisos

    tipos = {"compromisso": "compromisso_proximo", "visita": "visita_proxima"}
    for a in avisos(u, agora):
        if a["origem"] in tipos:
            quando = timezone.localtime(a["momento"]).strftime("%d/%m %H:%M") if a["momento"] else ""
            notificar(u, tipos[a["origem"]], a["chave"], a["titulo"], f"Começa às {quando}." if quando else "",
                      a["caminho"])  # fmt: skip


def _aniversarios(u, hoje):
    from apps.entidades.models import Entidade

    if not pode(u, "entidades", Operacao.CONSULTAR):
        return
    qs = Entidade.objects.ativos().filter(responsavel=u, data_nascimento__month=hoje.month,
                                          data_nascimento__day=hoje.day)  # fmt: skip
    for e in qs:
        notificar(u, "aniversario", f"aniversario-{e.pk}-{hoje.year}", f"Aniversário de {e.nome_completo}",
                  caminho=f"/entidades/{e.pk}")  # fmt: skip


def _cmi(u, hoje):
    from apps.angariacoes.models import Angariacao
    from apps.angariacoes.servicos import alerta

    if not pode(u, "angariacoes", Operacao.CONSULTAR):
        return
    qs = filtrar(u, "angariacoes", Operacao.CONSULTAR, Angariacao.objects.ativos(), campo_partilhas="partilhada_com")
    for a in qs.filter(responsavel=u, data_fim_vigente__isnull=False, data_fim_vigente__gte=hoje):
        al = alerta(a, hoje)
        if al:
            notificar(u, "cmi_a_expirar", f"cmi-{a.pk}-{a.data_fim_vigente}-{al['limiar']}",
                      f"CMI {a.referencia} termina em {al['dias']} dias",
                      f"Fim do contrato: {a.data_fim_vigente:%d/%m/%Y}.", f"/angariacoes/{a.pk}")  # fmt: skip


def _leads(u, agora):
    from apps.oportunidades.models import Oportunidade

    if not pode(u, "oportunidades", Operacao.CONSULTAR):
        return
    desde = agora - timedelta(days=2)
    qs = Oportunidade.objects.ativos().filter(responsavel=u, criado_em__gte=desde).exclude(criado_por=u)
    for o in qs.select_related("entidade"):
        nome = o.entidade.nome_completo if o.entidade_id else o.referencia
        notificar(u, "lead_nova", f"lead-{o.pk}-{u.pk}", f"Nova oportunidade: {nome}", o.referencia or "",
                  f"/oportunidades/{o.pk}")  # fmt: skip


def _aprovacoes(u):
    if pode(u, "comunicacao", Operacao.APROVAR):
        from apps.comunicacao.models import Envio

        qs = filtrar(u, "comunicacao", Operacao.APROVAR, Envio.objects.ativos(), campo_partilhas="partilhada_com")
        for e in qs.filter(estado=Envio.Estado.AGUARDA).exclude(pedido_por=u).exclude(responsavel=u):
            notificar(u, "aprovacao_pendente", f"envio-{e.pk}-{e.pedido_em:%Y%m%d%H%M%S}",
                      f"Autorizar envio de email: {e.assunto}", e.motivo_pedido, f"/comunicacao/{e.pk}")  # fmt: skip
    if pode(u, "faturacao", Operacao.APROVAR):
        from apps.comissoes.models import Comissao, ExcecaoComissao

        com = filtrar(u, "faturacao", Operacao.APROVAR, Comissao.objects.ativos(), campo_partilhas="partilhada_com")
        exc = ExcecaoComissao.objects.filter(comissao__in=com, estado=ExcecaoComissao.Estado.PENDENTE)
        for x in exc.exclude(requerente=u).exclude(comissao__beneficiarios__utilizador=u).distinct():
            notificar(u, "aprovacao_pendente", f"excecao-{x.pk}", f"Exceção de comissão por decidir ({x.comissao})",
                      caminho=f"/faturacao/comissoes/{x.comissao_id}")  # fmt: skip


def gerar(u, agora=None):
    """Notificações com data desta pessoa (idempotente: pode correr quantas vezes for preciso)."""
    agora = agora or timezone.now()
    hoje = timezone.localtime(agora).date()
    for passo in (lambda: _tarefas(u, hoje), lambda: _agenda(u, agora), lambda: _aniversarios(u, hoje),
                  lambda: _cmi(u, hoje), lambda: _leads(u, agora), lambda: _aprovacoes(u)):  # fmt: skip
        try:
            passo()
        except Exception:  # noqa: BLE001 — um passo com erro não impede os outros
            logger.exception("Erro a gerar notificações de %s", u)


# Enviar ----------------------------------------------------------------------------------------------------------


def _enviados_hoje(u, canal, agora):
    inicio = timezone.localtime(agora).replace(hour=0, minute=0, second=0, microsecond=0)
    return Entrega.objects.filter(notificacao__utilizador=u, canal=canal, emitida_em__gte=inicio).count()


def _email(entrega, agora):
    from apps.comunicacao import fornecedor as forn
    from apps.comunicacao.models import Remetente
    from apps.comunicacao.servicos import excessos

    n, u = entrega.notificacao, entrega.notificacao.utilizador
    rem = Remetente.objects.filter(tipo=Remetente.Tipo.CENTRAL, ativo=True).order_by("pk").first()
    if not u.email or rem is None or (forn.modo() == "brevo" and rem.verificacao != Remetente.Verificacao.VERIFICADO):
        return E.SEM_MEIO, "Sem email da pessoa ou sem remetente central confirmado.", ""
    _, externos = excessos(u, 1)
    if externos:
        return None, "Limite do Brevo atingido: fica para depois.", ""
    link = f"{settings.CRM_URL_FRONTEND.rstrip('/')}{n.caminho}" if n.caminho else settings.CRM_URL_FRONTEND
    texto = "\n\n".join(x for x in [n.titulo, n.texto, f"Abrir no CRM: {link}"] if x)
    from html import escape

    html = "<div>" + escape(texto).replace("\n", "<br>") + "</div>"
    r = forn.fornecedor().enviar(remetente=rem, para_email=u.email, para_nome=u.nome, assunto=f"CRM: {n.titulo}",
                                 texto=texto, html=html, etiqueta="notificacao")  # fmt: skip
    if r.sucesso:
        return E.EMITIDA, "", r.id_mensagem
    return (None if r.temporario else E.FALHOU), r.erro, ""


def _push(entrega, agora):
    from . import push

    n = entrega.notificacao
    subs = list(SubscricaoPush.objects.filter(utilizador=n.utilizador, ativa=True))
    if not subs:
        return E.SEM_MEIO, "Nenhum aparelho autorizado.", ""
    erros, ok = [], 0
    for s in subs:
        try:
            push.enviar(s, n.titulo, n.texto, n.caminho)
            ok += 1
        except Exception as e:  # noqa: BLE001
            erros.append(str(e)[:200])
    if ok:
        return E.EMITIDA, "; ".join(erros), ""
    return None, "; ".join(erros), ""


def despachar(agora=None, limite=200):
    """Envia as entregas pendentes (email e push). Tentativas limitadas; cada resultado fica registado."""
    agora = agora or timezone.now()
    maximo = int(parametro("notificacoes_max_dia"))
    tentativas = int(parametro("email_tentativas_max"))
    pendentes = Entrega.objects.filter(estado=E.PENDENTE).select_related("notificacao__utilizador")[:limite]
    for ent in pendentes:
        u = ent.notificacao.utilizador
        if _enviados_hoje(u, ent.canal, agora) >= maximo:
            ent.estado, ent.ultimo_erro = E.LIMITE, f"Máximo de {maximo} por dia neste canal."
            ent.save()
            continue
        ent.tentativas += 1
        try:
            estado, erro, mid = (_email if ent.canal == "email" else _push)(ent, agora)
        except Exception as e:  # noqa: BLE001
            estado, erro, mid = None, str(e)[:500], ""
        ent.ultimo_erro = erro
        if estado == E.EMITIDA:
            ent.estado, ent.emitida_em, ent.id_mensagem = E.EMITIDA, agora, mid
        elif estado is not None:
            ent.estado = estado
        elif ent.tentativas >= tentativas:
            ent.estado = E.FALHOU
        ent.save()


def aviso_brevo(evento, id_mensagem, agora=None):
    """Confirmação de entrega (ou devolução) de um email de notificação, pelos avisos do Brevo."""
    ent = Entrega.objects.filter(canal="email", id_mensagem=id_mensagem).first() if id_mensagem else None
    if ent is None:
        return False
    if evento == "delivered" and ent.estado == E.EMITIDA:
        ent.estado, ent.entregue_em = E.ENTREGUE, agora or timezone.now()
        ent.save()
    elif evento in ("hard_bounce", "soft_bounce", "blocked", "invalid_email", "error") and ent.estado == E.EMITIDA:
        ent.estado, ent.ultimo_erro = E.FALHOU, f"Devolvido pelo Brevo: {evento}"
        ent.save()
    return True


# Ciclo -----------------------------------------------------------------------------------------------------------


def ciclo(agora=None) -> dict:
    """Uma volta do serviço operacional: notificações com data, automações e envios. Só corre uma de cada vez."""
    from apps.contas.models import Utilizador

    from .automacoes import executar_todas

    agora = agora or timezone.now()
    with connection.cursor() as c:
        c.execute("SELECT pg_try_advisory_lock(%s)", [BLOQUEIO])
        if not c.fetchone()[0]:
            return {"ocupado": True}
    try:
        for u in Utilizador.objects.filter(is_active=True):
            gerar(u, agora)
        execucoes = executar_todas(agora)
        despachar(agora)
        return {"ocupado": False, "execucoes": execucoes}
    finally:
        with connection.cursor() as c:
            c.execute("SELECT pg_advisory_unlock(%s)", [BLOQUEIO])


def pendentes_sino(u):
    return Notificacao.objects.filter(utilizador=u, no_sino=True).filter(Q(lida_em__isnull=True))
