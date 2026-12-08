"""Processo da importação (Cap. 28): ficheiro → leitura → folha → mapeamento → conversão → validação → prévia →
duplicados → confirmação → execução → relatório.

- Cada linha é criada pelo **mesmo caminho do ecrã** (o ViewSet do módulo): mesmas validações, permissões,
  deteção de duplicados, auditoria e campos acrescentados.
- A prévia ensaia a criação e desfaz-a (transação revertida): os erros mostrados são os reais.
- Validação e execução fazem-se por blocos (o ecrã pede bloco a bloco e mostra o progresso), sem limite de linhas
  imposto pelo tempo de um pedido.
- Duplicados: nunca se fundem sozinhos; cada um precisa de uma decisão (criar, ignorar, usar o existente, completar
  o existente só nos campos vazios).
"""

import re
from datetime import date

from django.db import transaction
from django.utils import timezone
from django.utils.module_loading import import_string
from rest_framework import serializers
from rest_framework.test import APIRequestFactory, force_authenticate

from .destinos import CONFIG, Conversor, ErroValor, _data, montar, norm
from .models import Linha, Lote

BLOCO = 100  # cada pedido fica bem abaixo dos 60 s do gunicorn, mesmo numa VPS pequena
E, D = Linha.Estado, Linha.Decisao


def chamar(destino: str, u, dados: dict, pk=None):
    """Chama o ViewSet do módulo como se fosse o ecrã (create ou partial_update)."""
    vista = import_string(CONFIG[destino]["viewset"])
    fabrica = APIRequestFactory()
    if pk is None:
        pedido, acoes = fabrica.post("/", dados, format="json"), {"post": "create"}
    else:
        pedido, acoes = fabrica.patch("/", dados, format="json"), {"patch": "partial_update"}
    force_authenticate(pedido, user=u)
    return vista.as_view(acoes)(pedido, pk=pk) if pk else vista.as_view(acoes)(pedido)


def _erros_resposta(resp, rotulos: dict) -> list[str]:
    d = resp.data
    if resp.status_code == 403:
        return ["Sem permissão para criar registos neste módulo."]
    if not isinstance(d, dict):
        return [str(d)]
    saida = []
    for campo, msgs in d.items():
        if campo == "codigo":
            continue
        msgs = msgs if isinstance(msgs, list) else [msgs]
        texto = " ".join(str(m) if not isinstance(m, dict) else "; ".join(f"{k}: {v}" for k, v in m.items())
                         for m in msgs)  # fmt: skip
        saida.append(texto if campo in ("detail", "non_field_errors") else f"{rotulos.get(campo, campo)}: {texto}")
    return saida


# Leitura e preparação ---------------------------------------------------------------------------------------------


def criar_lote(u, destino: str, nome_ficheiro: str, tabela: dict, origem: str) -> Lote:
    from .destinos import sugerir

    with transaction.atomic():
        lote = Lote.objects.create(
            destino=destino, nome_ficheiro=nome_ficheiro[:255], folhas=tabela["folhas"], folha=tabela["folha"],
            origem_descricao=origem[:200], cabecalhos=tabela["cabecalhos"], total_linhas=len(tabela["linhas"]),
            mapeamento=sugerir(destino, tabela["cabecalhos"]), responsavel=u, criado_por=u, atualizado_por=u,
        )  # fmt: skip
        Linha.objects.bulk_create(
            [Linha(lote=lote, numero=i + 2, dados=lin) for i, lin in enumerate(tabela["linhas"])], batch_size=1000
        )
    return lote


def trocar_folha(lote: Lote, tabela: dict):
    from .destinos import sugerir

    with transaction.atomic():
        lote.linhas.all().delete()
        Linha.objects.bulk_create(
            [Linha(lote=lote, numero=i + 2, dados=lin) for i, lin in enumerate(tabela["linhas"])], batch_size=1000
        )
        lote.folha, lote.cabecalhos, lote.total_linhas = tabela["folha"], tabela["cabecalhos"], len(tabela["linhas"])
        lote.mapeamento = sugerir(lote.destino, tabela["cabecalhos"])
        reiniciar(lote)


