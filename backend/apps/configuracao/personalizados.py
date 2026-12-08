"""Campos personalizados (D-44): validação dos valores, apresentação e relações entre módulos.

Os valores ficam em `RegistoBase.campos_personalizados` (JSON), por isso acrescentar, mudar o nome ou desativar
um campo nunca altera a base de dados. Tudo é validado aqui, no servidor; o ecrã nunca é fonte de verdade.
"""

import datetime
from decimal import Decimal, InvalidOperation

from django.apps import apps
from django.core.exceptions import ValidationError as ErroDjango
from django.core.validators import EmailValidator, URLValidator
from django.db.models import Q
from rest_framework import serializers

from apps.contas.models import Operacao
from apps.contas.permissoes import filtrar
from apps.core.validacao import normalizar_telefone

# ecrã → (modelo, módulo de permissões, nome, campos de pesquisa)
ECRAS = {
    "entidades": ("entidades.Entidade", "entidades", "Entidades", ["referencia", "nome", "apelido", "nif", "email"]),
    "imoveis": ("imoveis.Imovel", "imoveis", "Imóveis", ["referencia", "localidade", "rua", "artigo_matricial"]),
    "angariacoes": ("angariacoes.Angariacao", "angariacoes", "Angariações (CMI)", ["referencia", "numero_contrato"]),
    "oportunidades": (
        "oportunidades.Oportunidade",
        "oportunidades",
        "Oportunidades de Angariação",
        ["referencia", "localidade", "descricao_imovel"],
    ),
    "procuras": ("procuras.Procura", "procuras", "Procuras e Qualificação", ["referencia"]),
    "visitas": ("visitas.Visita", "visitas", "Visitas", ["referencia", "imovel_descricao_livre"]),
    "interesses": ("visitas.Interesse", "visitas", "Seguimento Compradores", ["referencia"]),
    "propostas": ("propostas.Proposta", "propostas", "Propostas", ["referencia", "imovel_descricao_livre"]),
    "transacoes": ("transacoes.Transacao", "transacoes", "Transações", ["referencia", "imovel_descricao"]),
    "comissoes": ("comissoes.Comissao", "faturacao", "Comissões", ["referencia"]),
    "documentos_consultor": (
        "faturacao.DocumentoConsultor",
        "faturacao",
        "Documentos de consultores",
        ["referencia", "numero"],
    ),
    "marketing_imoveis": (
        "marketing.PlanoMarketing",
        "marketing-imoveis",
        "Plano de Marketing de Imóveis",
        ["referencia"],
    ),
    "marketing_entidades": (
        "marketing_entidades.Inscricao",
        "marketing-entidades",
        "Marketing de Entidades (inscrições)",
        ["referencia"],
    ),
    "comunicacao": ("comunicacao.Envio", "comunicacao", "Comunicação (envios de email)", ["referencia", "assunto"]),
    "guioes": ("apoio_angariacao.Guiao", "apoio-angariacao", "Apoio à Angariação: guiões", ["referencia", "titulo"]),
    "objecoes": ("apoio_angariacao.Objecao", "apoio-angariacao", "Apoio à Angariação: objeções", ["referencia"]),
    "reunioes_angariacao": (
        "apoio_angariacao.ReuniaoAngariacao",
        "oportunidades",
        "Apoio à Angariação: reuniões",
        ["referencia"],
    ),
    "agenda": ("agenda.Compromisso", "agenda", "Agenda (compromissos)", ["referencia", "titulo"]),
    "tarefas": ("tarefas.Tarefa", "tarefas", "Tarefas (gerais e de pós-venda)", ["referencia", "titulo"]),
    "agentes": ("agentes.Agente", "agentes", "Agentes", ["referencia", "nome"]),
    "agencias": ("agentes.Agencia", "agencias", "Agências", ["referencia", "nome"]),
    "glossario": ("glossario.Termo", "glossario", "Glossário", ["referencia", "termo"]),
}

TIPOS_LISTA = {"lista", "lista_multipla"}
TIPOS_RELACAO = {"relacao", "relacao_multipla"}
TIPOS_TEXTO = {"texto", "texto_longo", "email", "url", "telefone"}
TIPOS_INTERVALO = {"inteiro", "decimal", "moeda", "data"}
# Tipos que podem servir de filtro nas listas (D-67). Ligações e calculados ficam de fora.
TIPOS_FILTRAVEIS = TIPOS_TEXTO | TIPOS_INTERVALO | TIPOS_LISTA | {"sim_nao"}
MAX_CAMPOS_POR_ECRA = 100


