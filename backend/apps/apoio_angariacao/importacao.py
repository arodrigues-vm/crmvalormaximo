"""Importação dos conteúdos da app de angariação (pasta `dados/`), idempotente (D-60, especificação 4.5).

- Usa o `id` de cada texto como chave estável: voltar a importar **só cria o que falta**; nunca altera nem apaga o
  que foi editado no ecrã (nem o que foi desativado ou posto na lixeira).
- `repor=True` volta a pôr o texto importado nos que já existem (só por ação expressa, com confirmação).
- Guarda o texto importado em `original`, para o botão «Repor original».
"""

import json
from pathlib import Path

from django.db import transaction

from apps.configuracao.models import ValorLista

PASTA = Path(__file__).parent / "dados"


def _ler(nome, pasta=PASTA):
    return json.loads((Path(pasta) / nome).read_text(encoding="utf-8"))


def campos_variaveis(pasta=PASTA) -> dict:
    return _ler("fontes.json", pasta)["campos_variaveis"]


class _Listas:
    def __init__(self, pasta):
        f = _ler("fontes.json", pasta)
        self.nome_fonte = {x["chave"]: x["nome"] for x in f["fontes"]}
        self.cache = {}

    def _valores(self, lista):
        if lista not in self.cache:
            self.cache[lista] = list(ValorLista.objects.filter(lista__chave=lista).values("id", "nome", "categoria"))
        return self.cache[lista]

    def por_nome(self, lista, nome):
        return next((v["id"] for v in self._valores(lista) if v["nome"] == nome), None)

    def por_categoria(self, lista, cat):
        return next((v["id"] for v in self._valores(lista) if v["categoria"] == cat), None)

    def fontes(self, chaves):
        ids = [self.por_nome("fontes_formacao", self.nome_fonte.get(c, c)) for c in chaves or []]
        return [i for i in ids if i]


def _conteudos(pasta):
    """[(modelo, chave, campos, fontes)] pela ordem dos ficheiros."""
    from .models import FaseChecklist, Guiao, Objecao, PerguntaTreino, Principio, SimulacaoTreino

    L = _Listas(pasta)
    saida = []
    for i, g in enumerate(_ler("guioes.json", pasta)["guioes"]):
        saida.append((Guiao, g["id"], {
            "titulo": g["titulo"], "categoria_id": L.por_nome("categorias_guiao", g["categoria"]),
            "origem_id": L.por_categoria("origens_conteudo_angariacao", g["origem"]),
            "quando_usar": g.get("quando_usar") or "", "passos": g.get("passos") or [],
            "texto_carta": g.get("texto_carta") or "", "se_recusar": g.get("se_recusar") or "",
            "pontos_chave": g.get("pontos_chave") or [], "cuidado": g.get("cuidado") or "",
            "alternativa_honesta": g.get("alternativa_honesta") or "", "ordem": i,
        }, L.fontes(g.get("fontes"))))  # fmt: skip
    for i, o in enumerate(_ler("objecoes.json", pasta)["objecoes"]):
        saida.append((Objecao, o["id"], {
            "objecao": o["objecao"], "momento_id": L.por_nome("momentos_objecao", o["momento"]),
            "origem_id": L.por_categoria("origens_conteudo_angariacao", o["origem"]),
            "resposta": o.get("resposta") or "", "passos": o.get("passos") or [],
            "caminhos": o.get("caminhos_por_causa") or [], "porque_funciona": o.get("porque_funciona") or "",
            "nota": o.get("nota") or "", "proximo_passo": o.get("proximo_passo") or "",
            "cuidado": o.get("cuidado") or "", "_guiao": o.get("guiao_relacionado"), "ordem": i,
        }, L.fontes(o.get("fontes"))))  # fmt: skip
    for f in _ler("checklist_reuniao.json", pasta)["fases"]:
        itens = [{"texto": x["texto"], "detalhe": x.get("detalhe") or "", "fonte": x.get("fonte") or "",
                  "ativo": True} for x in sorted(f["itens"], key=lambda x: x.get("ordem", 0))]  # fmt: skip
        saida.append((FaseChecklist, f["id"], {"nome": f["nome"], "descricao": f.get("descricao") or "",
                                               "itens": itens, "ordem": f.get("ordem", 0)}, []))  # fmt: skip
    for i, q in enumerate(_ler("treino_perguntas.json", pasta)["perguntas"]):
        saida.append((PerguntaTreino, q["id"], {"situacao": q["situacao"], "opcoes": q["opcoes"],
                                                "certa": q["resposta_certa_indice"], "explicacao": q.get("explicacao")
                                                or "", "fonte": q.get("fonte") or "", "ordem": i}, []))  # fmt: skip
    for i, s in enumerate(_ler("treino_simulacoes.json", pasta)["simulacoes"]):
        saida.append((SimulacaoTreino, s["id"], {"titulo": s["titulo"], "introducao": s.get("introducao") or "",
                                                 "inicio": s["inicio"], "nos": s["nos"], "finais": s["finais"],
                                                 "ordem": i}, []))  # fmt: skip
    p = _ler("principios.json", pasta)
    for grupo in ("comunicacao_pnl", "prospecao_e_servico", "nao_aplicar"):
        for i, x in enumerate(p.get(grupo, [])):
            saida.append((Principio, f"{grupo}-{i + 1}", {
                "grupo_id": L.por_categoria("grupos_principio_angariacao", grupo), "titulo": x["titulo"],
                "texto": x["texto"], "ordem": i,
            }, L.fontes(x.get("fontes"))))  # fmt: skip
    return saida