def reiniciar(lote: Lote):
    """Mudou o mapeamento, os valores fixos ou os filtros: a prévia tem de ser refeita."""
    lote.linhas.update(estado=E.PENDENTE, erros=[], avisos=[], duplicados=[], decisao="", existente_id=None,
                       chave_externa="")  # fmt: skip
    lote.validado_ate = 0
    lote.estado = Lote.Estado.CARREGADO if not lote.mapeamento else Lote.Estado.EM_REVISAO
    lote.save()


def validar_configuracao(lote: Lote, mapeamento: dict, fixos: dict, filtros: dict) -> dict:
    from .destinos import catalogo

    validos = {c["campo"]: c for c in catalogo(lote.destino)}
    n = len(lote.cabecalhos)
    erros = {}
    m = {}
    for col, campo in (mapeamento or {}).items():
        if not campo:
            continue
        if campo not in validos or not str(col).isdigit() or int(col) >= n:
            erros["mapeamento"] = f"Mapeamento inválido: coluna {col} → {campo}."
        elif campo in m.values():
            erros["mapeamento"] = f"O campo «{validos[campo]['nome']}» está escolhido em duas colunas."
        else:
            m[str(col)] = campo
    for campo in fixos or {}:
        if campo not in validos:
            erros["fixos"] = f"Campo desconhecido: {campo}."
    for k in ("categoria", "periodo"):
        f = (filtros or {}).get(k)
        if f and (not str(f.get("coluna", "")).isdigit() or int(f["coluna"]) >= n):
            erros["filtros"] = "Coluna do filtro inválida."
    if (filtros or {}).get("periodo"):
        for lado in ("de", "ate"):
            if filtros["periodo"].get(lado):
                try:
                    date.fromisoformat(filtros["periodo"][lado])
                except ValueError:
                    erros["filtros"] = "Datas do período inválidas."
    if erros:
        raise serializers.ValidationError(erros)
    return m


def _fora_dos_filtros(lote: Lote, dados: list[str]) -> str | None:
    f = lote.filtros or {}
    cat = f.get("categoria")
    if cat and cat.get("valores"):
        v = dados[int(cat["coluna"])]
        if norm(v) not in {norm(x) for x in cat["valores"]}:
            return f"Fora das categorias escolhidas («{v}»)."
    per = f.get("periodo")
    if per and (per.get("de") or per.get("ate")):
        v = dados[int(per["coluna"])]
        try:
            d = _data(v) if v else None
        except ErroValor:
            d = None
        if d is None:
            return f"Sem data válida na coluna do período («{v}»)."
        if per.get("de") and d < date.fromisoformat(per["de"]):
            return f"Antes do período ({d:%d/%m/%Y})."
        if per.get("ate") and d > date.fromisoformat(per["ate"]):
            return f"Depois do período ({d:%d/%m/%Y})."
    return None


def _valores(lote: Lote, dados: list[str]) -> dict[str, str]:
    v = {campo: (lote.fixos.get(campo) or "") for campo in lote.fixos}
    for col, campo in lote.mapeamento.items():
        texto = dados[int(col)] if int(col) < len(dados) else ""
        if texto:
            v[campo] = texto
    return v


# Duplicados ---------------------------------------------------------------------------------------------------------


def _chaves_entidade(dados: dict) -> set[str]:
    chaves = set()
    if dados.get("nif"):
        chaves.add("nif:" + "".join(str(dados["nif"]).split()).upper())
    if dados.get("email"):
        chaves.add("email:" + str(dados["email"]).strip().lower())
    for t in dados.get("telefones", []):
        chaves.add("tel:" + re.sub(r"\D", "", t["numero"])[-9:])
    return chaves


