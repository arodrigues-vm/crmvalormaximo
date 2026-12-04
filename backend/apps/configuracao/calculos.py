"""Campos calculados (D-67): fórmulas simples, sem executar código, calculadas sempre no servidor.

A fórmula usa referências estáveis entre parênteses retos — `[preco]`, `[cp_valor_obras]` — a campos de números,
valores em euros ou datas do mesmo registo (campos de origem ou acrescentados), números, `hoje` e as operações
`+ - * /` com parênteses. Duas datas subtraídas dão o número de dias entre elas. Nada mais é aceite.

O resultado nunca se grava: calcula-se ao mostrar o registo, por isso está sempre de acordo com os valores atuais.
Um valor em falta (desconhecido) dá resultado desconhecido — nunca se troca por zero; dividir por zero também.
"""

import ast
import datetime
import re
from decimal import Decimal, DivisionByZero, InvalidOperation

from django.db import models
from django.utils import timezone

from .personalizados import modelo_do_ecra

TIPOS_NUMERO_CP = {"inteiro": "n", "decimal": "n", "moeda": "n", "data": "d"}
FORMATOS = [
    ("inteiro", "Número inteiro (arredondado)"),
    ("decimal", "Número com 2 casas decimais"),
    ("moeda", "Valor em euros"),
]
IGNORAR = {"id", "versao"}
MAX_FORMULA = 500
_REF = re.compile(r"\[([a-z0-9_]{1,60})\]")


class ErroFormula(ValueError):
    pass


def referencias(ecra) -> dict:
    """Campos que uma fórmula do ecrã pode usar: {chave: {"nome", "tipo" ("n" número | "d" data), "origem"}}."""
    from apps.configuracao.models import Disposicao

    from .personalizados import definicoes

    modelo = modelo_do_ecra(ecra)
    d = Disposicao.objects.filter(modulo=ecra).first()
    rotulos = (d.rotulos if d else {}) or {}
    saida = {}
    for f in modelo._meta.concrete_fields:
        if f.name in IGNORAR or f.is_relation or f.choices:
            continue
        if isinstance(f, models.DecimalField | models.IntegerField) and not isinstance(f, models.AutoField):
            tipo = "n"
        elif isinstance(f, models.DateField) and not isinstance(f, models.DateTimeField):
            tipo = "d"
        else:
            continue
        nome = rotulos.get(f.name) or str(f.verbose_name)
        saida[f.name] = {"nome": nome[:1].upper() + nome[1:], "tipo": tipo, "origem": "campo"}
    for c in definicoes(ecra):
        if c.tipo in TIPOS_NUMERO_CP:
            saida[c.chave] = {"nome": c.nome, "tipo": TIPOS_NUMERO_CP[c.tipo], "origem": "personalizado"}
    return saida


def _traduzir(formula):
    """Troca `[chave]` por nomes Python válidos e devolve (texto, {nome_python: chave})."""
    mapa = {}

    def troca(m):
        nome = f"r_{len(mapa)}"
        mapa[nome] = m.group(1)
        return f" {nome} "

    texto = _REF.sub(troca, formula)
    if "[" in texto or "]" in texto:
        raise ErroFormula("Referência inválida: use o botão «Inserir campo».")
    return texto, mapa


def _analisar(formula):
    if not formula or not formula.strip():
        raise ErroFormula("Escreva a fórmula.")
    if len(formula) > MAX_FORMULA:
        raise ErroFormula(f"A fórmula tem mais de {MAX_FORMULA} caracteres.")
    texto, mapa = _traduzir(formula.replace(",", "."))
    try:
        arvore = ast.parse(texto.strip(), mode="eval")
    except SyntaxError as e:
        raise ErroFormula("A fórmula não está bem escrita (veja os parênteses e as operações).") from e
    return arvore.body, mapa