def modelo_do_ecra(ecra):
    return apps.get_model(ECRAS[ecra][0])


def _modelo_tem_campo(modelo, nome):
    try:
        modelo._meta.get_field(nome)
        return True
    except Exception:  # noqa: BLE001 — campo inexistente
        return False


def titulo_registo(obj) -> str:
    texto = str(obj)
    # Imóveis: a referência sozinha diz pouco; junta-se o tipo, a tipologia e a localidade.
    if hasattr(obj, "tipologia_id") and hasattr(obj, "localidade"):
        tipo = getattr(obj, "tipo", None) or getattr(obj, "tipo_imovel", None)  # Oportunidade: tipo_imovel
        partes = [getattr(tipo, "nome", None), getattr(obj.tipologia, "nome", None), obj.localidade]
        detalhe = " ".join(p for p in partes[:2] if p)
        texto = " · ".join(p for p in [detalhe, obj.localidade] if p) or texto
    ref = getattr(obj, "referencia", None)
    return texto if not ref or texto == ref else f"{ref} · {texto}"


def registos_visiveis(utilizador, ecra, ids):
    """Ids, dos indicados, que o utilizador pode consultar (e que não estão na lixeira)."""
    modelo = modelo_do_ecra(ecra)
    qs = modelo.objects.filter(pk__in=ids, eliminado_em__isnull=True)
    qs = filtrar(utilizador, ECRAS[ecra][1], Operacao.CONSULTAR, qs, campo_partilhas=_partilhas(modelo))
    return set(qs.values_list("pk", flat=True))


def _partilhas(modelo):
    return "partilhada_com" if _modelo_tem_campo(modelo, "partilhada_com") else None


def procurar(utilizador, ecra, termo, limite=20):
    modelo = modelo_do_ecra(ecra)
    qs = modelo.objects.filter(eliminado_em__isnull=True)
    qs = filtrar(utilizador, ECRAS[ecra][1], Operacao.CONSULTAR, qs, campo_partilhas=_partilhas(modelo))
    for palavra in termo.split()[:5]:
        cond = Q()
        for campo in ECRAS[ecra][3]:
            if _modelo_tem_campo(modelo, campo):
                cond |= Q(**{f"{campo}__icontains": palavra})
        qs = qs.filter(cond)
    return [{"id": o.pk, "titulo": titulo_registo(o)} for o in qs.order_by("-pk")[:limite]]


def definicoes(ecra, so_ativos=False):
    from .models import CampoPersonalizado

    qs = CampoPersonalizado.objects.filter(ecra=ecra).select_related("lista")
    return list(qs.filter(ativo=True) if so_ativos else qs)


def _vazio(v):
    return v is None or v == "" or v == []


def _ids(v, campo):
    lista = v if isinstance(v, list) else [v]
    try:
        ids = [int(x) for x in lista]
    except (TypeError, ValueError) as e:
        raise serializers.ValidationError({campo: ["Valor inválido."]}) from e
    if len(ids) != len(set(ids)) or len(ids) > 200:
        raise serializers.ValidationError({campo: ["Valores repetidos ou em excesso."]})
    return ids


