"""Leitura protegida dos ficheiros a importar: Excel (.xlsx) e CSV (incluindo a exportação de contactos do Outlook).

- Nada é executado: o Excel abre-se só com valores (`data_only`, `read_only`), sem fórmulas nem macros.
- O CSV aceita UTF-8 (com ou sem BOM) e Windows-1252 (o Outlook em português exporta assim) e deteta o separador.
- O ficheiro não é guardado: só as linhas (texto), no lote. Limites de tamanho e de linhas.
"""

import csv
import io
from datetime import date, datetime, time
from decimal import Decimal

from rest_framework import serializers

MAX_BYTES = 20 * 1024 * 1024
MAX_LINHAS = 100_000
MAX_COLUNAS = 200


def _texto(v) -> str:
    if v is None:
        return ""
    if isinstance(v, datetime):
        return v.date().isoformat() if v.time() == time(0, 0) else v.isoformat(timespec="minutes")
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() else str(Decimal(str(v)))
    return str(v).strip()


def _sem_vazias(linhas):
    return [lin for lin in linhas if any(c for c in lin)]


def _cabecalhos(primeira) -> list[str]:
    nomes, vistos = [], {}
    for i, n in enumerate(primeira):
        n = n or f"Coluna {i + 1}"
        if n in vistos:  # nomes repetidos ficam distintos
            vistos[n] += 1
            n = f"{n} ({vistos[n]})"
        else:
            vistos[n] = 1
        nomes.append(n)
    return nomes


def _tabela(linhas) -> dict:
    linhas = _sem_vazias(linhas)
    if not linhas:
        raise serializers.ValidationError({"ficheiro": "O ficheiro (ou a folha) não tem dados."})
    if len(linhas) - 1 > MAX_LINHAS:
        raise serializers.ValidationError({"ficheiro": f"Demasiadas linhas (máximo {MAX_LINHAS} por lote)."})
    largura = min(max(len(lin) for lin in linhas), MAX_COLUNAS)
    linhas = [(lin + [""] * largura)[:largura] for lin in linhas]
    return {"cabecalhos": _cabecalhos(linhas[0]), "linhas": linhas[1:]}


def ler_xlsx(conteudo: bytes, folha: str | None = None) -> dict:
    from openpyxl import load_workbook

    try:
        wb = load_workbook(io.BytesIO(conteudo), read_only=True, data_only=True)
    except Exception as e:  # noqa: BLE001 — ficheiro danificado ou não é Excel
        raise serializers.ValidationError({"ficheiro": "Não foi possível abrir o Excel (.xlsx)."}) from e
    try:
        folhas = wb.sheetnames
        ws = wb[folha] if folha in folhas else wb[folhas[0]]
        linhas = [[_texto(c) for c in lin] for lin in ws.iter_rows(values_only=True)]
        return {"folhas": folhas, "folha": ws.title, **_tabela(linhas)}
    finally:
        wb.close()


def ler_csv(conteudo: bytes) -> dict:
    for codificacao in ("utf-8-sig", "cp1252"):
        try:
            texto = conteudo.decode(codificacao)
            break
        except UnicodeDecodeError:
            continue
    else:  # pragma: no cover — cp1252 aceita quase tudo
        raise serializers.ValidationError({"ficheiro": "Codificação do CSV não reconhecida."})
    amostra = texto[:5000]
    try:
        separador = csv.Sniffer().sniff(amostra, delimiters=";,\t").delimiter
    except csv.Error:
        separador = ";" if amostra.count(";") > amostra.count(",") else ","
    linhas = [[c.strip() for c in lin] for lin in csv.reader(io.StringIO(texto), delimiter=separador)]
    return {"folhas": [], "folha": "", **_tabela(linhas)}


def ler(nome: str, conteudo: bytes, folha: str | None = None) -> dict:
    if len(conteudo) > MAX_BYTES:
        raise serializers.ValidationError({"ficheiro": "O ficheiro tem mais de 20 MB. Divida-o em partes."})
    n = nome.lower()
    if n.endswith(".xlsx"):
        return ler_xlsx(conteudo, folha)
    if n.endswith(".csv") or n.endswith(".txt"):
        return ler_csv(conteudo)
    raise serializers.ValidationError({"ficheiro": "Use um ficheiro Excel (.xlsx) ou CSV. Guarde um .xls como .xlsx."})
