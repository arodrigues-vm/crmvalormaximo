"""F5-05 (Cap. 32): direitos dos titulares e conservação.

- **Exportar os dados pessoais** de uma entidade (direito de acesso e portabilidade): ficheiro JSON com a ficha e tudo
  o que a ela se liga. Auditado.
- **Anonimizar** uma entidade: só com o parâmetro `rgpd_anonimizacao_ativa` ligado (depois da validação jurídica),
  confirmação expressa e **sem** obrigações de conservação (participa em transações, propostas ou CMI → recusado).
  Nada é apagado em cascata: a entidade fica (os registos ligados continuam coerentes) mas sem dados pessoais; os
  telefones, as relações e o histórico de alterações da entidade são apagados; os resumos dos contactos ficam
  «[anonimizado]».
- **Regras de conservação**: categorias fixas, prazos vazios; relatório do que passou o prazo, sem apagar nada.
"""

from datetime import timedelta

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone
from rest_framework import serializers

ANON = "[anonimizado]"

CATEGORIAS = [
    ("contactos_sem_negocio", "Contactos sem negócio",
     "Entidades sem oportunidades, procuras, visitas, propostas, transações, CMI nem imóveis, sem contactos "
     "registados no prazo."),
    ("marketing", "Contactos só de marketing",
     "Entidades inscritas em marketing sem consentimento concedido e sem alterações no prazo."),
    ("cmi", "Contratos de mediação (CMI) terminados", "CMI concluídos ou cancelados há mais do que o prazo."),
    ("transacoes", "Transações", "Transações sem alterações há mais do que o prazo."),
    ("auditoria", "Registos de auditoria", "Registos da auditoria mais antigos do que o prazo."),
    ("importacao", "Dados brutos das importações",
     "Lotes de importação concluídos ou cancelados que ainda guardam os dados do ficheiro."),
]  # fmt: skip


def semear_regras(**kwargs):
    from .models import RegraConservacao

    for i, (chave, nome, descricao) in enumerate(CATEGORIAS):
        RegraConservacao.objects.get_or_create(chave=chave, defaults={"nome": nome, "descricao": descricao, "ordem": i})


# Exportação -------------------------------------------------------------------------------------------------------


def _ct(modelo):
    return ContentType.objects.get_for_model(modelo)


def exportar(e, request) -> dict:
    """Todos os dados ligados à entidade (para lhe entregar uma cópia)."""
    from apps.agenda.models import Compromisso
    from apps.angariacoes.models import Interveniente
    from apps.apoio_angariacao.models import RegistoContacto
    from apps.comunicacao.models import Destinatario
    from apps.core.models import Interacao
    from apps.entidades.models import RelacaoEntidade
    from apps.entidades.serializers import EntidadeSerializer
    from apps.marketing_entidades.models import Inscricao
    from apps.propostas.models import Participante
    from apps.transacoes.models import ParticipanteTransacao

    ficha = EntidadeSerializer(e, context={"request": request}).data
    for k in ("acoes", "quem_recomendou_dados", "imovel_contacto_dados", "confirmar_duplicado"):
        ficha.pop(k, None)
    ref = lambda qs, *campos: [{c: str(getattr(o, c)) if getattr(o, c) is not None else None for c in campos}  # noqa: E731
                               for o in qs]  # fmt: skip
    relacoes = [{"tipo": r.tipo.nome if r.tipo_id else "", "com": r.destino.nome_completo}
                for r in RelacaoEntidade.objects.filter(origem=e).select_related("tipo", "destino")]  # fmt: skip
    relacoes += [{"tipo": (r.tipo.nome_inverso or r.tipo.nome) if r.tipo_id else "", "com": r.origem.nome_completo}
                 for r in RelacaoEntidade.objects.filter(destino=e).select_related("tipo", "origem")]  # fmt: skip
    consentimento = [
        {"quando": h.history_date.isoformat(), "consentimento": h.consentimento_marketing,
         "desde": str(h.consentimento_marketing_em or ""), "oposicao": h.oposicao_marketing}
        for h in e.historico.order_by("history_date")
    ]  # fmt: skip
    return {
        "gerado_em": timezone.now().isoformat(),
        "responsavel_pelo_tratamento": "Valor Máximo (CRM)",
        "entidade": ficha,
        "historico_consentimento_marketing": consentimento,
        "relacoes": relacoes,
        "imoveis_como_proprietario": ref(
            [p.imovel for p in e.propriedades.select_related("imovel")], "referencia", "localidade"
        ),  # fmt: skip
        "oportunidades": ref(e.oportunidades.ativos(), "referencia", "criado_em", "estado"),
        "procuras": ref(e.procuras.ativos(), "referencia", "criado_em", "estado"),
        "visitas": ref(e.visitas.ativos(), "referencia", "data", "estado"),
        "interesses": ref(e.interesses.ativos(), "referencia", "estado"),
        "propostas": ref(e.propostas.ativos(), "referencia", "estado"),
        "participacoes_em_propostas": ref([p.proposta for p in Participante.objects.filter(entidade=e)], "referencia"),
        "transacoes": ref(e.transacoes.ativos(), "referencia", "estado"),
        "participacoes_em_transacoes": ref(
            [p.transacao for p in ParticipanteTransacao.objects.filter(entidade=e)], "referencia"
        ),  # fmt: skip
        "intervencoes_em_cmi": ref([i.angariacao for i in Interveniente.objects.filter(entidade=e)], "referencia"),
        "compromissos": ref(Compromisso.objects.filter(entidade=e), "titulo", "inicio"),
        "contactos_registados": [
            {"quando": i.momento.isoformat(), "tipo": i.tipo.nome if i.tipo_id else "", "resumo": i.resumo}
            for i in Interacao.objects.filter(tipo_conteudo=_ct(type(e)), objeto_id=e.pk).select_related("tipo")
        ],  # fmt: skip
        "contactos_de_angariacao": ref(RegistoContacto.objects.filter(entidade=e), "referencia", "resultado", "nota"),
        "inscricoes_marketing": ref(Inscricao.objects.filter(entidade=e), "plano", "estado"),
        "emails_recebidos": ref(Destinatario.objects.filter(entidade=e).select_related("envio"), "envio", "estado"),
    }