def _duplicados_outros(destino: str, dados: dict) -> list[dict]:
    """Duplicados nos destinos sem deteção própria no módulo (as Entidades já a têm)."""
    from django.utils.module_loading import import_string as imp

    modelo = imp(CONFIG[destino]["modelo"])
    qs = modelo.objects.ativos()
    if destino == "imoveis":
        if dados.get("artigo_matricial"):
            qs = qs.filter(artigo_matricial__iexact=dados["artigo_matricial"])
        elif dados.get("rua") and dados.get("codigo_postal"):
            qs = qs.filter(rua__iexact=dados["rua"], codigo_postal=dados["codigo_postal"],
                           numero_policia__iexact=dados.get("numero_policia", ""))  # fmt: skip
        else:
            return []
    elif destino == "oportunidades" and dados.get("entidade"):
        qs = qs.filter(entidade_id=dados["entidade"]).exclude(estado__categoria__in=["ganha", "perdida"])
    elif destino == "procuras" and dados.get("entidade"):
        qs = qs.filter(entidade_id=dados["entidade"]).exclude(estado__categoria="inativa")
    elif destino == "angariacoes" and dados.get("imovel"):
        # Mesmo imóvel com um CMI em curso (o servidor recusa ainda sobreposições de contratos exclusivos).
        qs = qs.filter(imovel_id=dados["imovel"], situacao="em_curso")
    elif destino == "visitas" and dados.get("entidade") and dados.get("data"):
        qs = qs.filter(entidade_id=dados["entidade"], data=dados["data"], imovel_id=dados.get("imovel"))
    elif destino == "propostas" and dados.get("entidade"):
        qs = qs.filter(entidade_id=dados["entidade"], imovel_id=dados.get("imovel")).exclude(
            estado__categoria__in=["recusada", "retirada", "expirada"]
        )
    else:
        return []
    return [{"id": o.pk, "referencia": o.referencia, "nome": str(o)[:120], "motivos": ["mesmos dados principais"]}
            for o in qs[:5]]  # fmt: skip


# Validação (prévia) -------------------------------------------------------------------------------------------------


def validar_bloco(lote: Lote, u, tamanho: int = BLOCO) -> dict:
    """Ensaia o próximo bloco de linhas (cria e desfaz). Devolve o progresso."""
    if lote.estado not in (Lote.Estado.CARREGADO, Lote.Estado.EM_REVISAO):
        raise serializers.ValidationError({"detail": "Este lote já não está em revisão."})
    if not lote.mapeamento:
        raise serializers.ValidationError({"detail": "Escolha primeiro que coluna vai para que campo."})
    conv = Conversor(lote.destino)
    rotulos = {k: c["nome"] for k, c in conv.campos.items()}
    linhas = list(lote.linhas.filter(numero__gte=lote.validado_ate).order_by("numero")[:tamanho])
    vistos = _chaves_vistas(lote) if lote.destino == "entidades" else {}
    for lin in linhas:
        lin.erros, lin.avisos, lin.duplicados, lin.decisao, lin.existente_id = [], [], [], "", None
        fora = _fora_dos_filtros(lote, lin.dados)
        if fora:
            lin.estado, lin.avisos = E.EXCLUIDA, [fora]
            continue
        dados, lin.chave_externa, erros = montar(lote.destino, conv, _valores(lote, lin.dados))
        if erros:
            lin.estado, lin.erros = E.INVALIDA, erros
            continue
        if lote.destino == "entidades":
            repetidas = [vistos[k] for k in _chaves_entidade(dados) if k in vistos]
            for k in _chaves_entidade(dados):
                vistos.setdefault(k, lin.numero)
            if repetidas:
                lin.estado = E.DUPLICADO
                lin.duplicados = [{"linha": min(repetidas), "motivos": ["repetida no ficheiro"]}]
                continue
        else:
            dup = _duplicados_outros(lote.destino, dados)
            if dup:
                lin.estado, lin.duplicados = E.DUPLICADO, dup
                continue
        with transaction.atomic():
            resp = chamar(lote.destino, u, dados)
            transaction.set_rollback(True)
        if resp.status_code == 201:
            lin.estado = E.VALIDA
        elif resp.status_code == 409 and resp.data.get("codigo") == "possivel_duplicado":
            lin.estado = E.DUPLICADO
            lin.duplicados = [{"id": c.get("id"), "referencia": c.get("referencia"),
                               "nome": c.get("nome_completo") or c.get("nome"), "motivos": c.get("motivos", [])}
                              for c in resp.data.get("candidatos", [])]  # fmt: skip
            if resp.data.get("outros"):
                lin.avisos = [f"Mais {resp.data['outros']} possível(eis) duplicado(s) que não pode consultar."]
        else:
            lin.estado, lin.erros = E.INVALIDA, _erros_resposta(resp, rotulos)
    Linha.objects.bulk_update(linhas, ["estado", "erros", "avisos", "duplicados", "decisao", "existente_id",
                                       "chave_externa"])  # fmt: skip
    if linhas:
        lote.validado_ate = linhas[-1].numero + 1
    else:
        lote.validado_ate = lote.total_linhas + 2
    lote.estado = Lote.Estado.EM_REVISAO
    lote.resumo = resumo(lote)
    lote.save()
    return progresso(lote)


