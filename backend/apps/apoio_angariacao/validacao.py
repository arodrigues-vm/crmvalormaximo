"""Validação no servidor das partes estruturadas dos textos (o ecrã nunca é a fonte de verdade)."""

from rest_framework import serializers

MAX_TEXTO = 5000
MAX_ITENS = 100


def _texto(v, campo, obrigatorio=True):
    if not isinstance(v, str) or (obrigatorio and not v.strip()) or len(v) > MAX_TEXTO:
        raise serializers.ValidationError({campo: f"Texto em falta ou demasiado longo (máximo {MAX_TEXTO})."})
    return v.strip()


def _lista(v, campo):
    if not isinstance(v, list) or len(v) > MAX_ITENS:
        raise serializers.ValidationError({campo: f"Indique uma lista (máximo {MAX_ITENS} elementos)."})
    return v


def passos_guiao(v):
    saida = []
    for p in _lista(v, "passos"):
        if not isinstance(p, dict) or p.get("tipo") not in ("fala", "nota"):
            _erro("passos", "Cada passo é uma fala ou uma nota.")
        saida.append({"tipo": p["tipo"], "texto": _texto(p.get("texto"), "passos")})
    return saida


def lista_textos(v, campo):
    return [_texto(x, campo) for x in _lista(v, campo)]


def caminhos(v):
    saida = []
    for c in _lista(v, "caminhos"):
        if not isinstance(c, dict):
            _erro("caminhos", "Caminho inválido.")
        saida.append({"causa": _texto(c.get("causa"), "caminhos"), "passos": lista_textos(c.get("passos", []),
                                                                                         "caminhos")})  # fmt: skip
    return saida


def itens_checklist(v):
    saida = []
    for i in _lista(v, "itens"):
        if not isinstance(i, dict):
            _erro("itens", "Item inválido.")
        saida.append({
            "texto": _texto(i.get("texto"), "itens"),
            "detalhe": _texto(i.get("detalhe") or "", "itens", obrigatorio=False),
            "fonte": _texto(i.get("fonte") or "", "itens", obrigatorio=False)[:40],
            "ativo": bool(i.get("ativo", True)),
        })  # fmt: skip
    return saida


def opcoes_pergunta(v, certa):
    opcoes = lista_textos(v, "opcoes")
    if len(opcoes) < 2:
        _erro("opcoes", "Indique pelo menos duas opções.")
    if not isinstance(certa, int) or not 0 <= certa < len(opcoes):
        _erro("certa", "Escolha qual é a opção certa.")
    return opcoes


def arvore(inicio, nos, finais):
    """Simulação: cada escolha leva a um nó ou a um final existente; o início existe; sem nós soltos impossíveis."""
    if not isinstance(nos, dict) or not nos or len(nos) > MAX_ITENS:
        _erro("nos", "A simulação precisa de pelo menos um passo.")
    if not isinstance(finais, dict) or not finais or len(finais) > 20:
        _erro("finais", "A simulação precisa de pelo menos um final.")
    chaves = set(nos) | set(finais)
    if set(nos) & set(finais):
        _erro("finais", "Um final não pode ter o mesmo nome de um passo.")
    if inicio not in nos:
        _erro("inicio", "O passo inicial não existe.")
    limpos_nos = {}
    for k, n in nos.items():
        if not isinstance(k, str) or not k.strip() or len(k) > 40 or not isinstance(n, dict):
            _erro("nos", "Passo inválido.")
        escolhas = []
        for e in _lista(n.get("escolhas"), "nos"):
            if not isinstance(e, dict) or e.get("seguinte") not in chaves:
                _erro("nos", f"No passo «{k}», uma escolha leva a um passo que não existe.")
            pontos = e.get("pontos", 0)
            if pontos not in (0, 1, 2):
                _erro("nos", "Os pontos de cada escolha são 0, 1 ou 2.")
            escolhas.append({"texto": _texto(e.get("texto"), "nos"), "pontos": pontos,
                             "comentario": _texto(e.get("comentario") or "", "nos", obrigatorio=False),
                             "seguinte": e["seguinte"]})  # fmt: skip
        if not escolhas:
            _erro("nos", f"O passo «{k}» precisa de pelo menos uma escolha.")
        limpos_nos[k] = {"proprietario": _texto(n.get("proprietario"), "nos"), "escolhas": escolhas}
    limpos_finais = {}
    for k, f in finais.items():
        if not isinstance(f, dict) or f.get("resultado") not in ("bom", "intermedio", "mau"):
            _erro("finais", "Cada final tem resultado bom, intermédio ou mau.")
        limpos_finais[k] = {"resultado": f["resultado"], "texto": _texto(f.get("texto"), "finais")}
    return limpos_nos, limpos_finais


def _erro(campo, msg):
    raise serializers.ValidationError({campo: msg})