# Anonimização -----------------------------------------------------------------------------------------------------


def dependencias(e) -> dict:
    """O que impede a anonimização (obrigação de conservar) e o que fica ligado (sem dados pessoais)."""
    from apps.angariacoes.models import Interveniente
    from apps.propostas.models import Participante
    from apps.transacoes.models import ParticipanteTransacao

    bloqueios = {
        "Transações": e.transacoes.ativos().count() + ParticipanteTransacao.objects.filter(entidade=e).count(),
        "Propostas": e.propostas.ativos().count() + Participante.objects.filter(entidade=e).count(),
        "Contratos de mediação (CMI)": Interveniente.objects.filter(entidade=e).count(),
    }
    ligados = {
        "Imóveis (como proprietário)": e.propriedades.count(),
        "Oportunidades": e.oportunidades.ativos().count(),
        "Procuras": e.procuras.ativos().count(),
        "Visitas": e.visitas.ativos().count(),
        "Seguimento de compradores": e.interesses.ativos().count(),
    }
    return {"bloqueios": {k: n for k, n in bloqueios.items() if n},
            "ligados": {k: n for k, n in ligados.items() if n}}  # fmt: skip


CAMPOS_PESSOAIS = [
    "apelido", "nif", "email", "nacionalidade", "documento_identificacao", "naturalidade_freguesia",
    "naturalidade_concelho", "empresa", "cargo", "observacoes_pessoais", "rua", "numero_policia", "complemento",
    "codigo_postal", "localidade", "motivo_nao_visitou", "observacoes",
]  # fmt: skip


