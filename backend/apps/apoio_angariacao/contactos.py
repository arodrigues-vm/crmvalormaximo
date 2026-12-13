"""«Contactar» (Fase B, D-60): guião preenchido com os dados reais, sugestão de guião e registo estruturado.

Regras (no servidor):
- Cada contacto é uma Interação no diário (da oportunidade ou da entidade) + um RegistoContacto com o guião e a
  **versão** usada (D-60 k), o resultado, as objeções e o próximo passo.
- Técnica «não recomendada»: só com confirmação expressa (D-60 h), auditada.
- «Reunião marcada» exige data/hora futura e cria o compromisso na Agenda; o estado da oportunidade **não muda
  sozinho**: devolve-se uma sugestão para o consultor confirmar (D-60 g).
- Próximo contacto cria uma Tarefa ligada ao registo. Com oposição a marketing, só se o contacto foi pedido pelo
  cliente.
"""

from decimal import Decimal

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import serializers

from apps.configuracao.models import ValorLista
from apps.contas.models import Operacao
from apps.contas.permissoes import pode, pode_no_registo
from apps.core.auditoria import registar
from apps.core.models import Interacao

from .lembretes import sincronizar_confirmacao
from .models import Guiao, RegistoContacto, SugestaoGuiao

NAO_RECOMENDADO = "nao_recomendado"


def _agencia_propria():
    from apps.agentes.models import Agencia

    return Agencia.objects.ativos().filter(tipo__categoria="propria").order_by("pk").first()


def _euros(v):
    if v is None:
        return ""
    return f"{Decimal(v):,.0f} €".replace(",", " ")


def valores(u, entidade, oportunidade=None) -> dict:
    """Campos variáveis dos guiões ({proprietario}, {zona}…), com os dados reais. Os que faltam ficam de fora (o
    ecrã mostra-os como [campo] para não sair uma carta incompleta sem se notar)."""
    im = oportunidade.imovel if oportunidade and oportunidade.imovel_id else None
    singular = entidade.tipo_pessoa == entidade.TipoPessoa.SINGULAR
    tipologia = (im.tipologia if im and im.tipologia_id else None) or (
        oportunidade.tipologia if oportunidade and oportunidade.tipologia_id else None)  # fmt: skip
    zona = ""
    if im:
        zona = im.zona_comercial.nome if im.zona_comercial_id else (im.localidade or "")
    if not zona and oportunidade:
        zona = oportunidade.localidade
    preco = oportunidade.preco_pretendido if oportunidade and oportunidade.preco_pretendido is not None else (
        im.preco if im else None)  # fmt: skip
    ag = _agencia_propria()
    brutos = {
        "proprietario": entidade.nome if singular else entidade.nome_completo,
        "tratamento": entidade.forma_tratamento.nome if singular and entidade.forma_tratamento_id else "",
        # D-79: «masculino»/«feminino» (categoria da forma de tratamento) para «o senhor»/«a senhora» nos textos.
        "genero": entidade.forma_tratamento.categoria if singular and entidade.forma_tratamento_id else "",
        "tipologia": tipologia.nome if tipologia else "",
        "zona": zona,
        "urbanizacao": im.localizacao_descritiva if im else "",
        "preco": _euros(preco),
        "meuNome": u.nome,
        "telefone": u.telefone,
        "agencia": ag.nome if ag else "",
        "ami": ag.licenca_ami if ag else "",
    }
    return {k: v for k, v in brutos.items() if v}


def ultimo_registo(entidade, oportunidade=None):
    qs = RegistoContacto.objects.ativos().filter(interacao__anulada_em__isnull=True)
    qs = qs.filter(oportunidade=oportunidade) if oportunidade else qs.filter(entidade=entidade)
    return qs.select_related("resultado").order_by("-interacao__momento", "-id").first()


