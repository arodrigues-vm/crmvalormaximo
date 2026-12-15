"""Carregamento da CAOP (distritos, concelhos e freguesias), usado pelo comando `importar_caop` e pela migração
que instala a lista oficial (`dados/caop2025.csv`).

Idempotente: cria o que falta e atualiza nomes; nunca apaga. Os códigos DI/DICO/DICOFRE são as chaves estáveis.
"""

import csv
import re
from pathlib import Path

FICHEIRO_OFICIAL = Path(__file__).resolve().parent / "dados" / "caop2025.csv"
COLUNAS = {"dicofre", "freguesia", "concelho", "distrito"}


class ErroCaop(ValueError):
    pass


def regiao_autonoma(di: str) -> bool:
    """Distritos 31/32 (Madeira) e 41–49 (Açores)."""
    return di in ("31", "32") or di.startswith("4")


def ler(texto: str) -> list[dict]:
    """Linhas do CSV `dicofre;freguesia;concelho;distrito` (separador `;` ou `,`), já validadas."""
    primeira = texto.splitlines()[0] if texto.strip() else ""
    dialeto = csv.Sniffer().sniff(primeira, delimiters=";,") if primeira else csv.excel
    brutas = list(csv.DictReader(texto.splitlines(), dialect=dialeto))
    if not brutas or not COLUNAS <= {c.strip().lower() for c in brutas[0]}:
        raise ErroCaop(f"Colunas obrigatórias: {', '.join(sorted(COLUNAS))}")
    linhas = []
    for b in brutas:
        linha = {k.strip().lower(): (v or "").strip() for k, v in b.items()}
        # DICOFRE: DI e DICO numéricos; os 2 últimos podem ter letras (ex.: Barcelos, 0302FA).
        linha["dicofre"] = linha["dicofre"].upper().zfill(6)
        if not re.fullmatch(r"\d{4}[0-9A-Z]{2}", linha["dicofre"]):
            raise ErroCaop(f"DICOFRE inválido: {linha['dicofre']!r}")
        linhas.append(linha)
    return linhas


def carregar(linhas: list[dict], Distrito, Concelho, Freguesia) -> dict:
    """Grava as linhas (modelos passados por parâmetro, para servir também nas migrações)."""
    contagem = {"distritos": 0, "concelhos": 0, "freguesias": 0, "atualizados": 0}
    distritos = {d.codigo: d for d in Distrito.objects.all()}
    concelhos = {c.codigo: c for c in Concelho.objects.all()}
    freguesias = {f.codigo: f for f in Freguesia.objects.all()}

    def gravar(cache, codigo, chave_contagem, modelo, valores):
        obj = cache.get(codigo)
        if obj is None:
            cache[codigo] = modelo.objects.create(codigo=codigo, **valores)
            contagem[chave_contagem] += 1
        elif any(getattr(obj, k) != v for k, v in valores.items()):
            for k, v in valores.items():
                setattr(obj, k, v)
            obj.save(update_fields=list(valores))
            contagem["atualizados"] += 1
        return cache[codigo]

    for linha in linhas:
        dicofre = linha["dicofre"]
        di, dico = dicofre[:2], dicofre[:4]
        d = gravar(distritos, di, "distritos", Distrito,
                   {"nome": linha["distrito"], "regiao_autonoma": regiao_autonoma(di)})  # fmt: skip
        c = gravar(concelhos, dico, "concelhos", Concelho, {"nome": linha["concelho"], "distrito_id": d.pk})
        gravar(freguesias, dicofre, "freguesias", Freguesia,
               {"nome": linha["freguesia"], "concelho_id": c.pk, "ativa": True})  # fmt: skip
    return contagem