def _validar_um(c, v, atual, utilizador):
    """Valida e normaliza o valor de um campo. Devolve o valor a guardar."""
    erro = lambda m: serializers.ValidationError({c.chave: [m]})  # noqa: E731
    t = c.tipo
    if t in ("texto", "texto_longo"):
        if not isinstance(v, str):
            raise erro("Texto inválido.")
        v = v.strip()
        limite = 255 if t == "texto" else 10000
        if len(v) > limite:
            raise erro(f"Máximo de {limite} caracteres.")
        return v
    if t == "inteiro":
        try:
            n = int(str(v).strip())
        except ValueError as e:
            raise erro("Indique um número inteiro.") from e
        if abs(n) > 2_000_000_000:
            raise erro("Número demasiado grande.")
        return n
    if t in ("decimal", "moeda"):
        try:
            d = Decimal(str(v).strip().replace(" ", "").replace(",", "."))
        except InvalidOperation as e:
            raise erro("Indique um número.") from e
        if not d.is_finite() or abs(d) >= Decimal("1e13"):
            raise erro("Número inválido.")
        if t == "moeda":
            d = d.quantize(Decimal("0.01"))
        return str(d)
    if t == "data":
        try:
            return datetime.date.fromisoformat(str(v)).isoformat()
        except ValueError as e:
            raise erro("Data inválida.") from e
    if t == "email":
        v = str(v).strip()
        try:
            EmailValidator()(v)
        except ErroDjango as e:
            raise erro("Email inválido.") from e
        return v
    if t == "url":
        v = str(v).strip()
        try:
            URLValidator(schemes=["http", "https"])(v)
        except ErroDjango as e:
            raise erro("Endereço inválido (deve começar por https://).") from e
        return v
    if t == "telefone":
        texto = str(v).strip()
        try:
            return normalizar_telefone("PT", texto)
        except ErroDjango as e:
            raise erro("Telefone inválido. Para números estrangeiros comece por + e o indicativo.") from e
    if t == "sim_nao":
        if isinstance(v, bool):
            return v
        if str(v).lower() in ("sim", "true", "nao", "não", "false"):
            return str(v).lower() in ("sim", "true")
        raise erro("Escolha Sim ou Não.")
    if t in TIPOS_LISTA:
        ids = _ids(v, c.chave)
        if t == "lista" and len(ids) != 1:
            raise erro("Escolha uma opção.")
        validos = set(c.lista.valores.filter(ativo=True).values_list("pk", flat=True)) if c.lista else set()
        ja = set(atual if isinstance(atual, list) else [atual]) if atual is not None else set()
        if any(i not in validos and i not in ja for i in ids):
            raise erro("Opção inválida ou desativada.")
        return ids[0] if t == "lista" else ids
    if t in TIPOS_RELACAO:
        ids = _ids(v, c.chave)
        if t == "relacao" and len(ids) != 1:
            raise erro("Escolha um registo.")
        ja = set(atual if isinstance(atual, list) else [atual]) if atual is not None else set()
        novos = [i for i in ids if i not in ja]
        if novos and set(novos) - registos_visiveis(utilizador, c.modulo_relacao, novos):
            raise erro("Registo inexistente ou a que não tem acesso.")
        return ids[0] if t == "relacao" else ids
    raise erro("Tipo de campo desconhecido.")


def validar_valores(ecra, recebidos, atuais, utilizador, criacao):
    """Devolve o novo dicionário de valores. `recebidos` None = não enviado (mantém tudo)."""
    atuais = dict(atuais or {})
    defs = definicoes(ecra)
    if recebidos is None:
        if criacao:
            recebidos = {}
        else:
            return atuais
    if not isinstance(recebidos, dict):
        raise serializers.ValidationError({"campos_personalizados": ["Formato inválido."]})
    conhecidas = {c.chave for c in defs}
    desconhecidas = set(recebidos) - conhecidas
    if desconhecidas:
        raise serializers.ValidationError(
            {"campos_personalizados": [f"Campos desconhecidos: {', '.join(sorted(desconhecidas))}."]}
        )
    erros = {}
    novo = dict(atuais)
    for c in defs:
        if c.tipo == "calculado":
            novo.pop(c.chave, None)  # calcula-se sempre no servidor; nunca se grava (D-67)
            continue
        if not c.ativo:
            continue  # campos desativados: os valores guardados mantêm-se, sem alterações
        if c.chave not in recebidos:
            if criacao and c.obrigatorio:
                erros[c.chave] = ["Campo obrigatório."]
            continue
        v = recebidos[c.chave]
        if _vazio(v):
            if c.obrigatorio:
                erros[c.chave] = ["Campo obrigatório."]
            novo.pop(c.chave, None)
            continue
        try:
            novo[c.chave] = _validar_um(c, v, atuais.get(c.chave), utilizador)
        except serializers.ValidationError as e:
            erros.update(e.detail)
    if erros:
        raise serializers.ValidationError(erros)
    return novo


