"""Regras dos envios de email: destinatários (RGPD), limites e submissão ao fornecedor (D-57)."""

import re
from datetime import datetime, time
from html import escape

from django.db import connection, transaction
from django.utils import timezone
from rest_framework import serializers

from apps.configuracao.models import parametro
from apps.contas.models import Operacao
from apps.contas.permissoes import filtrar
from apps.core.auditoria import registar
from apps.entidades.models import Entidade

from . import fornecedor as forn
from .models import Destinatario, Envio, LimiteUtilizador, Remetente, Tentativa

MODULO = "comunicacao"
BLOQUEIO = 570_001  # chave do bloqueio que serializa as reservas de quota (PostgreSQL advisory lock)
E = Destinatario.Estado


class Conflito(Exception):
    """Erro com resposta 409 e dados extra (ex.: limites excedidos)."""

    def __init__(self, mensagem, codigo, **dados):
        super().__init__(mensagem)
        self.mensagem, self.codigo, self.dados = mensagem, codigo, dados


# Limites -----------------------------------------------------------------------------------------------


def _inicio(d):
    return timezone.make_aware(datetime.combine(d, time.min))


def _usados(qs, hoje):
    qs = qs.filter(contabilizado=True)
    return {
        "dia": qs.filter(submetido_em__gte=_inicio(hoje)).count(),
        "mes": qs.filter(submetido_em__gte=_inicio(hoje.replace(day=1))).count(),
    }


def _notificacoes_email(hoje):
    """Emails de notificação já emitidos (contam para o limite real do Brevo)."""
    from apps.notificacoes.models import Entrega

    qs = Entrega.objects.filter(canal="email", emitida_em__isnull=False)
    return {
        "dia": qs.filter(emitida_em__gte=_inicio(hoje)).count(),
        "mes": qs.filter(emitida_em__gte=_inicio(hoje.replace(day=1))).count(),
    }


def _limite(chave):
    v = parametro(chave)
    return None if v in ("", None) else int(v)


def limites_utilizador(u) -> dict:
    exc = LimiteUtilizador.objects.filter(utilizador=u).first()
    return {
        "dia": exc.dia if exc and exc.dia is not None else _limite("email_limite_utilizador_dia"),
        "mes": exc.mes if exc and exc.mes is not None else _limite("email_limite_utilizador_mes"),
        "excecao": bool(exc and (exc.dia is not None or exc.mes is not None)),
    }


def consumo(u, hoje=None, com_creditos=False) -> dict:
    """Limites e uso atual: da empresa, do utilizador e do fornecedor (o fornecedor conta toda a conta)."""
    hoje = hoje or timezone.localdate()
    todos = _usados(Destinatario.objects.all(), hoje)
    sistema = _notificacoes_email(hoje)
    meus = _usados(Destinatario.objects.filter(envio__responsavel=u), hoje)
    lim_u = limites_utilizador(u)

    def bloco(nome, limite_dia, limite_mes, usados):
        return {
            "nome": nome,
            "dia": {"limite": limite_dia, "usado": usados["dia"]},
            "mes": {"limite": limite_mes, "usado": usados["mes"]},
        }

    saida = {
        "empresa": bloco("Empresa", _limite("email_limite_empresa_dia"), _limite("email_limite_empresa_mes"), todos),
        "utilizador": {**bloco("Os seus envios", lim_u["dia"], lim_u["mes"], meus), "excecao": lim_u["excecao"]},
        "fornecedor": bloco("Brevo (limite real do plano)", _limite("email_limite_fornecedor_dia"),
                            _limite("email_limite_fornecedor_mes"),
                            {k: todos[k] + sistema[k] for k in todos}),
        "alerta_percentagem": parametro("email_alerta_percentagem"),
        "modo": forn.modo(),
    }  # fmt: skip
    if com_creditos:
        saida["fornecedor"]["creditos"] = forn.fornecedor().creditos()
    return saida


def alertas_consumo(u) -> list[dict]:
    """Limites em que o uso já chegou à percentagem de aviso: [{"nome", "n"}] (n = emails já usados)."""
    c = consumo(u)
    pct, nomes = c["alerta_percentagem"], {"dia": "hoje", "mes": "este mês"}
    avisos = []
    for chave in ("utilizador", "empresa"):
        for periodo in ("dia", "mes"):
            lim, usado = c[chave][periodo]["limite"], c[chave][periodo]["usado"]
            if lim and usado * 100 >= lim * pct:
                quem = "Os seus emails" if chave == "utilizador" else "Emails da empresa"
                avisos.append({"nome": f"{quem} {nomes[periodo]} (limite {lim})", "n": usado})
    return avisos


