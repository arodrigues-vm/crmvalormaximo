from django.utils import timezone

from apps.configuracao.models import ValorLista
from apps.core.auditoria import registar

from .models import Interesse, Visita

ESTADOS_COM_INTERESSE = ("agendada", "confirmada", "realizada")


def valor_por_categoria(chave: str, categoria: str):
    return (
        ValorLista.objects.filter(lista__chave=chave, categoria=categoria, ativo=True).order_by("ordem", "id").first()
    )


def valor_por_nome(chave: str, nome: str):
    return ValorLista.objects.filter(lista__chave=chave, nome=nome, ativo=True).first()


def categoria_origem(v) -> str | None:
    return v.categoria if v is not None else None


def derivar_responsaveis(d: dict, instancia=None) -> dict:
    """D-46/D-77 (visitas, propostas e transações): quem responde pelo imóvel e pelo cliente.

    - Imóvel registado: o responsável vem da ficha do imóvel (Equipa se a angariação é própria; senão, o agente).
      O cliente pode ser da **Equipa** (escolhe-se em Entidades; o responsável vem da ficha da entidade), da
      **Rede** ou **Externo** (só o nome, em texto, e o responsável escolhe-se nos agentes dessa categoria).
    - Imóvel não registado: diz-se se é da **Rede** ou **Externo** e o responsável escolhe-se nos agentes dessa
      categoria; o cliente é sempre da Equipa.

    Numa edição só se recalcula o que muda (os registos antigos ficam como estavam)."""
    from rest_framework import serializers

    from apps.agentes.models import validar_categoria_agente

    val = lambda c: d.get(c, getattr(instancia, c, None))  # noqa: E731
    mudou = lambda c: instancia is None or (c in d and d[c] != getattr(instancia, c))  # noqa: E731
    imovel = val("imovel")
    erros = {}

    # Imóvel ----------------------------------------------------------------------------------------------
    if imovel is not None:
        d["imovel_origem"] = None
        if mudou("imovel") or not (val("consultor_imovel") or val("agente_imovel")):
            if imovel.angariacao_propria:
                d["consultor_imovel"], d["agente_imovel"] = imovel.responsavel, None
            elif imovel.agente_responsavel_id:
                d["consultor_imovel"], d["agente_imovel"] = None, imovel.agente_responsavel
            else:
                erros["imovel"] = "Este imóvel não tem responsável. Indique-o na ficha do imóvel."
        else:
            d.pop("agente_imovel", None)  # vem da ficha do imóvel; não se escolhe à mão
        cat_cliente = categoria_origem(val("cliente_origem")) or "equipa"
    else:
        d["consultor_imovel"] = None
        cat_imovel = categoria_origem(val("imovel_origem"))
        novo = any(mudou(c) for c in ("imovel", "imovel_origem", "agente_imovel"))
        if cat_imovel not in ("rede", "externa"):
            if novo:
                erros["imovel_origem"] = "Indique a angariação (Rede ou Externa)."
        elif not val("agente_imovel"):
            erros["agente_imovel"] = "Indique o responsável pelo imóvel (registado em Agentes)."
        elif novo:
            try:
                validar_categoria_agente(val("agente_imovel"), cat_imovel, "agente_imovel")
            except serializers.ValidationError as e:
                erros.update(e.detail)
        d["cliente_origem"] = None  # com o imóvel de fora, o cliente é sempre da Equipa
        cat_cliente = "equipa"

    # Cliente ---------------------------------------------------------------------------------------------
    if cat_cliente == "equipa":
        entidade = val("entidade")
        d["cliente_nome"] = ""
        if entidade is None:
            erros["entidade"] = "Escolha o cliente."
        elif (
            mudou("entidade") or mudou("cliente_origem") or not (val("consultor_comprador") or val("agente_comprador"))
        ):
            d["consultor_comprador"], d["agente_comprador"] = entidade.responsavel, None
        else:
            d.pop("agente_comprador", None)  # vem da ficha da entidade
    else:
        d["entidade"], d["consultor_comprador"] = None, None
        if not (val("cliente_nome") or "").strip():
            erros["cliente_nome"] = "Escreva o nome do cliente."
        if not val("agente_comprador"):
            erros["agente_comprador"] = "Indique o responsável pelo cliente (registado em Agentes)."
        elif any(mudou(c) for c in ("cliente_origem", "agente_comprador")):
            try:
                validar_categoria_agente(val("agente_comprador"), cat_cliente, "agente_comprador")
            except serializers.ValidationError as e:
                erros.update(e.detail)
    if erros:
        raise serializers.ValidationError(erros)
    return d


def nome_responsavel(consultor, agente) -> str | None:
    from apps.agentes.models import nome_agente

    return consultor.nome if consultor else nome_agente(agente)