def representar(ecra, valores, utilizador):
    """Nomes legíveis para listas e relações: {chave: [{"id", "titulo", "acessivel"}] | "nome"}."""
    valores = valores or {}
    nomes = {}
    for c in definicoes(ecra):
        v = valores.get(c.chave)
        if v is None:
            continue
        ids = v if isinstance(v, list) else [v]
        if c.tipo in TIPOS_LISTA and c.lista:
            mapa = dict(c.lista.valores.filter(pk__in=ids).values_list("pk", "nome"))
            nomes[c.chave] = [{"id": i, "titulo": mapa.get(i, "—"), "acessivel": True} for i in ids]
        elif c.tipo in TIPOS_RELACAO and c.modulo_relacao in ECRAS:
            visiveis = registos_visiveis(utilizador, c.modulo_relacao, ids)
            objs = {o.pk: o for o in modelo_do_ecra(c.modulo_relacao).objects.filter(pk__in=visiveis)}
            nomes[c.chave] = [
                {"id": i, "titulo": titulo_registo(objs[i]), "acessivel": True}
                if i in objs
                else {"id": i, "titulo": "Registo a que não tem acesso", "acessivel": False}
                for i in ids
            ]
    return nomes


def texto_legivel(c, v):
    """Valor em texto, para o histórico e a auditoria."""
    if v is None:
        return None
    ids = v if isinstance(v, list) else [v]
    if c.tipo in TIPOS_LISTA and c.lista:
        mapa = dict(c.lista.valores.filter(pk__in=ids).values_list("pk", "nome"))
        return ", ".join(mapa.get(i, "?") for i in ids)
    if c.tipo in TIPOS_RELACAO and c.modulo_relacao in ECRAS:
        refs = dict(modelo_do_ecra(c.modulo_relacao).objects.filter(pk__in=ids).values_list("pk", "referencia"))
        return ", ".join(refs.get(i) or "?" for i in ids)
    if c.tipo == "sim_nao":
        return "Sim" if v else "Não"
    return str(v)


def rotulos_ecra(ecra) -> dict:
    """Nomes de campos alterados pelo Administrador na Disposição do ecrã (D-44): {chave: nome}."""
    from .models import Disposicao

    d = Disposicao.objects.filter(modulo=ecra).only("rotulos").first()
    return {k: v for k, v in ((d.rotulos if d else None) or {}).items() if isinstance(v, str) and v.strip()}


def nomear_alteracoes(ecra, historico: list[dict]) -> list[dict]:
    """Junta o nome alterado («nome») a cada alteração do histórico cujo campo foi renomeado (D-76)."""
    rotulos = rotulos_ecra(ecra)
    if rotulos:
        for h in historico:
            for a in h.get("alteracoes", []):
                if a.get("campo") in rotulos:
                    a["nome"] = rotulos[a["campo"]]
    return historico


def alteracoes(ecra, antes, depois):
    """Lista de alterações legíveis entre dois dicionários de valores."""
    antes, depois = antes or {}, depois or {}
    res = []
    for c in definicoes(ecra):
        a, d = antes.get(c.chave), depois.get(c.chave)
        if a != d:
            res.append({"campo": c.nome, "antes": texto_legivel(c, a), "depois": texto_legivel(c, d)})
    return res


def textos_lista(ecra, objs, utilizador):
    """Valores dos campos marcados «mostrar na lista» (D-67), em texto, para cada registo: {pk: {chave: texto}}.

    Os nomes das opções e dos registos ligados obtêm-se de uma vez para a página toda; registos ligados a que o
    utilizador não tem acesso aparecem anónimos, como na ficha."""
    from .calculos import calcular_todos, referencias

    defs = [c for c in definicoes(ecra, so_ativos=True) if c.na_lista]
    if not defs or not objs:
        return {}
    ids_lista, ids_rel = set(), {}
    for o in objs:
        for c in defs:
            v = (o.campos_personalizados or {}).get(c.chave)
            if v is None:
                continue
            ids = [x for x in (v if isinstance(v, list) else [v]) if isinstance(x, int)]
            if c.tipo in TIPOS_LISTA:
                ids_lista.update(ids)
            elif c.tipo in TIPOS_RELACAO:
                ids_rel.setdefault(c.modulo_relacao, set()).update(ids)
    from .models import ValorLista

    nomes_lista = dict(ValorLista.objects.filter(pk__in=ids_lista).values_list("pk", "nome"))
    titulos = {}
    for mod, ids in ids_rel.items():
        if mod not in ECRAS:
            continue
        visiveis = registos_visiveis(utilizador, mod, ids)
        titulos[mod] = {x.pk: titulo_registo(x) for x in modelo_do_ecra(mod).objects.filter(pk__in=visiveis)}
    refs = referencias(ecra) if any(c.tipo == "calculado" for c in defs) else {}
    saida = {}
    for o in objs:
        valores = o.campos_personalizados or {}
        calc = calcular_todos(ecra, o, defs, refs) if refs else {}
        linha = {}
        for c in defs:
            v = calc.get(c.chave) if c.tipo == "calculado" else valores.get(c.chave)
            if v is None or v == "" or v == []:
                linha[c.chave] = None
                continue
            ids = v if isinstance(v, list) else [v]
            if c.tipo in TIPOS_LISTA:
                linha[c.chave] = ", ".join(nomes_lista.get(i, "—") for i in ids)
            elif c.tipo in TIPOS_RELACAO:
                mapa = titulos.get(c.modulo_relacao, {})
                linha[c.chave] = ", ".join(mapa.get(i, "Registo a que não tem acesso") for i in ids)
            elif c.tipo == "sim_nao":
                linha[c.chave] = "Sim" if v else "Não"
            else:
                linha[c.chave] = v if isinstance(v, str) else str(v)
        saida[o.pk] = linha
    return saida