def sugeridos(oportunidade=None, ultimo=None, com_comprador=False) -> list[int]:
    """Guiões sugeridos pela tabela configurável; nunca os «não recomendados». As linhas «com comprador» só contam
    (e pesam mais) quando se contacta a partir da lista de proprietários de uma Procura (Fase D)."""
    estado = oportunidade.estado_id if oportunidade else None
    resultado = ultimo.resultado_id if ultimo else None
    qs = SugestaoGuiao.objects.filter(ativo=True, guiao__ativo=True, guiao__eliminado_em__isnull=True)
    qs = qs.exclude(guiao__origem__categoria=NAO_RECOMENDADO)
    qs = qs.filter(Q(estado__isnull=True) | Q(estado_id=estado)).filter(
        Q(ultimo_resultado__isnull=True) | Q(ultimo_resultado_id=resultado))  # fmt: skip
    if not com_comprador:
        qs = qs.filter(com_comprador=False)

    # O último resultado pesa mais do que o estado (ex.: depois de uma recusa, o «segundo telefonema»).
    def peso(s):
        return (-4 * s.com_comprador - 2 * (s.ultimo_resultado_id is not None) - (s.estado_id is not None), s.ordem)

    pontuados = sorted(qs, key=peso)
    vistos, saida = set(), []
    for s in pontuados:
        if s.guiao_id not in vistos:
            vistos.add(s.guiao_id)
            saida.append(s.guiao_id)
    return saida


def _pode_registar(u, entidade, oportunidade):
    if not pode(u, "apoio-angariacao", Operacao.CONSULTAR):
        return False
    if oportunidade is not None:
        return pode_no_registo(u, "oportunidades", Operacao.EDITAR, oportunidade, campo_partilhas="partilhada_com")
    return pode_no_registo(u, "entidades", Operacao.EDITAR, entidade, campo_partilhas="partilhada_com")


def _valor_categoria(lista, categoria):
    return ValorLista.objects.filter(lista__chave=lista, categoria=categoria, ativo=True).order_by("ordem").first()


def _sugestao_estado(op):
    """Depois de «reunião marcada»: o estado seguinte em curso (ex.: Contacto → Pré-angariação), para confirmar."""
    if op is None or op.estado_id is None or op.estado.categoria != "aberta":
        return None
    seguinte = (ValorLista.objects.filter(lista__chave="estados_oportunidade", ativo=True, categoria="aberta")
                .filter(Q(ordem__gt=op.estado.ordem) | Q(ordem=op.estado.ordem, pk__gt=op.estado_id))
                .order_by("ordem", "pk").first())  # fmt: skip
    return {"id": seguinte.pk, "nome": seguinte.nome} if seguinte else None


