"""Relatório para os proprietários: histórico, ligação de consulta e envio por email (D-72).

- **Histórico** (`RelatorioEnviado`): cada impressão, PDF simples, email ou ligação criada fica registada, com o
  período, as secções e a forma. Só se acrescenta.
- **Ligação de consulta** (`LigacaoRelatorio`): página só de leitura, sem entrar no CRM, sempre com os dados do
  dia; funciona enquanto o contrato estiver em vigor (decisão de 07/12/2026) ou até o consultor a desligar.
- **Email**: um envio individual (módulo Comunicação, com os mesmos limites e registos) por proprietário escolhido,
  com a mensagem, a ligação e o PDF simples em anexo (decisão de 07/12/2026).
"""

import re
import secrets

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from apps.core.auditoria import registar

from .models import Angariacao, LigacaoRelatorio, RelatorioEnviado

MODULO = "angariacoes"
TEXTO_EMAIL = (
    "Olá {nome},\n\n{mensagem}\n\nPode consultar o relatório de atividade do seu imóvel, sempre atualizado, "
    "nesta ligação:\n{ligacao}\n\nEm anexo segue também o relatório em PDF.\n\nCom os melhores cumprimentos,\n"
    "{consultor}"
)


def url_ligacao(lig: LigacaoRelatorio) -> str:
    return f"{settings.CRM_URL_FRONTEND.rstrip('/')}/relatorio/{lig.codigo}"


def registar_historico(cmi, u, forma, *, de=None, ate=None, seccoes=(), nomes="completo", mensagem="",
                       apresentacao=None, **extra):  # fmt: skip
    return RelatorioEnviado.objects.create(
        angariacao=cmi, forma=forma, de=de, ate=ate, seccoes=list(seccoes), nomes=nomes, mensagem=mensagem or "",
        apresentacao=apresentacao or {}, criado_por=u, **extra,
    )  # fmt: skip


def criar_ligacao(cmi, u, *, de, seccoes, nomes, mensagem, apresentacao=None, request=None) -> LigacaoRelatorio:
    hoje = timezone.localdate()
    if cmi.estado(hoje) not in ("ativa", "renovada", "por_iniciar"):
        raise serializers.ValidationError(
            {"detail": "A ligação só funciona enquanto o contrato estiver em vigor, e este não está."}
        )
    lig = LigacaoRelatorio.objects.create(
        angariacao=cmi, codigo=secrets.token_urlsafe(32), de=de, seccoes=list(seccoes), nomes=nomes,
        mensagem=mensagem or "", apresentacao=apresentacao or {}, criado_por=u,
    )  # fmt: skip
    registar_historico(cmi, u, RelatorioEnviado.Forma.LIGACAO, de=de, seccoes=seccoes, nomes=nomes,
                       mensagem=mensagem, apresentacao=apresentacao, ligacao=lig)  # fmt: skip
    registar("angariacao.relatorio_ligacao_criada", modulo=MODULO, objeto=cmi, request=request,
             dados={"ligacao": lig.pk, "seccoes": lig.seccoes, "nomes": nomes})  # fmt: skip
    return lig


def ligacao_json(lig: LigacaoRelatorio, hoje=None) -> dict:
    hoje = hoje or timezone.localdate()
    return {
        "id": lig.pk, "url": url_ligacao(lig), "de": lig.de, "seccoes": lig.seccoes, "nomes": lig.nomes,
        "mensagem": lig.mensagem, "apresentacao": lig.apresentacao, "ativa": lig.ativa,
        "disponivel": lig.disponivel(hoje),
        "acessos": lig.acessos, "ultimo_acesso": lig.ultimo_acesso, "criado_em": lig.criado_em,
        "criado_por": lig.criado_por.nome if lig.criado_por_id else "",
        "desligada_em": lig.desligada_em,
        "valida_ate": lig.angariacao.data_fim_vigente,
    }  # fmt: skip


def historico_json(h: RelatorioEnviado) -> dict:
    envios = [
        {"referencia": e.referencia, "estado": d.get_estado_display(), "estado_chave": d.estado, "nome": d.nome}
        for e in h.envios.all() for d in e.destinatarios.all()
    ]  # fmt: skip
    return {
        "id": h.pk, "forma": h.forma, "forma_nome": h.get_forma_display(), "de": h.de, "ate": h.ate,
        "seccoes": h.seccoes, "nomes": h.nomes, "apresentacao": h.apresentacao,
        "destinatarios": h.destinatarios, "criado_em": h.criado_em,
        "criado_por": h.criado_por.nome if h.criado_por_id else "", "ligacao": h.ligacao_id, "envios": envios,
    }  # fmt: skip