def ha_filtros_personalizados(ecra, params) -> bool:
    """Algum filtro de um campo marcado «usar nos filtros» do ecrã está preenchido nestes parâmetros?"""
    if not any(k.startswith("cp_") for k in params):
        return False
    for c in definicoes(ecra, so_ativos=True):
        if c.nos_filtros and c.tipo in TIPOS_FILTRAVEIS:
            if any((params.get(k) or "").strip() for k in (c.chave, f"{c.chave}__de", f"{c.chave}__ate")):
                return True
    return False


def filtrar_personalizados(ecra, qs, params):
    """Filtros das listas pelos campos marcados «usar nos filtros» (D-67).

    Parâmetros: `<chave>=texto` (contém) ou `<chave>=id` (opção) ou `<chave>=sim|nao`; para números, valores e
    datas, `<chave>__de` e `<chave>__ate`. As chaves começam sempre por «cp_», por isso não chocam com os filtros
    de origem. Valores inválidos dão erro claro (400)."""
    from django.db.models import DateField, DecimalField
    from django.db.models.fields.json import KeyTextTransform
    from django.db.models.functions import Cast

    pedidos = {k for k in params if k.startswith("cp_")}
    if not pedidos:
        return qs
    for c in definicoes(ecra, so_ativos=True):
        if not c.nos_filtros or c.tipo not in TIPOS_FILTRAVEIS:
            continue
        k = c.chave
        v = (params.get(k) or "").strip()
        if c.tipo in TIPOS_TEXTO and v:
            qs = qs.filter(**{f"campos_personalizados__{k}__icontains": v})
        elif c.tipo in TIPOS_LISTA and v:
            try:
                i = int(v)
            except ValueError as e:
                raise serializers.ValidationError({k: ["Opção inválida."]}) from e
            if c.tipo == "lista":
                qs = qs.filter(campos_personalizados__contains={k: i})
            else:
                qs = qs.filter(campos_personalizados__contains={k: [i]})
        elif c.tipo == "sim_nao" and v in ("sim", "nao"):
            if v == "sim":
                qs = qs.filter(campos_personalizados__contains={k: True})
            else:
                qs = qs.exclude(campos_personalizados__contains={k: True})
        elif c.tipo in TIPOS_INTERVALO:
            de, ate = (params.get(f"{k}__de") or "").strip(), (params.get(f"{k}__ate") or "").strip()
            if not (de or ate):
                continue
            data = c.tipo == "data"
            alvo = DateField() if data else DecimalField(max_digits=30, decimal_places=6)
            anot = f"_filtro_{k}"
            qs = qs.annotate(**{anot: Cast(KeyTextTransform(k, "campos_personalizados"), alvo)})
            for lim, op in ((de, "gte"), (ate, "lte")):
                if not lim:
                    continue
                try:
                    val = datetime.date.fromisoformat(lim) if data else Decimal(lim.replace(" ", "").replace(",", "."))
                except (ValueError, InvalidOperation) as e:
                    raise serializers.ValidationError({k: ["Valor inválido no filtro."]}) from e
                if not data and not val.is_finite():
                    raise serializers.ValidationError({k: ["Valor inválido no filtro."]})
                qs = qs.filter(**{f"{anot}__{op}": val})
    return qs