def anonimizar(e, u, confirmacao: str, request=None):
    from apps.apoio_angariacao.models import RegistoContacto
    from apps.configuracao.models import parametro
    from apps.core.auditoria import registar
    from apps.core.models import Interacao, RegistoAuditoria
    from apps.entidades.models import Entidade, RelacaoEntidade, TelefoneEntidade

    if not parametro("rgpd_anonimizacao_ativa"):
        raise serializers.ValidationError({"detail": "A anonimização está desligada até haver validação jurídica "
                                           "(Configurações → Parâmetros)."})  # fmt: skip
    if (confirmacao or "").strip().upper() != e.referencia:
        raise serializers.ValidationError({"confirmacao": f"Escreva {e.referencia} para confirmar."})
    deps = dependencias(e)
    if deps["bloqueios"]:
        lista = ", ".join(f"{k} ({n})" for k, n in deps["bloqueios"].items())
        raise serializers.ValidationError({"detail": f"Não se pode anonimizar: há obrigação de conservar ({lista})."})
    with transaction.atomic():
        e = Entidade.objects.select_for_update().get(pk=e.pk)
        e.nome = "Anonimizado"
        for c in CAMPOS_PESSOAIS:
            setattr(e, c, "")
        e.apelido = e.referencia
        e.data_nascimento = None
        e.estado_civil = e.regime_casamento = e.forma_tratamento = e.freguesia = None
        e.quem_recomendou = e.imovel_contacto = None
        e.campos_personalizados = {}
        e.consentimento_marketing = Entidade.Consentimento.DESCONHECIDO
        e.consentimento_marketing_em = None
        e.oposicao_marketing = True  # nunca mais contactar para marketing
        e.atualizado_por = u
        e.save()
        TelefoneEntidade.objects.filter(entidade=e).delete()
        RelacaoEntidade.objects.filter(Q(origem=e) | Q(destino=e)).delete()
        Interacao.objects.filter(tipo_conteudo=_ct(Entidade), objeto_id=e.pk).update(resumo=ANON)
        RegistoContacto.objects.filter(entidade=e).update(nota="", causa="")
        # O histórico de alterações e as descrições da auditoria guardavam os dados pessoais: ficam sem eles.
        e.historico.all().delete()
        TelefoneEntidade.historico.model.objects.filter(entidade_id=e.pk).delete()
        RelacaoEntidade.historico.model.objects.filter(Q(origem_id=e.pk) | Q(destino_id=e.pk)).delete()
        RegistoAuditoria.objects.filter(objeto_tipo="entidades.entidade", objeto_id=str(e.pk)).update(
            descricao=ANON, dados={})  # fmt: skip
        registar("entidade.anonimizada", modulo="entidades", objeto=e, request=request, utilizador=u,
                 descricao=e.referencia, dados={"ligados": deps["ligados"]})  # fmt: skip
    return e


# Conservação ------------------------------------------------------------------------------------------------------


def _candidatos(chave: str, limite):
    from apps.angariacoes.models import Angariacao
    from apps.core.models import Interacao, RegistoAuditoria
    from apps.entidades.models import Entidade
    from apps.importacao.models import Lote
    from apps.transacoes.models import Transacao

    if chave == "contactos_sem_negocio":
        recentes = Interacao.objects.filter(tipo_conteudo=_ct(Entidade), objeto_id=OuterRef("pk"), momento__gte=limite)
        qs = Entidade.objects.ativos().filter(criado_em__lt=limite, oportunidades__isnull=True, procuras__isnull=True,
                                              visitas__isnull=True, propostas__isnull=True, transacoes__isnull=True,
                                              propriedades__isnull=True, interesses__isnull=True)  # fmt: skip
        return qs.exclude(Exists(recentes)).exclude(nome="Anonimizado").distinct()
    if chave == "marketing":
        return (Entidade.objects.ativos().filter(inscricoes_marketing__isnull=False, atualizado_em__lt=limite)
                .exclude(consentimento_marketing=Entidade.Consentimento.CONCEDIDO).distinct())  # fmt: skip
    if chave == "cmi":
        return Angariacao.objects.ativos().filter(
            situacao__in=[Angariacao.Situacao.CONCLUIDA, Angariacao.Situacao.CANCELADA], atualizado_em__lt=limite
        )
    if chave == "transacoes":
        return Transacao.objects.ativos().filter(atualizado_em__lt=limite)
    if chave == "auditoria":
        return RegistoAuditoria.objects.filter(momento__lt=limite)
    if chave == "importacao":
        return Lote.objects.filter(estado__in=[Lote.Estado.CONCLUIDO, Lote.Estado.CANCELADO],
                                   dados_limpos_em__isnull=True, atualizado_em__lt=limite)  # fmt: skip
    return None


def relatorio(hoje=None) -> list[dict]:
    """Para cada regra ativa com prazo: quantos registos passaram o prazo (e alguns exemplos). Não apaga nada."""
    from .models import RegraConservacao

    agora = timezone.now()
    saida = []
    for r in RegraConservacao.objects.all():
        linha = {"chave": r.chave, "nome": r.nome, "ativa": r.ativa, "prazo_meses": r.prazo_meses, "total": None,
                 "exemplos": []}  # fmt: skip
        if r.ativa and r.prazo_meses:
            qs = _candidatos(r.chave, agora - timedelta(days=round(r.prazo_meses * 30.44)))
            if qs is not None:
                linha["total"] = qs.count()
                linha["exemplos"] = [getattr(o, "referencia", None) or str(o.pk) for o in qs[:10]]
        saida.append(linha)
    return saida