def _tipo(no, mapa, refs, fixos):
    """Verifica a árvore (só o permitido) e devolve o tipo do resultado: "n" número ou "d" data."""
    if isinstance(no, ast.Constant) and isinstance(no.value, int | float) and not isinstance(no.value, bool):
        return "n"
    if isinstance(no, ast.Name):
        if no.id == "hoje":
            return "d"
        chave = mapa.get(no.id)
        if chave is None:
            raise ErroFormula(f"Palavra desconhecida: «{no.id}». Para usar um campo, use «Inserir campo».")
        if chave in fixos:
            return fixos[chave]
        if chave not in refs:
            raise ErroFormula(f"O campo [{chave}] não existe neste módulo ou não é um número nem uma data.")
        return refs[chave]["tipo"]
    if isinstance(no, ast.UnaryOp) and isinstance(no.op, ast.USub | ast.UAdd):
        if _tipo(no.operand, mapa, refs, fixos) != "n":
            raise ErroFormula("Só se pode pôr sinal a números.")
        return "n"
    if isinstance(no, ast.BinOp) and isinstance(no.op, ast.Add | ast.Sub | ast.Mult | ast.Div):
        a, b = _tipo(no.left, mapa, refs, fixos), _tipo(no.right, mapa, refs, fixos)
        if a == b == "n":
            return "n"
        if a == b == "d" and isinstance(no.op, ast.Sub):
            return "n"  # dias entre duas datas
        raise ErroFormula("Com datas só se pode subtrair uma data a outra (dá o número de dias).")
    raise ErroFormula("A fórmula só pode ter campos, números, «hoje», + - * / e parênteses.")


def validar_formula(ecra, formula, chave_propria=None):
    """Valida a fórmula para o ecrã. Devolve-a normalizada (espaços) ou lança ErroFormula."""
    refs = referencias(ecra)
    no, mapa = _analisar(formula)
    if chave_propria and chave_propria in mapa.values():
        raise ErroFormula("Um campo calculado não pode usar-se a si próprio.")
    if _tipo(no, mapa, refs, {}) != "n":
        raise ErroFormula("O resultado tem de ser um número (para dias entre datas, subtraia uma data à outra).")
    return " ".join(formula.split())


def formula_legivel(ecra, formula, refs=None):
    refs = refs if refs is not None else referencias(ecra)
    return _REF.sub(lambda m: f"[{refs.get(m.group(1), {}).get('nome', m.group(1))}]", formula or "")


def _valor_ref(obj, chave, refs):
    info = refs.get(chave)
    if info is None:
        return None
    if info["origem"] == "personalizado":
        v = (obj.campos_personalizados or {}).get(chave)
        if v is None or v == "":
            return None
        try:
            return datetime.date.fromisoformat(v) if info["tipo"] == "d" else Decimal(str(v))
        except (TypeError, ValueError, InvalidOperation):
            return None
    v = getattr(obj, chave, None)
    if v is None:
        return None
    return v if info["tipo"] == "d" else Decimal(str(v))


def _avaliar(no, mapa, valores):
    if isinstance(no, ast.Constant):
        return Decimal(str(no.value))
    if isinstance(no, ast.Name):
        return valores[no.id]
    if isinstance(no, ast.UnaryOp):
        v = _avaliar(no.operand, mapa, valores)
        return None if v is None else (-v if isinstance(no.op, ast.USub) else v)
    a, b = _avaliar(no.left, mapa, valores), _avaliar(no.right, mapa, valores)
    if a is None or b is None:
        return None
    if isinstance(a, datetime.date):
        return Decimal((a - b).days)
    if isinstance(no.op, ast.Add):
        return a + b
    if isinstance(no.op, ast.Sub):
        return a - b
    if isinstance(no.op, ast.Mult):
        return a * b
    if b == 0:
        return None  # dividir por zero: resultado desconhecido
    return a / b


def calcular(campo, obj, refs):
    """Valor do campo calculado para o registo, já arredondado (texto), ou None se for desconhecido."""
    try:
        no, mapa = _analisar(campo.formula)
        if _tipo(no, mapa, refs, {}) != "n":
            return None
        hoje = timezone.localdate()
        valores = {nome: _valor_ref(obj, chave, refs) for nome, chave in mapa.items()}
        valores["hoje"] = hoje
        r = _avaliar(no, mapa, valores)
    except (ErroFormula, InvalidOperation, DivisionByZero, ArithmeticError, RecursionError):
        return None
    if r is None or not r.is_finite() or abs(r) >= Decimal("1e15"):
        return None
    casas = Decimal("1") if campo.formato == "inteiro" else Decimal("0.01")
    return str(r.quantize(casas))


def calcular_todos(ecra, obj, defs=None, refs=None):
    """{chave: valor} de todos os campos calculados ativos do ecrã para o registo."""
    from .personalizados import definicoes

    defs = [c for c in (defs if defs is not None else definicoes(ecra, so_ativos=True)) if c.tipo == "calculado"]
    if not defs:
        return {}
    refs = refs if refs is not None else referencias(ecra)
    return {c.chave: calcular(c, obj, refs) for c in defs}