def _chaves_vistas(lote: Lote) -> dict:
    """Chaves (NIF, email, telefone) das linhas já validadas deste lote, para os repetidos dentro do ficheiro."""
    conv, vistos = None, {}
    for lin in lote.linhas.filter(numero__lt=lote.validado_ate).exclude(estado__in=[E.EXCLUIDA, E.INVALIDA]):
        conv = conv or Conversor(lote.destino)
        dados, _, erros = montar(lote.destino, conv, _valores(lote, lin.dados))
        if not erros:
            for k in _chaves_entidade(dados):
                vistos.setdefault(k, lin.numero)
    return vistos


def progresso(lote: Lote) -> dict:
    total = lote.total_linhas
    feitas = min(max(lote.validado_ate - 2, 0), total)
    executadas = min(max(lote.executado_ate - 2, 0), total)
    por_decidir = lote.linhas.filter(estado=E.DUPLICADO, decisao="").count()
    return {"total": total, "validadas": feitas, "executadas": executadas, "resumo": lote.resumo,
            "estado": lote.estado, "por_decidir": por_decidir}  # fmt: skip


def resumo(lote: Lote) -> dict:
    from django.db.models import Count

    return {r["estado"]: r["n"] for r in lote.linhas.values("estado").annotate(n=Count("id"))}


# Decisões -----------------------------------------------------------------------------------------------------------


def decidir(lin: Linha, decisao: str, existente_id: int | None):
    if lin.estado != E.DUPLICADO:
        raise serializers.ValidationError({"decisao": "Só as linhas com possível duplicado precisam de decisão."})
    if decisao not in D.values:
        raise serializers.ValidationError({"decisao": "Decisão inválida."})
    ids = {d.get("id") for d in lin.duplicados if d.get("id")}
    linha_ref = next((d.get("linha") for d in lin.duplicados if d.get("linha")), None)
    if decisao in (D.LIGAR, D.COMPLETAR):
        if decisao == D.COMPLETAR and linha_ref and not ids:
            raise serializers.ValidationError({"decisao": "Repetida no ficheiro: escolha criar, ignorar ou usar a "
                                               "da outra linha."})  # fmt: skip
        if ids and existente_id not in ids:
            raise serializers.ValidationError({"existente_id": "Escolha um dos registos semelhantes."})
    lin.decisao, lin.existente_id = decisao, existente_id if decisao in (D.LIGAR, D.COMPLETAR) else None
    lin.save(update_fields=["decisao", "existente_id"])


# Execução ---------------------------------------------------------------------------------------------------------


def _vazio(obj, campo) -> bool:
    try:
        f = obj._meta.get_field(campo)
    except Exception:  # noqa: BLE001 — campo só do serializer
        return False
    if f.many_to_many:
        return not getattr(obj, campo).exists()
    v = getattr(obj, f.attname)
    return v in (None, "", [], {})


def _completar(lote: Lote, u, existente_id: int, dados: dict):
    modelo = import_string(CONFIG[lote.destino]["modelo"])
    obj = modelo.objects.ativos().filter(pk=existente_id).first()
    if obj is None:
        return None, ["O registo existente já não está disponível."]
    parcial = {k: v for k, v in dados.items() if k not in ("telefones", "proprietarios", "campos_personalizados")
               and _vazio(obj, k)}  # fmt: skip
    if "telefones" in dados and lote.destino == "entidades" and not obj.telefones.exists():
        parcial["telefones"] = dados["telefones"]
    if not parcial:
        return obj, []
    resp = chamar(lote.destino, u, {**parcial, "versao": obj.versao}, pk=obj.pk)
    if resp.status_code == 200:
        return obj, []
    return None, _erros_resposta(resp, {})