def excessos(u, n, hoje=None, creditos=None) -> tuple[list, list]:
    """(internos, fornecedor): limites que `n` envios novos ultrapassariam."""
    c = consumo(u, hoje)
    internos, externos = [], []
    for chave, lista in (("utilizador", internos), ("empresa", internos), ("fornecedor", externos)):
        for periodo, nome in (("dia", "diário"), ("mes", "mensal")):
            lim, usado = c[chave][periodo]["limite"], c[chave][periodo]["usado"]
            if lim is not None and usado + n > lim:
                quem = {"utilizador": "do utilizador", "empresa": "da empresa", "fornecedor": "do Brevo"}[chave]
                lista.append({"limite": f"Limite {nome} {quem}", "valor": lim, "usado": usado, "pedido": n})
    if creditos is not None and n > creditos:
        externos.append({"limite": "Créditos disponíveis no plano do Brevo", "valor": creditos, "usado": 0,
                         "pedido": n})  # fmt: skip
    return internos, externos


# Destinatários -----------------------------------------------------------------------------------------


def _entidades_visiveis(u):
    return filtrar(u, "entidades", Operacao.CONSULTAR, Entidade.objects.ativos(), campo_partilhas="partilhada_com")


def candidatos(envio, u) -> list[tuple]:
    """[(entidade, motivo_exclusao)]. Campanha: inscrições ativas do plano visíveis para quem prepara, com a regra
    de RGPD do plano (D-55); individual: a entidade escolhida (é comunicação do negócio, não marketing)."""
    from apps.marketing_entidades.models import Inscricao
    from apps.marketing_entidades.servicos import impedimento_rgpd

    if envio.tipo == Envio.Tipo.INDIVIDUAL:
        e = envio.entidade
        return [(e, "" if e.email else "A entidade não tem email.")]
    visiveis = _entidades_visiveis(u).values("pk")
    ids = Inscricao.objects.ativos().filter(plano=envio.plano, estado=Inscricao.Estado.ATIVA, entidade__in=visiveis)
    saida, vistos = [], set()
    for e in Entidade.objects.filter(pk__in=ids.values("entidade_id")).order_by("nome_completo", "id"):
        motivo = impedimento_rgpd(e, envio.plano) or ""
        if not motivo and not e.email:
            motivo = "Sem email."
        if not motivo and e.email in vistos:
            motivo = "Email repetido (já recebe por outra entidade)."
        if not motivo:
            vistos.add(e.email)
        saida.append((e, motivo))
    return saida


def preparar(envio, u):
    """Cria ou atualiza a lista de destinatários de um envio por enviar (não envia nada)."""
    atuais = {d.entidade_id: d for d in envio.destinatarios.all()}
    novos = set()
    for e, motivo in candidatos(envio, u):
        novos.add(e.pk)
        d = atuais.get(e.pk) or Destinatario(envio=envio, entidade=e)
        if d.pk and d.estado not in (E.PREPARADO, E.EXCLUIDO):
            continue
        d.email, d.nome = e.email, e.nome_completo
        d.estado, d.motivo_exclusao = (E.EXCLUIDO, motivo) if motivo else (E.PREPARADO, "")
        d.save()
    for pk, d in atuais.items():
        if pk not in novos and d.estado == E.PREPARADO:
            d.estado, d.motivo_exclusao = E.EXCLUIDO, "Já não está no plano ou deixou de estar visível."
            d.save()


def resumo(envio) -> dict:
    ds = list(envio.destinatarios.all())
    motivos = {}
    for d in ds:
        if d.estado == E.EXCLUIDO:
            motivos[d.motivo_exclusao] = motivos.get(d.motivo_exclusao, 0) + 1
    contagem = {k: sum(1 for d in ds if d.estado == k) for k in E.values}
    avisos = []
    if envio.tipo == Envio.Tipo.INDIVIDUAL and envio.entidade and envio.entidade.oposicao_marketing:
        avisos.append("A entidade opôs-se a marketing: use este email só para assuntos do negócio.")
    return {
        "total": len(ds), "por_enviar": contagem[E.PREPARADO], "excluidos": contagem[E.EXCLUIDO],
        "motivos_exclusao": [{"motivo": k, "n": v} for k, v in sorted(motivos.items())],
        "estados": contagem, "avisos": avisos,
    }  # fmt: skip