def proprietarios_com_email(cmi):
    return [
        {"id": i.entidade_id, "nome": i.entidade.nome_completo, "email": i.entidade.email}
        for i in cmi.intervenientes.select_related("entidade").order_by("ordem", "id")
        if i.entidade.email
    ]


def enviar_email(cmi: Angariacao, u, v: dict, request=None) -> dict:
    """Cria a ligação, o registo no histórico e um envio por proprietário; depois envia. Devolve o resumo."""
    from apps.comunicacao import fornecedor as forn
    from apps.comunicacao.models import Envio, Remetente
    from apps.comunicacao.servicos import Conflito, enviar, excessos, preparar

    validos = {p["id"]: p for p in proprietarios_com_email(cmi)}
    ids = list(dict.fromkeys(v["destinatarios"]))
    fora = [x for x in ids if x not in validos]
    if fora:
        raise serializers.ValidationError({"destinatarios": "Escolha só proprietários deste contrato com email."})
    r = Remetente.objects.filter(pk=v["remetente"]).first()
    if r is None or not r.pode_usar(u):
        raise serializers.ValidationError({"remetente": "Não está autorizado a usar este remetente."})
    if forn.modo() == "brevo" and r.verificacao != Remetente.Verificacao.VERIFICADO:
        raise serializers.ValidationError({"remetente": "O remetente ainda não foi confirmado pelo Brevo."})
    if "{ligacao}" not in v["texto"]:
        raise serializers.ValidationError({"texto": "O texto tem de ter {ligacao}, onde entra a ligação."})
    internos, externos = excessos(u, len(ids), creditos=forn.fornecedor().creditos())
    if internos or externos:
        raise Conflito("Este envio ultrapassa um limite de emails. Peça autorização no módulo Comunicação ou tente "
                       "mais tarde.", "limite", excessos=internos + externos)  # fmt: skip

    with transaction.atomic():
        lig = LigacaoRelatorio.objects.create(
            angariacao=cmi, codigo=secrets.token_urlsafe(32), de=v.get("de"), seccoes=v["seccoes"],
            nomes=v["nomes"], mensagem=v.get("mensagem", ""), apresentacao=v.get("apresentacao") or {}, criado_por=u,
        )  # fmt: skip
        hist = registar_historico(
            cmi, u, RelatorioEnviado.Forma.EMAIL, de=v["de_efetivo"], ate=v["ate_efetivo"], seccoes=v["seccoes"],
            nomes=v["nomes"], mensagem=v.get("mensagem", ""), apresentacao=v.get("apresentacao"), ligacao=lig,
            destinatarios=", ".join(f"{validos[x]['nome']} <{validos[x]['email']}>" for x in ids),
        )  # fmt: skip
        corpo = (
            v["texto"].replace("{mensagem}", v.get("mensagem", "").strip()).replace("{ligacao}", url_ligacao(lig))
            .replace("{consultor}", u.nome)
        )  # fmt: skip
        corpo = re.sub(r"\n{3,}", "\n\n", corpo)
        envios = []
        for x in ids:
            e = Envio.objects.create(
                tipo=Envio.Tipo.INDIVIDUAL, entidade_id=x, remetente=r, assunto=v["assunto"], corpo=corpo,
                responsavel=u, criado_por=u, atualizado_por=u, relatorio=hist,
            )  # fmt: skip
            preparar(e, u)
            envios.append(e.pk)
        registar("angariacao.relatorio_email", modulo=MODULO, objeto=cmi, request=request,
                 dados={"destinatarios": len(ids), "ligacao": lig.pk, "seccoes": v["seccoes"]})  # fmt: skip
    erros = []
    for pk in envios:
        try:
            enviar(pk, u, confirmar_n=1, request=request)
        except Conflito as e:
            erros.append(e.mensagem)
        except serializers.ValidationError as e:
            erros.append(str(e.detail))
    hist.refresh_from_db()
    return {"historico": historico_json(hist), "ligacao": ligacao_json(lig), "erros": erros}


def pdf_anexo(hist: RelatorioEnviado) -> tuple[str, bytes]:
    """O PDF do relatório enviado por email (gerado no momento do envio, com o período guardado)."""
    from apps.relatorios.relatorio_proprietario import dados, gerar

    rel = dados(hist.angariacao, hist.de, hist.ate, hist.seccoes, hist.mensagem, anonimo=hist.nomes == "anonimo",
                apresentacao=hist.apresentacao or None)  # fmt: skip
    return f"relatorio-{hist.angariacao.referencia}-{hist.ate:%Y%m%d}.pdf", gerar(rel)