def executar_bloco(lote: Lote, u, tamanho: int = BLOCO) -> dict:
    """Importa o próximo bloco (só depois da prévia completa e de todos os duplicados decididos)."""
    if lote.estado == Lote.Estado.EM_REVISAO:
        if lote.validado_ate < lote.total_linhas + 2:
            raise serializers.ValidationError({"detail": "Termine primeiro a prévia de todas as linhas."})
        if lote.linhas.filter(estado=E.DUPLICADO, decisao="").exists():
            raise serializers.ValidationError({"detail": "Há possíveis duplicados por decidir."})
        lote.estado, lote.executado_ate = Lote.Estado.A_EXECUTAR, 0
        lote.save()
    elif lote.estado != Lote.Estado.A_EXECUTAR:
        raise serializers.ValidationError({"detail": "Este lote não pode ser importado."})
    conv = Conversor(lote.destino)
    rotulos = {k: c["nome"] for k, c in conv.campos.items()}
    modelo = import_string(CONFIG[lote.destino]["modelo"])
    linhas = list(lote.linhas.filter(numero__gte=lote.executado_ate).order_by("numero")[:tamanho])
    criados = {}  # n.º da linha → registo, ainda neste bloco (para «usar o da outra linha»)
    for lin in linhas:
        if lin.registo_id:
            criados[lin.numero] = lin.registo_id
        if lin.estado == E.EXCLUIDA:
            continue
        if lin.estado == E.INVALIDA:
            lin.estado = E.REJEITADA
            continue
        if lin.decisao == D.IGNORAR:
            lin.estado = E.IGNORADA
            continue
        dados, lin.chave_externa, erros = montar(lote.destino, conv, _valores(lote, lin.dados))
        if erros:
            lin.estado, lin.erros = E.REJEITADA, erros
            continue
        if lin.decisao == D.LIGAR:
            alvo = lin.existente_id
            if alvo is None:  # repetida no ficheiro: usa o registo criado pela outra linha
                ref = next((d.get("linha") for d in lin.duplicados if d.get("linha")), None)
                alvo = criados.get(ref) or lote.linhas.filter(numero=ref).values_list("registo_id", flat=True).first()
            obj = modelo.objects.ativos().filter(pk=alvo).first() if alvo else None
            if obj is None:
                lin.estado, lin.erros = E.REJEITADA, ["O registo a usar não existe."]
            else:
                lin.estado, lin.registo_id, lin.registo_referencia = E.LIGADA, obj.pk, obj.referencia or ""
            continue
        if lin.decisao == D.COMPLETAR:
            obj, erros = _completar(lote, u, lin.existente_id, dados)
            if obj is None:
                lin.estado, lin.erros = E.REJEITADA, erros
            else:
                lin.estado, lin.registo_id, lin.registo_referencia = E.COMPLETADA, obj.pk, obj.referencia or ""
            continue
        if lin.decisao == D.CRIAR and lote.destino == "entidades":
            dados["confirmar_duplicado"] = True
        resp = chamar(lote.destino, u, dados)
        if resp.status_code == 201:
            lin.estado, lin.registo_id = E.CRIADA, resp.data.get("id")
            lin.registo_referencia = resp.data.get("referencia") or ""
            criados[lin.numero] = lin.registo_id
        else:
            lin.estado, lin.erros = E.REJEITADA, _erros_resposta(resp, rotulos) or ["Não foi possível criar."]
    Linha.objects.bulk_update(linhas, ["estado", "erros", "registo_id", "registo_referencia", "chave_externa"])
    lote.executado_ate = (linhas[-1].numero + 1) if linhas else lote.total_linhas + 2
    if not linhas or lote.executado_ate >= lote.total_linhas + 2:
        lote.estado = Lote.Estado.CONCLUIDO
    lote.resumo = resumo(lote)
    lote.save()
    return progresso(lote)


def limpar_dados(lote: Lote):
    """RGPD: apaga os dados brutos das linhas (fica o resultado e a ligação aos registos)."""
    lote.linhas.update(dados=[])
    lote.dados_limpos_em = timezone.now()
    lote.save(update_fields=["dados_limpos_em"])