# Envio -------------------------------------------------------------------------------------------------


def _texto(envio, d):
    from apps.entidades.models import Entidade as Ent

    e = Ent.objects.filter(pk=d.entidade_id).only("nome").first()
    corpo = envio.corpo.replace("{nome}", (e.nome if e else "") or d.nome)
    if envio.tipo == Envio.Tipo.CAMPANHA and parametro("email_rodape_campanhas"):
        corpo += "\n\n--\n" + parametro("email_rodape_campanhas")
    # Ligações (https://…) ficam clicáveis no email.
    html_corpo = re.sub(r"(https?://[^\s<]+)", r'<a href="\1">\1</a>', escape(corpo))
    html = "<div>" + html_corpo.replace("\n", "<br>") + "</div>"
    return corpo, html


def _remetente_valido(envio):
    r = Remetente.objects.get(pk=envio.remetente_id)
    if not r.pode_usar(envio.responsavel):
        raise serializers.ValidationError({"remetente": "Este remetente está desativado ou não está autorizado."})
    if forn.modo() == "brevo" and r.verificacao != Remetente.Verificacao.VERIFICADO:
        raise serializers.ValidationError(
            {"remetente": "O remetente ainda não foi confirmado pelo Brevo (Configurações → Emails → Verificar)."}
        )
    return r


def _bloquear():
    with connection.cursor() as c:
        c.execute("SELECT pg_advisory_xact_lock(%s)", [BLOQUEIO])


def reservar(envio_id, u, *, confirmar_n=None, exceder=False, motivo="", repetir=False, request=None):
    """Passo 1 (atómico): valida tudo, reserva a quota e marca os destinatários como «submetido». Devolve os
    destinatários a submeter. Ninguém volta a enviar os mesmos: só se reservam os que estão «preparado»."""
    from apps.contas.permissoes import pode_no_registo

    with transaction.atomic():
        _bloquear()
        envio = Envio.objects.select_for_update().get(pk=envio_id)
        if repetir:
            if envio.estado != Envio.Estado.SUBMETIDO:
                raise Conflito("Só se repetem falhas de envios já submetidos.", "estado")
            maximo = parametro("email_tentativas_max")
            alvo = envio.destinatarios.filter(estado=E.FALHOU, tentativas__lt=maximo)
        else:
            if envio.estado not in (Envio.Estado.PREPARADO, Envio.Estado.AUTORIZADO):
                raise Conflito(f"Este envio já não pode ser enviado ({envio.get_estado_display()}).", "estado")
            if envio.tipo == Envio.Tipo.CAMPANHA:
                preparar(envio, envio.responsavel)  # revalida o RGPD e o plano no momento do envio
            alvo = envio.destinatarios.filter(estado=E.PREPARADO)
        n = alvo.count()
        if n == 0:
            raise Conflito("Não há destinatários para enviar.", "sem_destinatarios")
        if not repetir and confirmar_n != n:
            raise Conflito(f"O número de destinatários mudou: são agora {n}. Confirme outra vez.", "confirmar", n=n)
        _remetente_valido(envio)
        internos, externos = excessos(envio.responsavel, n, creditos=forn.fornecedor().creditos())
        if externos:
            raise Conflito("O limite do fornecedor (Brevo) não permite este envio. Tente mais tarde ou reduza os "
                           "destinatários.", "limite_fornecedor", excessos=externos)  # fmt: skip
        if internos:
            autorizado = envio.estado == Envio.Estado.AUTORIZADO and (envio.autorizado_n or 0) >= n
            pode_aprovar = pode_no_registo(u, MODULO, Operacao.APROVAR, envio, campo_partilhas="partilhada_com")
            if not autorizado and exceder and pode_aprovar:
                if not motivo.strip():
                    raise serializers.ValidationError({"motivo": "Indique o motivo para exceder o limite."})
                envio.autorizado_por, envio.autorizado_em, envio.autorizado_n = u, timezone.now(), n
                envio.motivo_decisao = motivo.strip()
                registar("envio_email.limite_excedido", modulo=MODULO, objeto=envio, request=request,
                         dados={"excessos": internos, "motivo": envio.motivo_decisao})  # fmt: skip
            elif not autorizado:
                raise Conflito("Este envio ultrapassa um limite interno e precisa de autorização.", "limite_interno",
                               excessos=internos, pode_exceder=pode_aprovar)  # fmt: skip
        agora = timezone.now()
        reservados = []
        for d in alvo.select_for_update():
            d.estado, d.contabilizado, d.submetido_em = E.SUBMETIDO, True, agora
            d.tentativas += 1
            d.save()
            reservados.append(d.pk)
        envio.estado, envio.modo = Envio.Estado.EM_ENVIO, forn.modo()
        if not repetir:
            envio.submetido_em, envio.submetido_por = agora, u
        envio.atualizado_por = u
        envio.save()
        registar("envio_email.submetido", modulo=MODULO, objeto=envio, request=request,
                 dados={"destinatarios": n, "modo": envio.modo, "repeticao": repetir})  # fmt: skip
    return reservados