def registar_contacto(u, d, request=None):
    """Regista o contacto (atómico). `d` vem validado do serializer. Devolve (registo, sugestão de estado)."""
    from apps.agenda.models import Compromisso
    from apps.tarefas.models import Tarefa
    from apps.tarefas.servicos import valor_categoria

    op, e = d.get("oportunidade"), d["entidade"]
    if not _pode_registar(u, e, op):
        raise serializers.ValidationError({"detail": "Não tem permissão para registar contactos neste registo."})
    g: Guiao | None = d.get("guiao")
    nao_rec = bool(g and g.origem_id and g.origem.categoria == NAO_RECOMENDADO)
    if nao_rec and not d.get("confirmar_nao_recomendado"):
        raise serializers.ValidationError({
            "guiao": "Este guião é «não recomendado». Confirme que decidiu usá-lo neste caso.",
            "codigo": "confirmar_nao_recomendado",
        })  # fmt: skip
    resultado = d["resultado"]
    agora = timezone.now()
    if resultado.categoria == "reuniao_marcada":
        if not d.get("reuniao_em") or d["reuniao_em"] <= agora:
            raise serializers.ValidationError({"reuniao_em": "Indique a data e a hora da reunião (no futuro)."})
    prox = d.get("proximo_contacto")
    if prox and prox < timezone.localdate():
        raise serializers.ValidationError({"proximo_contacto": "A data do próximo contacto já passou."})
    if prox and e.oposicao_marketing and not d.get("pedido_pelo_cliente"):
        raise serializers.ValidationError({"proximo_contacto": "A entidade opôs-se a contactos de marketing: só "
                                           "marque um próximo contacto se foi o cliente a pedir."})  # fmt: skip
    nomes_obj = [o.objecao[:60] for o in d.get("objecoes", [])]
    resumo = "; ".join(x for x in [
        f"Resultado: {resultado.nome}",
        f"Guião: {g.titulo} (versão {g.versao})" if g else "",
        f"Objeções: {', '.join(nomes_obj)}" if nomes_obj else "",
        f"Causa: {d['causa']}" if d.get("causa") else "",
        f"Reunião: {timezone.localtime(d['reuniao_em']):%d/%m/%Y %H:%M}" if d.get("reuniao_em") else "",
        f"Próximo contacto: {prox:%d/%m/%Y}" if prox else "",
        d.get("nota", ""),
    ] if x)  # fmt: skip
    alvo = op or e
    nome = e.nome_completo
    dono = (op.responsavel if op else e.responsavel) if (op or e).responsavel.is_active else u
    with transaction.atomic():
        i = Interacao.objects.create(tipo_conteudo=ContentType.objects.get_for_model(alvo), objeto_id=alvo.pk,
                                     tipo=d["canal"], momento=d.get("momento") or agora, resumo=resumo[:4000],
                                     criado_por=u)  # fmt: skip
        r = RegistoContacto.objects.create(
            interacao=i, oportunidade=op, entidade=e, guiao=g, guiao_versao=g.versao if g else None,
            nao_recomendado_confirmado=nao_rec, resultado=resultado, causa=d.get("causa", ""),
            reuniao_em=d.get("reuniao_em"), proximo_contacto=prox, nota=d.get("nota", ""), responsavel=u,
            criado_por=u, atualizado_por=u,
        )  # fmt: skip
        r.objecoes.set(d.get("objecoes", []))
        modulo = "oportunidades" if op else "entidades"
        if prox:
            r.tarefa = Tarefa.objects.create(
                titulo=f"Voltar a contactar {nome}"[:150], descricao=d.get("nota", ""), prazo=prox,
                categoria=valor_categoria("categorias_tarefa", "geral"),
                estado=valor_categoria("estados_tarefa", "aberta"), origem_modulo=modulo, origem_id=alvo.pk,
                responsavel=dono, criado_por=u, atualizado_por=u,
            )  # fmt: skip
        if resultado.categoria == "reuniao_marcada":
            tipo = (ValorLista.objects.filter(lista__chave="tipos_compromisso", nome="Avaliação de imóvel",
                                              ativo=True).first()
                    or ValorLista.objects.filter(lista__chave="tipos_compromisso", ativo=True).first())  # fmt: skip
            r.compromisso = Compromisso.objects.create(
                titulo=f"Reunião de angariação — {nome}"[:200], tipo=tipo, inicio=d["reuniao_em"],
                estado=_valor_categoria("estados_compromisso", "agendado"), entidade=e,
                imovel=op.imovel if op else None, responsavel=dono, criado_por=u, atualizado_por=u,
            )  # fmt: skip
            r.tarefa_confirmacao = sincronizar_confirmacao(
                None, nome=nome, inicio=d["reuniao_em"], origem_modulo=modulo, origem_id=alvo.pk, responsavel=dono,
                u=u)  # fmt: skip
        if r.tarefa_id or r.compromisso_id:
            r.save()
        registar("angariacao.contacto_registado", modulo="apoio-angariacao", objeto=r, request=request,
                 dados={"resultado": resultado.nome, "guiao": g.chave or g.pk if g else None,
                        "versao": r.guiao_versao, "nao_recomendado": nao_rec})  # fmt: skip
    sugestao = _sugestao_estado(op) if resultado.categoria == "reuniao_marcada" else None
    return r, sugestao


SUGESTOES_INICIAIS = [
    # (estado da oportunidade, último resultado, chave do guião[, com comprador])
    (None, None, "segunda", True),
    ("Contacto", None, "frio"),
    (None, "recusou", "segunda"),
    (None, "ligar_mais_tarde", "segunda"),
    ("Pré-angariação", None, "confirma"),
]


def semear_sugestoes():
    """Valores iniciais da tabela de sugestões (só se estiver vazia; depois muda-se no ecrã)."""
    if SugestaoGuiao.objects.exists():
        return
    for i, (estado, resultado, chave, *comprador) in enumerate(SUGESTOES_INICIAIS):
        g = Guiao.objects.filter(chave=chave).first()
        if g is None:
            continue
        SugestaoGuiao.objects.create(
            estado=ValorLista.objects.filter(lista__chave="estados_oportunidade", nome=estado).first()
            if estado else None,
            ultimo_resultado=_valor_categoria("resultados_contacto", resultado) if resultado else None,
            guiao=g, ordem=i, com_comprador=bool(comprador and comprador[0]),
        )  # fmt: skip