def _aplicar(obj, campos, fontes):
    from .models import Guiao

    guiao = campos.pop("_guiao", None)
    for k, v in campos.items():
        setattr(obj, k, v)
    if guiao is not None or hasattr(obj, "guiao_relacionado_id"):
        obj.guiao_relacionado = Guiao.objects.filter(chave=guiao).first() if guiao else None
    obj.save()
    if hasattr(obj, "fontes"):
        obj.fontes.set(fontes)


def importar(pasta=PASTA, repor=False, utilizador=None) -> dict:
    from apps.configuracao.listas_sistema import semear_listas

    semear_listas()
    contas = {"criados": 0, "repostos": 0, "existentes": 0}
    with transaction.atomic():
        for modelo, chave, campos, fontes in _conteudos(pasta):
            original = {**campos, "fontes": fontes}
            obj = modelo.objects.filter(chave=chave).first()
            if obj is None:
                obj = modelo(chave=chave, original=original, criado_por=utilizador, atualizado_por=utilizador)
                _aplicar(obj, dict(campos), fontes)
                contas["criados"] += 1
            elif repor:
                obj.original, obj.atualizado_por = original, utilizador
                _aplicar(obj, dict(campos), fontes)
                contas["repostos"] += 1
            else:
                if obj.original is None:
                    type(obj).objects.filter(pk=obj.pk).update(original=original)
                contas["existentes"] += 1
        from .contactos import semear_sugestoes

        semear_sugestoes()
    return contas


def repor_original(obj, utilizador=None):
    """Volta a pôr o texto importado neste conteúdo (a versão atual fica no histórico)."""
    if not obj.original:
        raise ValueError("Este texto não foi importado: não há original para repor.")
    o = dict(obj.original)
    fontes = o.pop("fontes", [])
    obj.atualizado_por = utilizador
    _aplicar(obj, o, fontes)
    return obj


def importar_apos_migrar(**kwargs):
    """Na instalação e em cada atualização: cria os textos que ainda não existem (nunca muda os editados)."""
    try:
        importar()
    except Exception:  # noqa: BLE001 — sem conteúdos, o resto do CRM continua a funcionar
        import logging

        logging.getLogger(__name__).exception("Importação dos conteúdos de angariação falhou")
