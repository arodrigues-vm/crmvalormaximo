"""Leitura do ficheiro de códigos postais dos CTT (`todos_cp.zip` ou `todos_cp.txt`) — D-82.

Formato (leiame.txt dos CTT): 17 campos separados por `;`, em ISO-8859-1:
DD;CC;LLLL;LOCALIDADE;ART_COD;ART_TIPO;PRI_PREP;ART_TITULO;SEG_PREP;ART_DESIG;ART_LOCAL;TROÇO;PORTA;CLIENTE;CP4;CP3;CPALF
DD+CC é o código do concelho (o mesmo DICO da CAOP).
"""

import io
import re
import unicodedata
import zipfile
from collections import Counter, defaultdict

from django.db import transaction
from django.utils import timezone

MAX_BYTES = 20 * 1024 * 1024
NOME_TXT = "todos_cp.txt"
SEPARADOR_RUAS = " · "


def ruas_do_codigo(arruamentos: str) -> list[str]:
    """Todas as ruas do código postal (importações antigas guardavam só as 8 primeiras, terminadas em « …»)."""
    return [r for r in arruamentos.removesuffix(" …").split(SEPARADOR_RUAS) if r]


class ErroCtt(ValueError):
    pass


def sem_acentos(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)).lower()


def texto_do_ficheiro(nome: str, conteudo: bytes) -> str:
    if len(conteudo) > MAX_BYTES:
        raise ErroCtt("O ficheiro tem mais de 20 MB.")
    if nome.lower().endswith(".zip"):
        try:
            with zipfile.ZipFile(io.BytesIO(conteudo)) as z:
                nomes = [n for n in z.namelist() if n.lower().rsplit("/", 1)[-1] == NOME_TXT]
                if not nomes:
                    raise ErroCtt(f"O ZIP não tem o ficheiro {NOME_TXT}.")
                info = z.getinfo(nomes[0])
                if info.file_size > 200 * 1024 * 1024:
                    raise ErroCtt("O ficheiro dentro do ZIP é demasiado grande.")
                conteudo = z.read(info)
        except zipfile.BadZipFile:
            raise ErroCtt("O ficheiro ZIP está danificado.") from None
    elif not nome.lower().endswith(".txt"):
        raise ErroCtt("Envie o ficheiro todos_cp.zip (ou todos_cp.txt) dos CTT.")
    try:
        return conteudo.decode("utf-8")
    except UnicodeDecodeError:
        return conteudo.decode("latin-1")


def _rua(f: list[str]) -> str:
    return " ".join(p for p in (f[5], f[6], f[7], f[8], f[9]) if p).strip()


def agrupar(texto: str) -> dict[str, dict]:
    """Um registo por código postal (CP4-CP3), com a designação, a localidade mais frequente e as ruas."""
    grupos: dict[str, dict] = defaultdict(lambda: {"locs": Counter(), "ruas": [], "conc": set(), "desig": ""})
    for n, linha in enumerate(texto.splitlines(), start=1):
        if not linha.strip():
            continue
        f = [x.strip() for x in linha.split(";")]
        if len(f) != 17:
            raise ErroCtt(f"Linha {n}: o ficheiro não está no formato dos CTT (17 campos separados por «;»).")
        dd, cc, cp4, cp3 = f[0], f[1], f[14], f[15]
        if not (re.fullmatch(r"\d{2}", dd) and re.fullmatch(r"\d{2}", cc)
                and re.fullmatch(r"\d{4}", cp4) and re.fullmatch(r"\d{3}", cp3)):  # fmt: skip
            raise ErroCtt(f"Linha {n}: código de concelho ou código postal inválido.")
        g = grupos[f"{cp4}-{cp3}"]
        g["locs"][f[3]] += 1
        g["conc"].add(dd + cc)
        g["desig"] = g["desig"] or f[16]
        rua = _rua(f)
        if rua and rua not in g["ruas"]:
            g["ruas"].append(rua)
    if not grupos:
        raise ErroCtt("O ficheiro está vazio.")
    return grupos


def importar(texto: str) -> dict:
    """Substitui os códigos postais pelos do ficheiro (tudo ou nada)."""
    from .models import CodigoPostal, Concelho

    grupos = agrupar(texto)
    concelhos = dict(Concelho.objects.values_list("codigo", "pk"))
    agora = timezone.now()
    novos, sem_concelho = [], set()
    for codigo, g in sorted(grupos.items()):
        dico = sorted(g["conc"])[0]
        if dico not in concelhos:
            sem_concelho.add(dico)
            continue
        localidade = g["locs"].most_common(1)[0][0]
        ruas = g["ruas"]
        novos.append(
            CodigoPostal(
                codigo=codigo,
                designacao=g["desig"][:100],
                localidade=localidade[:100],
                arruamentos=SEPARADOR_RUAS.join(ruas),
                pesquisa=sem_acentos(" ".join([codigo, g["desig"], *g["locs"], *ruas])),
                concelho_id=concelhos[dico],
                importado_em=agora,
            )  # fmt: skip
        )
    if sem_concelho and len(sem_concelho) * 10 > len(concelhos):
        raise ErroCtt("Os concelhos do ficheiro não correspondem aos da lista oficial (CAOP).")
    with transaction.atomic():
        CodigoPostal.objects.all().delete()
        CodigoPostal.objects.bulk_create(novos, batch_size=5000)
    return {
        "codigos": len(novos),
        "ignorados": len(grupos) - len(novos),
        "concelhos_desconhecidos": sorted(sem_concelho),
    }