def _anexos(envio) -> list:
    """Anexos do envio: o PDF do relatório para os proprietários (D-72), gerado no momento do envio."""
    if not envio.relatorio_id:
        return []
    from apps.angariacoes.relatorio_envio import pdf_anexo

    return [pdf_anexo(envio.relatorio)]


def submeter(envio_id, ids):
    """Passo 2 (fora da transação da reserva): pede ao fornecedor, um a um, e regista cada tentativa."""
    envio = Envio.objects.select_related("remetente").get(pk=envio_id)
    f = forn.fornecedor()
    anexos = _anexos(envio)
    for d in Destinatario.objects.filter(pk__in=ids, estado=E.SUBMETIDO):
        texto, html = _texto(envio, d)
        r = f.enviar(remetente=envio.remetente, para_email=d.email, para_nome=d.nome, assunto=envio.assunto,
                     texto=texto, html=html, etiqueta=envio.referencia, anexos=anexos)  # fmt: skip
        Tentativa.objects.create(destinatario=d, modo=f.modo, sucesso=r.sucesso, detalhe=r.erro or r.id_mensagem)
        agora = timezone.now()
        if r.sucesso:
            d.estado, d.id_mensagem, d.aceite_em, d.ultimo_erro = E.ACEITE, r.id_mensagem, agora, ""
        else:
            # Recusado pelo fornecedor: não conta para os limites; pode repetir-se se o erro for temporário.
            d.estado, d.ultimo_erro, d.falhou_em, d.contabilizado = E.FALHOU, r.erro, agora, False
            if not r.temporario:
                d.tentativas = max(d.tentativas, parametro("email_tentativas_max"))
        d.save()
    Envio.objects.filter(pk=envio_id, estado=Envio.Estado.EM_ENVIO).update(estado=Envio.Estado.SUBMETIDO)


def enviar(envio_id, u, **kwargs):
    ids = reservar(envio_id, u, **kwargs)
    submeter(envio_id, ids)
    return Envio.objects.get(pk=envio_id)


# Avisos do fornecedor (webhook) ------------------------------------------------------------------------

ENTREGUE = {"delivered"}
FALHAS = {"hard_bounce", "soft_bounce", "blocked", "invalid_email", "error"}
ABERTURAS = {"opened", "unique_opened", "proxy_open"}


def aviso_fornecedor(dados: dict):
    """Atualiza o destinatário a partir do aviso do Brevo. Só avança estados (nunca volta atrás); a abertura é
    só informativa e não muda o estado."""
    from .models import EventoFornecedor

    evento = str(dados.get("event", ""))[:40]
    mid = str(dados.get("message-id") or dados.get("messageId") or "")[:200]
    d = Destinatario.objects.filter(id_mensagem=mid).first() if mid else None
    EventoFornecedor.objects.create(evento=evento, id_mensagem=mid, destinatario=d, dados=dados)
    if d is None:
        from apps.notificacoes.servicos import aviso_brevo

        aviso_brevo(evento, mid)
        return
    agora = timezone.now()
    if evento in ENTREGUE and d.estado in (E.SUBMETIDO, E.ACEITE):
        d.estado, d.entregue_em = E.ENTREGUE, agora
    elif evento in FALHAS and d.estado in (E.SUBMETIDO, E.ACEITE):
        d.estado, d.falhou_em = E.FALHOU, agora
        d.ultimo_erro = f"{evento}: {dados.get('reason', '')}"[:500]
        d.tentativas = max(d.tentativas, parametro("email_tentativas_max"))  # devolução: não se repete sozinho
    elif evento in ABERTURAS and not d.aberto_em:
        d.aberto_em = agora
    else:
        return
    d.save()