def cliente_da_agencia(visita: Visita) -> bool:
    """O comprador é acompanhado por nós quando tem ficha em Entidades e é da nossa Equipa (ou, em registos
    antigos, o seu agente pertence a uma agência de categoria «Própria»). Clientes da Rede ou externos não geram
    interesses automáticos (D-37, D-77)."""
    if visita.entidade_id is None:
        return False  # D-77: cliente da Rede ou externo (só o nome) — não há interesse a registar
    if visita.consultor_comprador_id:
        return True  # cliente acompanhado por um membro da nossa Equipa (D-46)
    a = visita.agente_comprador
    if a is None:
        return False
    return bool(a.agencia_id and a.agencia.tipo and a.agencia.tipo.categoria == "propria")


def atualizar_interesse(visita: Visita, utilizador, request=None) -> Interesse | None:
    """Cria (se não existir) o interesse do cliente no imóvel e atualiza a data da última visita
    realizada. Visitas canceladas ou faltas não criam interesse."""
    if visita.imovel_id is None or not cliente_da_agencia(visita):
        return None
    categoria = visita.estado.categoria if visita.estado else "agendada"
    interesse = Interesse.objects.ativos().filter(entidade=visita.entidade, imovel=visita.imovel).first()
    if interesse is None:
        if categoria not in ESTADOS_COM_INTERESSE:
            return None
        interesse = Interesse.objects.create(
            entidade=visita.entidade,
            imovel=visita.imovel,
            origem=valor_por_nome("origens_interesse", "Visita"),
            estado=valor_por_categoria("estados_interesse", "ativo"),
            responsavel=visita.responsavel,
            criado_por=utilizador,
            atualizado_por=utilizador,
        )
        registar(
            "interesse.criado", modulo="visitas", objeto=interesse, request=request,
            descricao=f"Criado a partir da visita {visita.referencia}",
        )  # fmt: skip
    ultima = (
        Visita.objects.ativos()
        .filter(entidade=visita.entidade, imovel=visita.imovel, estado__categoria="realizada")
        .order_by("-data")
        .values_list("data", flat=True)
        .first()
    )
    if ultima != interesse.ultima_visita:
        Interesse.objects.filter(pk=interesse.pk).update(ultima_visita=ultima, atualizado_em=timezone.now())
    return interesse


def aplicar_mantem_interesse(visita: Visita, interesse: Interesse, utilizador, request=None):
    """D-89: «Mantém interesse?» na visita realizada atualiza o interesse: «Não» → «Desistiu»; «Sim» → volta a
    «Ativo» se estava «Desistiu». Fica no histórico do interesse e na auditoria."""
    sim = (visita.mantem_interesse.nome or "").strip().lower() == "sim"
    desistiu = valor_por_nome("estados_interesse", "Desistiu") or (
        ValorLista.objects.filter(lista__chave="estados_interesse", categoria="inativo", ativo=True)
        .order_by("ordem", "id")
        .first()
    )
    ativo = valor_por_nome("estados_interesse", "Ativo") or valor_por_categoria("estados_interesse", "ativo")
    atual = interesse.estado
    if sim:
        novo = ativo if desistiu and atual and atual.pk == desistiu.pk else None
    else:
        novo = desistiu if atual is None or atual.categoria != "inativo" else None
    if novo is None or (atual and novo.pk == atual.pk):
        return
    interesse.estado = novo
    interesse.atualizado_por = utilizador
    interesse.save()
    registar(
        "interesse.alterado", modulo="visitas", objeto=interesse, request=request,
        descricao=f"Estado «{atual.nome if atual else '—'}» → «{novo.nome}» (visita {visita.referencia}: "
        f"mantém interesse = {visita.mantem_interesse.nome})",
    )  # fmt: skip


def registar_visitou_imovel_contacto(visita: Visita, utilizador, request=None):
    """D-89: visita realizada → na entidade, «Visitou o imóvel de contacto» = Sim (se o imóvel visitado é o de
    contacto) ou, sem imóvel de contacto, este passa a sê-lo. Se o imóvel de contacto é outro, nada muda."""
    e = visita.entidade
    if e is None or visita.imovel_id is None:
        return
    if e.imovel_contacto_id not in (None, visita.imovel_id):
        return
    if e.imovel_contacto_id == visita.imovel_id and e.visitou_imovel_contacto is True:
        return
    antes = (e.imovel_contacto_id, e.visitou_imovel_contacto)
    e.imovel_contacto_id = visita.imovel_id
    e.visitou_imovel_contacto = True
    e.motivo_nao_visitou = ""
    e.atualizado_por = utilizador
    e.save()
    registar(
        "entidade.alterado", modulo="entidades", objeto=e, request=request,
        dados={"imovel_contacto_id": [antes[0], visita.imovel_id], "visitou_imovel_contacto": [antes[1], True]},
        descricao=f"Atualizado pela visita realizada {visita.referencia}",
    )  # fmt: skip
